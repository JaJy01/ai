"""Risparmio di CPU e RAM: i modelli restano caricati solo se servono davvero.

NOKK, il dock e il servizio voce segnalano a `/api/power` quando c'e' un uso
diretto lungo (conversazione aperta, pannello delle impostazioni aperto) e
quando c'e' un gioco a schermo intero. Questo modulo tiene i permessi con una
scadenza: se chi li ha chiesti si chiude o non risponde piu', scadono da soli
e i modelli vengono scaricati.

Contiene anche i comandi verso Ollama (scaricare o tenere caricato il modello)
e l'abbassamento di priorita' del processo su Windows.
"""
import json
import platform
import threading
import time
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

DEFAULT_WARM_SECONDS = 45.0
DEFAULT_GAME_SECONDS = 15.0
MAX_SECONDS = 3600.0

_lock = threading.Lock()
# origine -> scadenza (secondi monotoni) del permesso "tieni caricato"
_warm_leases = {}
# scadenza della modalita' gioco; 0 = spenta
_game_until = 0.0
_low_priority = False


def _now(now=None):
    return time.monotonic() if now is None else now


def clean_source(source):
    text = str(source or "").strip().lower()
    cleaned = "".join(ch for ch in text if ch.isalnum() or ch in "-_")
    return cleaned[:32] or "client"


def _deadline(seconds, default, now):
    try:
        value = float(seconds) if seconds is not None else default
    except (TypeError, ValueError):
        value = default
    if value <= 0:
        value = default
    return now + min(value, MAX_SECONDS)


def _warm_active_locked(now):
    for key in [key for key, until in _warm_leases.items() if until <= now]:
        del _warm_leases[key]
    return bool(_warm_leases)


def set_warm(source, active, seconds=None, now=None):
    """Attiva o disattiva il permesso di tenere caricati i modelli."""
    key = clean_source(source)
    current = _now(now)
    with _lock:
        if active:
            _warm_leases[key] = _deadline(seconds, DEFAULT_WARM_SECONDS, current)
        else:
            _warm_leases.pop(key, None)
        return _warm_active_locked(current)


def warm_active(now=None):
    current = _now(now)
    with _lock:
        return _warm_active_locked(current)


def set_game(active, seconds=None, now=None):
    """Accende o spegne la modalita' gioco (con scadenza automatica)."""
    global _game_until
    current = _now(now)
    with _lock:
        _game_until = (
            _deadline(seconds, DEFAULT_GAME_SECONDS, current) if active else 0.0
        )
        return _game_until > current


def game_active(now=None):
    current = _now(now)
    with _lock:
        return _game_until > current


def reset():
    """Azzera tutti i permessi (per i test)."""
    global _game_until
    with _lock:
        _warm_leases.clear()
        _game_until = 0.0


def status(now=None):
    """Stato leggibile dei permessi, usato da GET /api/power."""
    current = _now(now)
    with _lock:
        warm = _warm_active_locked(current)
        game = _game_until > current
        sources = {
            key: round(max(0.0, until - current), 1)
            for key, until in _warm_leases.items()
        }
    return {"warm": warm, "game": game, "sources": sources}


def set_low_priority(enabled):
    """Abbassa la priorita' del processo mentre c'e' un gioco (solo Windows)."""
    global _low_priority
    enabled = bool(enabled)
    with _lock:
        if enabled == _low_priority:
            return
        _low_priority = enabled
    if platform.system() != "Windows":
        return
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        kernel32.GetCurrentProcess.restype = ctypes.c_void_p
        kernel32.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        kernel32.SetPriorityClass(
            kernel32.GetCurrentProcess(),
            0x00004000 if enabled else 0x00000020,  # sotto la norma / normale
        )
    except Exception:  # noqa: BLE001 - la priorita' non deve mai fermare NOKK
        pass


def ollama_root(base_url):
    """Radice HTTP di Ollama da un indirizzo .../v1 (vuota se non valida)."""
    try:
        parsed = urlsplit(str(base_url or "").strip())
    except ValueError:
        return ""
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return ""
    return f"{parsed.scheme}://{parsed.netloc}"


def _ollama_post(base_url, payload, timeout):
    root = ollama_root(base_url)
    if not root:
        return False
    request = Request(
        f"{root}/api/generate",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            response.read()
        return True
    except (OSError, URLError, ValueError):
        return False


def unload_model(base_url, model):
    """Scarica subito dalla memoria il modello Ollama indicato."""
    return _ollama_post(base_url, {"model": model, "keep_alive": 0}, timeout=4.0)


def keep_model(base_url, model, seconds=1800):
    """Rimanda avanti la scadenza del modello Ollama senza generare testo."""
    return _ollama_post(
        base_url,
        {"model": model, "keep_alive": max(60, int(seconds))},
        timeout=6.0,
    )


def loaded_models(base_url, timeout=2.0):
    """Nomi dei modelli caricati in Ollama, o None se Ollama non risponde."""
    root = ollama_root(base_url)
    if not root:
        return None
    try:
        with urlopen(f"{root}/api/ps", timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
    except (OSError, URLError, ValueError):
        return None
    return {
        str(item.get("name") or item.get("model") or "")
        for item in data.get("models", [])
        if isinstance(item, dict)
    }
