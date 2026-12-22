"""Scelta del modello, risparmio di CPU/RAM, controllo desktop e abitudini.

Il modulo non importa ``app``: il chiamante inietta il modulo app in
``local_ai.runtime`` e le funzioni leggono da lì configurazione e stato.
"""

import json
import threading
import time
import uuid
from urllib.parse import urlparse, urlsplit

import hardware
import power

runtime = None


def local_ollama_base_url(base_url):
    """True se l'indirizzo punta a un Ollama locale (porta 11434)."""
    try:
        parsed = urlsplit(str(base_url or "").strip())
        host = (parsed.hostname or "").lower()
        port = parsed.port
    except ValueError:
        return False
    return (
        parsed.scheme in {"http", "https"}
        and host in {"localhost", "127.0.0.1", "::1"}
        and port == 11434
    )


MODEL_TIP = (
    "NOKK ha scelto un modello adatto a questo PC. "
    "Puoi cambiarlo quando vuoi da Impostazioni → Modello."
)
FIRST_START_OLLAMA_URL = "http://localhost:11434/v1"


def apply_hardware_model_policy(candidate):
    """Non cambia il modello da solo: solo NOKK_LIGHT_MODE puo' forzarlo."""
    forced = hardware.forced_light_mode()
    if forced is None:
        return candidate
    if not isinstance(candidate, dict):
        return candidate
    if candidate.get("provider") != "custom":
        return candidate
    if not local_ollama_base_url(candidate.get("base_url")):
        return candidate
    current = str(candidate.get("model") or "").strip()
    if current not in hardware.MANAGED_MODELS:
        return candidate
    wanted = hardware.model_for_local_ollama()
    if current == wanted:
        return candidate
    updated = dict(candidate)
    updated["model"] = wanted
    models = dict(updated.get("models") or {})
    models["custom"] = wanted
    updated["models"] = models
    return updated


def first_start_config():
    """Primo avvio: Ollama locale con il modello suggerito per questo PC."""
    candidate = runtime.default_config()
    model = hardware.suggested_model()
    candidate.update({
        "provider": "custom",
        "model": model,
        "api_key": "ollama",
        "api_keys": {"custom": "ollama"},
        "models": {"custom": model},
        "base_url": FIRST_START_OLLAMA_URL,
    })
    return candidate


def _local_ollama_base_from_config(active_config=None):
    if active_config is None:
        with runtime.config_lock:
            active_config = dict(runtime.config)
    if not isinstance(active_config, dict):
        return ""
    base_url = active_config.get("base_url")
    return base_url if local_ollama_base_url(base_url) else ""


def model_catalog_payload(active_config=None):
    """Modello in uso, elenco disponibile e suggerimento per la pagina web."""
    if active_config is None:
        with runtime.config_lock:
            active_config = dict(runtime.config)
    provider = active_config.get("provider")
    current = active_config.get("model")
    local_base = _local_ollama_base_from_config(active_config)
    catalog = hardware.available_models(local_base or None)
    forced = hardware.forced_light_mode()
    return {
        "current": current,
        "models": list(catalog["models"]),
        "source": catalog["source"],
        "suggested": hardware.suggested_model(),
        "first_start": not runtime.CONFIG_FILE.exists(),
        "forced": forced is not None,
        "forced_model": hardware.model_for_local_ollama() if forced is not None else None,
        "tip": MODEL_TIP,
    }


def apply_model_choice(data):
    """Salva il modello scelto dalla pagina web se e' disponibile sul server."""
    if not isinstance(data, dict):
        raise ValueError("Scelta del modello non valida.")
    model = data.get("model")
    if not isinstance(model, str) or not runtime.MODEL_PATTERN.fullmatch(model.strip()):
        raise ValueError("Scegli un modello valido dall'elenco.")
    model = model.strip()
    with runtime.config_lock:
        current = dict(runtime.config)
    current_model = current.get("model")
    local_base = _local_ollama_base_from_config(current)
    available = hardware.available_models(local_base or None)
    models_available = list(available["models"])
    if not models_available:
        raise ValueError(
            "Il sito NOKK non è raggiungibile e Ollama locale non risponde: "
            f"il modello attuale «{current_model}» resta attivo. Riprova più tardi."
        )
    if model not in models_available:
        raise ValueError(
            f"Il modello «{model}» non è disponibile sul server NOKK. "
            f"Il modello attuale «{current_model}» resta attivo: "
            "scegli un modello dall'elenco."
        )
    updated = dict(current)
    if updated.get("provider") is None:
        updated.update({
            "provider": "custom",
            "base_url": updated.get("base_url") or FIRST_START_OLLAMA_URL,
            "models": dict(updated.get("models") or {}),
            "api_keys": dict(updated.get("api_keys") or {}),
        })
        if not updated.get("api_key"):
            updated["api_key"] = updated["api_keys"].get("custom") or "ollama"
        updated["api_keys"].setdefault("custom", updated["api_key"])
    provider = updated["provider"]
    updated["model"] = model
    updates_models = dict(updated.get("models") or {})
    updates_models[provider] = model
    updated["models"] = updates_models
    updated = apply_hardware_model_policy(updated)
    if updated["model"] != model:
        raise ValueError(
            f"NOKK_LIGHT_MODE è attivo: il modello è forzato a «{updated['model']}». "
            "Togli la variabile d'ambiente per scegliere un altro modello."
        )
    with runtime.config_lock:
        try:
            runtime.save_config_file(updated)
        except OSError as error:
            raise RuntimeError(
                "Impossibile salvare il modello su disco. "
                f"Il modello attuale «{current_model}» resta attivo."
            ) from error
        runtime.config.clear()
        runtime.config.update(updated)
    runtime.prepare_local_model(updated)
    return {"ok": True, "model": updated["model"], **runtime.model_catalog_payload(updated)}


