"""Dati personali per utente.

La configurazione AI (provider, modello, chiave, prompt) è di chi la imposta:
ogni utente può usare il proprio modello senza toccare quello degli altri.
L'amministratore continua a usare la configurazione del server, che resta il
valore predefinito per chi non ha ancora una configurazione personale.

Tutto vive in un unico file `user_data.json` accanto alla configurazione, così
anche l'hosting lo salva nello stesso posto dello stato dell'app.
"""

import contextvars
import json
import re
import threading

runtime = None

_lock = threading.RLock()
_cache = None
_current_user = contextvars.ContextVar("nokk_user", default="")


def set_current_user(username):
    """Utente della richiesta in corso, letto da bot e pipeline."""
    _current_user.set(username or "")


def current_user():
    return _current_user.get() or ""


# Campi della configurazione che appartengono alla persona, non al server.
PERSONAL_FIELDS = (
    "provider", "model", "base_url", "api_key", "models",
    "system_prompt", "wake_phrase", "transcribe_model", "wake_window_seconds",
    "tts_auto_play", "notifications_enabled", "weather_enabled", "weather_city",
    "alerts_enabled", "alerts_disk_percent", "alerts_memory_percent",
    "auto_compact", "auto_compact_threshold", "briefing_enabled", "briefing_time",
    "fallback_provider", "fallback_model",
    "daily_token_budget", "context_token_budget",
    "terminal_enabled", "approval_mode",
    "cicada_url", "cicada_token", "cicada_playlists", "cicada_playlist_modes",
    "circolari_url", "circolari_enabled",
    "github_report_enabled", "github_report_day", "github_report_time",
    "public_url",
)


def _path():
    return runtime.CONFIG_FILE.with_name("user_data.json")


def _safe(username):
    return re.sub(r"[^A-Za-z0-9_.-]", "_", username or "")[:64]


def user_workspace(username):
    """Cartella di lavoro personale, creata al primo uso."""
    if not username:
        return ""
    folder = _path().parent / "users" / _safe(username) / "workspace"
    try:
        folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    except OSError:
        pass
    return str(folder)


def _load_locked():
    global _cache
    if _cache is not None:
        return _cache
    try:
        raw = json.loads(_path().read_text(encoding="utf-8"))
    except (FileNotFoundError, OSError, ValueError, UnicodeDecodeError):
        raw = {}
    _cache = raw if isinstance(raw, dict) else {}
    return _cache


def reset_cache():
    global _cache
    with _lock:
        _cache = None


def _save_locked():
    runtime.save_json_file(_path(), _cache or {})


def personal(username):
    """Configurazione personale salvata per l'utente (vuota se non c'è)."""
    if not username:
        return {}
    with _lock:
        entry = _load_locked().get(_safe(username))
    if not isinstance(entry, dict):
        return {}
    config = entry.get("config")
    return dict(config) if isinstance(config, dict) else {}


def overlay(username):
    """Solo i campi personali validi, pronti da sovrapporre alla configurazione."""
    values = personal(username)
    return {key: values[key] for key in PERSONAL_FIELDS if key in values}


def save_personal(username, values):
    """Salva i campi personali dell'utente, lasciando intatto il resto."""
    if not username:
        return
    clean = {key: values[key] for key in PERSONAL_FIELDS if key in values}
    with _lock:
        data = _load_locked()
        key = _safe(username)
        entry = data.get(key)
        if not isinstance(entry, dict):
            entry = {}
        config = entry.get("config")
        config = dict(config) if isinstance(config, dict) else {}
        config.update(clean)
        entry["config"] = config
        data[key] = entry
        _save_locked()


def planner(username):
    """Piano personale salvato per l'utente (None se non esiste)."""
    if not username:
        return None
    with _lock:
        entry = _load_locked().get(_safe(username))
    if not isinstance(entry, dict):
        return None
    saved = entry.get("planner")
    return saved if isinstance(saved, dict) else None


def save_planner(username, data):
    """Salva il piano dell'utente accanto alla sua configurazione."""
    if not username or not isinstance(data, dict):
        return
    with _lock:
        entries = _load_locked()
        key = _safe(username)
        entry = entries.get(key)
        if not isinstance(entry, dict):
            entry = {}
        entry["planner"] = data
        entries[key] = entry
        _save_locked()


def set_job_user(active_config):
    """Porta l'utente della richiesta nel thread di lavoro della chat."""
    user = (active_config or {}).get("__user") or ""
    set_current_user(user)
    setter = getattr(runtime, "set_storage_user", None)
    if callable(setter):
        setter(user)


def background_users():
    """Server e utenti noti: i processi automatici girano per ciascuno."""
    users = [""]
    auth = getattr(runtime, "AUTH", None)
    lister = getattr(auth, "list_users", None)
    admin_name = getattr(auth, "username", "") or ""
    if callable(lister):
        for user in lister():
            name = user.get("username") if isinstance(user, dict) else ""
            if name and name != admin_name and name not in users:
                users.append(name)
    return users


class user_context:
    """Esegue un blocco con lo stato di un utente e poi ripristina."""

    def __init__(self, username):
        self.username = username or ""
        self.previous = ""

    def __enter__(self):
        self.previous = current_user()
        binder = getattr(runtime, "request_state", None)
        if binder is not None:
            self.token = binder.bind(self.username)
        setter = getattr(runtime, "set_storage_user", None)
        if callable(setter):
            setter(self.username)
        return self

    def __exit__(self, *error):
        binder = getattr(runtime, "request_state", None)
        if binder is not None and getattr(self, "token", None) is not None:
            binder.unbind(self.token)
        setter = getattr(runtime, "set_storage_user", None)
        if callable(setter):
            setter(self.previous)
        return False


def use_api_owner(owner):
    """Applica i dati dell'utente a cui appartiene la chiave API."""
    if not owner:
        return
    set_current_user(owner)
    setter = getattr(runtime, "set_storage_user", None)
    if callable(setter):
        setter(owner)
    binder = getattr(runtime, "request_state", None)
    if binder is not None:
        binder.bind(owner)


def data_username(user):
    """Utente i cui dati personali usare; vuoto per amministratore o ospite."""
    user = user or {}
    username = user.get("username") or ""
    if not username:
        return ""
    if user.get("role") == "admin":
        return ""
    if username == (getattr(runtime.AUTH, "username", "") or ""):
        return ""
    return username


def effective_for(user):
    """Configurazione effettiva per l'utente della richiesta in corso."""
    username = data_username(user)
    with runtime.config_lock:
        base = runtime.config.copy()
    return effective_config(username, base)


def effective_config(username, base):
    """Configurazione personale sopra quella del server (che resta il default)."""
    merged = dict(base)
    if username:
        merged.update(overlay(username))
        # Il terminale di un utente lavora solo nella sua cartella: il percorso
        # del server resta all'amministratore.
        merged["workspace"] = user_workspace(username)
    return merged