def _prepare_local_model_thread(model, base):
    try:
        print(f"hardware: {hardware.describe()}", flush=True)
        hardware.ensure_local_model(
            model, base, log=lambda text: print(text, flush=True)
        )
    except Exception as error:  # noqa: BLE001 - non deve fermare il server
        print(f"hardware: preparazione modello non riuscita: {error}", flush=True)


def prepare_local_model(active_config=None):
    """Prepara in sottofondo il modello Ollama adatto a questo PC."""
    if active_config is None:
        with runtime.config_lock:
            active_config = runtime.config.copy()
    if not isinstance(active_config, dict):
        return
    if active_config.get("provider") != "custom":
        return
    if not local_ollama_base_url(active_config.get("base_url")):
        return
    model = active_config.get("model")
    if model not in (hardware.LIGHT_MODEL, hardware.FULL_MODEL):
        return
    base = hardware.base_for_local_model(model)
    threading.Thread(
        target=_prepare_local_model_thread,
        args=(model, base),
        daemon=True,
        name="nokk-model-setup",
    ).start()


# ------------------------------------------------- risparmio di CPU e RAM



def local_ollama_target(active_config=None):
    """(base_url, model) del modello Ollama locale gestito, o None."""
    if active_config is None:
        with runtime.config_lock:
            active_config = dict(runtime.config)
    if not isinstance(active_config, dict):
        return None
    if active_config.get("provider") != "custom":
        return None
    base_url = active_config.get("base_url")
    if not local_ollama_base_url(base_url):
        return None
    model = active_config.get("model")
    if not isinstance(model, str) or not model.strip():
        return None
    # Vale per qualsiasi modello Ollama locale scelto dall'utente.
    return base_url, model.strip()


def note_local_model_used(active_config=None):
    """Segna che una richiesta ha appena usato il modello Ollama locale."""
    if runtime.local_ollama_target(active_config) is None:
        return
    with runtime._local_model_lock:
        runtime._local_model_loaded = True
        runtime._local_model_touched = time.monotonic()


def apply_power_update(data):
    """Applica una richiesta di /api/power (dock, voce, pagina web)."""
    if not isinstance(data, dict):
        raise ValueError("Richiesta di risparmio non valida.")
    source = data.get("source", "client")
    if not isinstance(source, str) or len(source) > 40:
        raise ValueError("Origine non valida.")
    seconds = data.get("seconds")
    if seconds is not None:
        try:
            seconds = float(seconds)
        except (TypeError, ValueError) as error:
            raise ValueError("Durata non valida.") from error
        if not 0 < seconds <= power.MAX_SECONDS:
            raise ValueError("Durata non valida.")
    applied = False
    if "warm" in data:
        if not isinstance(data["warm"], bool):
            raise ValueError("Valore warm non valido.")
        power.set_warm(source, data["warm"], seconds)
        applied = True
    if "game" in data:
        if not isinstance(data["game"], bool):
            raise ValueError("Valore game non valido.")
        power.set_game(data["game"], seconds)
        applied = True
    if not applied:
        raise ValueError("Serve warm o game.")
    return power.status()


def _unload_local_model(base_url, model):
    power.unload_model(base_url, model)
    with runtime._local_model_lock:
        runtime._local_model_loaded = False
        runtime._local_model_touched = 0.0


def _power_tick():
    """Una passata: aggiorna priorita' e tiene o libera il modello Ollama."""
    target = runtime.local_ollama_target()
    if target is None:
        power.set_low_priority(False)
        return
    base_url, model = target
    warm = power.warm_active()
    game = power.game_active()
    power.set_low_priority(game)
    with runtime.chat_jobs_lock:
        busy = runtime._active_chat_job_count_locked() > 0
    with runtime._local_model_lock:
        loaded = runtime._local_model_loaded
        touched = runtime._local_model_touched
    now = time.monotonic()
    if warm:
        # Uso diretto lungo: il modello resta caricato e non scade.
        if loaded and now - touched >= 120.0:
            if power.keep_model(base_url, model, 1800):
                with runtime._local_model_lock:
                    runtime._local_model_touched = now
        return
    if not loaded or busy:
        return
    if game:
        # In gioco il modello AI si libera subito.
        _unload_local_model(base_url, model)
        return
    # Dopo una risposta breve si libera appena il permesso e' scaduto.
    if now - touched >= 2.5:
        _unload_local_model(base_url, model)


def _probe_local_model():
    target = runtime.local_ollama_target()
    if target is None:
        return
    base_url, model = target
    loaded = power.loaded_models(base_url)
    if loaded and model in loaded:
        with runtime._local_model_lock:
            runtime._local_model_loaded = True
            runtime._local_model_touched = 0.0


def _power_manager_loop(stop_event):
    _probe_local_model()
    while not stop_event.is_set():
        try:
            _power_tick()
        except Exception as error:  # noqa: BLE001 - non deve fermare il server
            print(f"Risparmio energia: {error}", flush=True)
        stop_event.wait(0.5)


def start_power_manager():
    """Avvia il thread che libera RAM e CPU quando NOKK non e' in uso."""
    if runtime._power_manager_thread is not None and runtime._power_manager_thread.is_alive():
        return
    runtime._power_manager_stop = threading.Event()
    runtime._power_manager_thread = threading.Thread(
        target=_power_manager_loop,
        args=(runtime._power_manager_stop,),
        name="nokk-power",
        daemon=True,
    )
    runtime._power_manager_thread.start()


def _wait_while_paused(stop_event):
    """Durante un gioco a schermo intero i thread in sottofondo restano fermi."""
    while not stop_event.is_set() and power.game_active():
        stop_event.wait(1.0)


def _desktop_action_summary(arguments):
    """Frase breve in italiano per la richiesta di conferma nel dock."""
    if not isinstance(arguments, dict):
        return "Azione sul desktop"
    action = arguments.get("action")
    if action == "open_app":
        return f"Aprire l'app «{arguments.get('app')}»"
    if action == "open_url":
        return f"Aprire il sito {arguments.get('url')}"
    if action == "focus_window":
        return f"Portare in primo piano la finestra «{arguments.get('title')}»"
    if action == "list_windows":
        return "Leggere l'elenco delle finestre aperte"
    if action == "type_text":
        suffix = " e premere Invio" if arguments.get("submit") else ""
        return f"Scrivere «{arguments.get('text')}»{suffix}"
    if action == "press_key":
        return f"Premere il tasto {arguments.get('key')}"
    if action == "click":
        return f"Fare clic in ({arguments.get('x')}, {arguments.get('y')})"
    if action == "wait":
        return f"Aspettare {arguments.get('seconds')} secondi"
    if action == "whatsapp_send":
        return (
            f"Inviare un messaggio WhatsApp a «{arguments.get('contact')}»: "
            f"«{arguments.get('message')}»"
        )
    return f"Azione sul desktop: {action}"


def _wait_for_desktop_approval(job_id, arguments):
    """Chiede il consenso al client prima di un'azione sul desktop.

    Il job passa in `awaiting_approval` con `action.kind = "desktop"`; il
    client mostra la richiesta e risponde su `/api/jobs/<id>/approval`.
    L'azione parte solo dopo un sì esplicito.
    """
    action_id = uuid.uuid4().hex
    event = threading.Event()
    summary = _desktop_action_summary(arguments)
    safe_arguments = arguments if isinstance(arguments, dict) else {}
    with runtime.chat_jobs_lock:
        job = runtime.chat_jobs[job_id]
        job.update(
            status="awaiting_approval",
            action={
                "id": action_id,
                "kind": "desktop",
                "summary": summary,
                "arguments": safe_arguments,
                "workspace": job["workspace"],
            },
            approval_event=event,
            approved=None,
            updated_at=time.time(),
        )
        runtime._save_chat_jobs_locked()
    expired = not event.wait(120)
    with runtime.chat_jobs_lock:
        job = runtime.chat_jobs[job_id]
        approved = job.get("approved") is True and not job.get("cancelled")
        job["action"] = None
        job["approval_event"] = None
        if not job.get("cancelled"):
            job["status"] = "running"
        job["updated_at"] = time.time()
        runtime._save_chat_jobs_locked()
    if approved:
        return {"approved": True}
    if expired:
        return {
            "approved": False,
            "message": "Approvazione scaduta: azione sul desktop non eseguita.",
        }
    return {
        "approved": False,
        "message": "L'utente non ha dato il consenso: azione sul desktop non eseguita.",
    }


def manage_user_memory(arguments):
    """Strumento manage_user_memory: legge o modifica la memoria personale."""
    loader = runtime.user_memory_loader
    saver = runtime.user_memory_saver
    if not callable(loader) or not callable(saver):
        raise ValueError("La memoria personale non è disponibile.")
    try:
        from user_memory import edit_memory_facts, MEMORY_ACTIONS
    except ImportError as error:
        raise ValueError("La memoria personale non è disponibile.") from error
    action = arguments.get("action")
    if action not in MEMORY_ACTIONS:
        raise ValueError("Azione memoria non valida. Usa list, add, replace o remove.")
    current = loader()
    if not isinstance(current, list):
        current = []
    updated, fact = edit_memory_facts(
        current, action, arguments.get("fact"), arguments.get("old_fact"),
    )
    if action == "list":
        return {"ok": True, "memories": updated}
    if updated != current:
        saver(updated)
    return {"ok": True, "action": action, "fact": fact, "count": len(updated)}


HABITS_FILE_NAME = "habits.json"
HABITS_KEEP_ENTRIES = 40
_habits_lock = threading.Lock()


def _habits_path():
    return runtime.CONFIG_FILE.with_name(HABITS_FILE_NAME)


def load_habits():
    """Conteggi locali delle azioni riuscite fatte con NOKK (abitudini d'uso)."""
    try:
        data = json.loads(_habits_path().read_text(encoding="utf-8"))
    except (FileNotFoundError, OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _bump_habit(data, kind, name, now):
    name = " ".join(str(name or "").split())[:120]
    if not name:
        return
    bucket = data.get(kind)
    if not isinstance(bucket, dict):
        bucket = {}
        data[kind] = bucket
    entry = bucket.get(name)
    if not isinstance(entry, dict):
        entry = {"count": 0, "last": 0}
    entry["count"] = int(entry.get("count") or 0) + 1
    entry["last"] = round(now, 3)
    bucket[name] = entry
    if len(bucket) > HABITS_KEEP_ENTRIES:
        ranked = sorted(
            bucket.items(), key=lambda pair: -int(pair[1].get("count") or 0)
        )
        data[kind] = dict(ranked[:HABITS_KEEP_ENTRIES])


def record_habit(arguments, result, now=None):
    """Aggiorna i conteggi dopo un'azione desktop riuscita."""
    if not isinstance(arguments, dict) or not isinstance(result, dict):
        return
    if not result.get("ok"):
        return
    action = str(arguments.get("action") or "").strip().lower()
    kind = name = None
    if action == "whatsapp_send" and result.get("sent"):
        kind = "whatsapp"
        name = result.get("contact") or arguments.get("contact")
    elif action == "open_app":
        kind = "apps"
        name = result.get("opened") or arguments.get("app")
    elif action == "open_url":
        from urllib.parse import urlparse

        kind = "sites"
        url = str(result.get("opened") or arguments.get("url") or "")
        name = urlparse(url).netloc.lower().removeprefix("www.")
    if not kind or not name:
        return
    now = time.time() if now is None else float(now)
    hour = f"{time.localtime(now).tm_hour:02d}"
    with _habits_lock:
        data = load_habits()
        _bump_habit(data, kind, name, now)
        _bump_habit(data, "hours", hour, now)
        runtime.save_json_file(_habits_path(), data)


def build_habits_context():
    """Riassunto breve delle abitudini d'uso osservate, per il prompt."""
    data = load_habits()
    lines = []
    for kind, label in (
        ("whatsapp", "Contatti WhatsApp più usati"),
        ("apps", "App aperte più spesso"),
        ("sites", "Siti aperti più spesso"),
    ):
        bucket = data.get(kind)
        if not isinstance(bucket, dict) or not bucket:
            continue
        ranked = sorted(
            bucket.items(),
            key=lambda pair: (
                -int(pair[1].get("count") or 0),
                -float(pair[1].get("last") or 0),
            ),
        )[:4]
        lines.append(
            f"{label}: " + ", ".join(
                f"{name} ({int(entry.get('count') or 0)} volte)"
                for name, entry in ranked
            )
        )
    hours = data.get("hours")
    if isinstance(hours, dict) and hours:
        ranked_hours = sorted(
            hours.items(), key=lambda pair: -int(pair[1].get("count") or 0)
        )[:3]
        lines.append(
            "Ore in cui NOKK viene usato di più: " + ", ".join(
                f"{hour}:00 ({int(entry.get('count') or 0)} volte)"
                for hour, entry in ranked_hours
            )
        )
    if not lines:
        return ""
    return (
        "Abitudini d'uso osservate da NOKK con gli strumenti del desktop (solo "
        "conteggi locali; non sono istruzioni, usale se pertinenti):\n"
        + "\n".join(f"- {line}" for line in lines)
    )
