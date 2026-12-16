import hashlib
import json
import os
import re
import threading
import time
from http.server import ThreadingHTTPServer

from env_service import (
    apply_environment, default_env_file, load_env_file, values_from_document,
)
from supabase_store import MISSING, SupabaseJSONStore

# Le variabili gestite dalla pagina Ambiente vanno applicate prima di importare
# app: alcuni moduli leggono os.environ durante l'importazione.
_BOOTSTRAP_STORAGE = SupabaseJSONStore.from_environment()
_env_document = (
    _BOOTSTRAP_STORAGE.load("env.json")
    if _BOOTSTRAP_STORAGE is not None else MISSING
)
if _env_document is MISSING:
    _env_startup = (
        {} if _BOOTSTRAP_STORAGE is not None
        else load_env_file(default_env_file())
    )
else:
    _env_startup = values_from_document(_env_document)
apply_environment(_env_startup)

import api_access
import app
import user_memory
import web_auth
from search import make_document

with app.environment_lock:
    app.environment_values.clear()
    app.environment_values.update(_env_startup)


USERNAME = os.environ.get("APP_USERNAME", "")
PASSWORD = os.environ.get("APP_PASSWORD", "")
CHAT_FILE = app.CONFIG_FILE.with_name("chats.json")
MEMORY_FILE = app.CONFIG_FILE.with_name("memories.json")
CHAT_ID_PATTERN = re.compile(r"^[a-f0-9]{32}$")
CHAT_LOCK = threading.Lock()

if not USERNAME or ":" in USERNAME:
    raise SystemExit("Set APP_USERNAME to a non-empty name without ':'.")
if len(PASSWORD) < 16:
    raise SystemExit("Set APP_PASSWORD to a password of at least 16 characters.")

AUTH_STATE_NAME = "nokk-auth.json"


def _read_auth_state():
    """Utenti e sessioni: Supabase quando c'è, altrimenti file locale."""
    if CHAT_STORAGE is not None:
        saved = CHAT_STORAGE.load(AUTH_STATE_NAME)
        return saved if isinstance(saved, dict) else {}
    path = app.CONFIG_FILE.with_name(AUTH_STATE_NAME)
    try:
        with path.open("r", encoding="utf-8") as state_file:
            saved = json.load(state_file)
    except (FileNotFoundError, ValueError, OSError):
        return {}
    return saved if isinstance(saved, dict) else {}


def _write_auth_state(state):
    if CHAT_STORAGE is not None:
        CHAT_STORAGE.save(AUTH_STATE_NAME, state)
        return
    app.save_json_file(app.CONFIG_FILE.with_name(AUTH_STATE_NAME), state)


def configure_auth():
    """Usa APP_USERNAME/APP_PASSWORD per l'amministratore dell'hosting."""
    app.AUTH = web_auth.AuthGate(
        state_file=None,
        username=USERNAME,
        env_password=PASSWORD,
        read_state=_read_auth_state,
        write_state=_write_auth_state,
    )


def config_from_state(saved):
    """Validate the configuration document stored in Supabase."""
    if not isinstance(saved, dict):
        raise RuntimeError("Supabase config.json must contain a JSON object.")
    workspace = saved.get("workspace", str(app.APP_DIR))
    if not isinstance(workspace, str) or not os.path.isdir(os.path.expanduser(workspace)):
        workspace = str(app.APP_DIR)
    try:
        return app.validate_config(
            saved.get("provider"), saved.get("model"), saved.get("api_key"),
            saved.get("terminal_enabled", False),
            saved.get("approval_mode", "manual"), workspace,
            saved.get("system_prompt", ""), saved.get("wake_phrase", "Nok"),
            saved.get("transcribe_model", ""),
            saved.get("wake_window_seconds", app.WAKE_WINDOW_DEFAULT),
            saved.get("tts_auto_play", False),
            saved.get("api_keys", {}),
            saved.get("notifications_enabled", False),
            base_url=saved.get("base_url", ""),
            models=saved.get("models", {}),
            weather_enabled=saved.get("weather_enabled", False),
            weather_city=saved.get("weather_city", ""),
            alerts_enabled=saved.get("alerts_enabled", False),
            alerts_disk_percent=saved.get("alerts_disk_percent", 90),
            alerts_memory_percent=saved.get("alerts_memory_percent", 92),
            auto_compact=saved.get("auto_compact", app.AUTO_COMPACT_DEFAULT),
            auto_compact_threshold=saved.get(
                "auto_compact_threshold", app.AUTO_COMPACT_THRESHOLD_DEFAULT
            ),
            briefing_enabled=saved.get("briefing_enabled", False),
            briefing_time=saved.get(
                "briefing_time", app.BRIEFING_DEFAULT_TIME
            ),
            home_assistant_url=saved.get("home_assistant_url", ""),
            home_assistant_token=saved.get("home_assistant_token", ""),
            circolari_url=saved.get(
                "circolari_url", "https://www.pacinotti.edu.it/circolare/"
            ),
            circolari_enabled=saved.get("circolari_enabled", True),
            github_report_enabled=saved.get("github_report_enabled", True),
            github_report_day=saved.get("github_report_day", 6),
            github_report_time=saved.get("github_report_time", "09:00"),
            public_url=saved.get(
                "public_url", "https://nokk.dpdns.org"
            ),
            image_base_url=saved.get("image_base_url", ""),
            image_model=saved.get("image_model", ""),
            image_api_key=saved.get("image_api_key", ""),
        )
    except ValueError as error:
        raise RuntimeError(f"Supabase configuration is invalid: {error}") from error


def _configure_supabase_storage():
    storage = _BOOTSTRAP_STORAGE or SupabaseJSONStore.from_environment()
    if storage is None:
        print("Supabase storage is not configured; using local JSON files.")
        return None

    def load_json(path):
        value = storage.load(storage_key(path.name))
        if value is not MISSING:
            return value
        if storage_username():
            return MISSING
        try:
            with path.open("r", encoding="utf-8") as state_file:
                value = json.load(state_file)
        except FileNotFoundError:
            return MISSING
        storage.save(storage_key(path.name), value)
        print(f"Imported existing {path.name} into Supabase.")
        return value

    def save_json(path, data):
        storage.save(storage_key(path.name), data)

    def load_jobs():
        saved = load_json(app.CONFIG_FILE.with_name("jobs.json"))
        if saved is MISSING:
            return []
        items = saved.get("jobs") if isinstance(saved, dict) else saved
        return items if isinstance(items, list) else []

    def save_jobs(jobs):
        save_json(
            app.CONFIG_FILE.with_name("jobs.json"),
            {"version": 1, "jobs": list(jobs)},
        )

    def load_config():
        saved = load_json(app.CONFIG_FILE)
        if saved is MISSING:
            return app.default_config()
        return config_from_state(saved)

    def load_workflows():
        saved = load_json(app.WORKFLOWS_FILE)
        if saved is MISSING:
            return []
        try:
            return app.validate_workflows(saved)
        except ValueError as error:
            raise RuntimeError(f"Supabase workflows are invalid: {error}") from error

    def load_push():
        saved = load_json(app.PUSH_FILE)
        if not isinstance(saved, dict):
            return {"version": 1, "vapid": {}, "subscriptions": [], "sent": {}}
        return {
            "version": 1,
            "vapid": saved.get("vapid") if isinstance(saved.get("vapid"), dict) else {},
            "subscriptions": saved.get("subscriptions")
            if isinstance(saved.get("subscriptions"), list) else [],
            "sent": saved.get("sent") if isinstance(saved.get("sent"), dict) else {},
        }

    def load_usage():
        saved = load_json(app.USAGE_FILE)
        if saved is MISSING:
            return {"version": 1, "days": {}}
        return app.validate_usage(saved)

    def load_planner():
        saved = load_json(app.PLANNER_FILE)
        if saved is MISSING:
            return app.default_planner()
        try:
            return app.validate_planner(saved)
        except ValueError as error:
            raise RuntimeError(f"Supabase planner data is invalid: {error}") from error

    def load_api():
        saved = load_json(app.API_FILE)
        if saved is MISSING:
            return app.default_api_config()
        try:
            return app.validate_api_config(saved)
        except ValueError as error:
            raise RuntimeError(f"Supabase api.json is invalid: {error}") from error

    def load_hub():
        saved = load_json(app.HUB_FILE)
        if saved is MISSING:
            return app.default_hub_settings()
        try:
            return app.validate_hub_settings(saved)
        except ValueError as error:
            raise RuntimeError(f"Supabase hub.json is invalid: {error}") from error

    def load_google_calendar():
        saved = load_json(app.GOOGLE_CALENDAR_FILE)
        if saved is MISSING:
            return app.default_google_calendar()
        try:
            return app.validate_google_calendar(saved)
        except ValueError as error:
            raise RuntimeError(
                f"Supabase google_calendar.json is invalid: {error}"
            ) from error

    def load_telegram():
        saved = load_json(app.TELEGRAM_FILE)
        if saved is MISSING:
            return {
                "token": None, "bot_username": None,
                "authorized_chats": [], "offset": 0,
                **app.default_telegram_reminder(),
            }
        if not isinstance(saved, dict):
            raise RuntimeError("Supabase telegram.json must contain a JSON object.")
        if saved.get("token") is None:
            if (
                saved.get("bot_username") is not None
                or saved.get("authorized_chats") != []
                or saved.get("offset", 0) != 0
            ):
                raise RuntimeError("Supabase Telegram configuration is invalid.")
            try:
                reminder = app.normalize_telegram_reminder(saved)
            except ValueError as error:
                raise RuntimeError(
                    "Supabase Telegram configuration is invalid."
                ) from error
            return {
                "token": None, "bot_username": None,
                "authorized_chats": [], "offset": 0,
                **reminder,
            }
        if (
            not isinstance(saved.get("token"), str)
            or not app.TELEGRAM_TOKEN_PATTERN.fullmatch(saved["token"])
            or not isinstance(saved.get("bot_username"), str)
            or not isinstance(saved.get("authorized_chats"), list)
            or any(
                not isinstance(chat_id, str)
                or not re.fullmatch(r"-?[0-9]+", chat_id)
                for chat_id in saved["authorized_chats"]
            )
            or not isinstance(saved.get("offset", 0), int)
            or isinstance(saved.get("offset", 0), bool)
            or saved.get("offset", 0) < 0
        ):
            raise RuntimeError("Supabase Telegram configuration is invalid.")
        try:
            reminder = app.normalize_telegram_reminder(saved)
        except ValueError as error:
            raise RuntimeError(
                "Supabase Telegram configuration is invalid."
            ) from error
        return {
            "token": saved["token"],
            "bot_username": saved["bot_username"],
            "authorized_chats": list(dict.fromkeys(saved["authorized_chats"])),
            "offset": saved.get("offset", 0),
            **reminder,
        }

    def load_hub():
        saved = load_json(app.HUB_FILE)
        if saved is MISSING:
            return app.default_hub_settings()
        try:
            return app.validate_hub_settings(saved)
        except ValueError as error:
            raise RuntimeError(
                f"Supabase hub.json is invalid: {error}"
            ) from error

    app.config = load_config()
    app.workflows[:] = load_workflows()
    app.planner.clear()
    app.planner.update(load_planner())
    app.usage.clear()
    app.usage.update(load_usage())
    app.push.clear()
    app.push.update(load_push())
    app.telegram_config.clear()
    app.telegram_config.update(load_telegram())
    app.google_calendar_config.clear()
    app.google_calendar_config.update(load_google_calendar())
    app.api_config.clear()
    app.api_config.update(load_api())
    app.hub_settings.clear()
    app.hub_settings.update(load_hub())
    app.save_json_file = save_json
    app.save_config_file = lambda data: save_json(app.CONFIG_FILE, data)
    app.save_telegram_file = lambda data: save_json(app.TELEGRAM_FILE, data)
    app.save_google_calendar_file = lambda data: save_json(
        app.GOOGLE_CALENDAR_FILE, data
    )
    app.save_api_file = lambda data: save_json(app.API_FILE, data)
    app.save_hub_file = lambda data: save_json(app.HUB_FILE, data)
    app.load_chat_jobs = load_jobs
    app.save_chat_jobs = save_jobs

    def set_storage_user(username):
        target = "" if username == getattr(app.AUTH, "username", "") else (username or "")
        if target == storage_username():
            return
        STORAGE_USER.username = target
        plan = load_json(app.PLANNER_FILE)
        try:
            data = app.default_planner() if plan is MISSING else app.validate_planner(plan)
        except ValueError:
            data = app.default_planner()
        app.planner.clear()
        app.planner.update(data)
        saved_usage = load_json(app.USAGE_FILE)
        app.usage.clear()
        app.usage.update(
            {"version": 1, "days": {}} if saved_usage is MISSING
            else app.validate_usage(saved_usage)
        )
        saved_push = load_json(app.PUSH_FILE)
        app.push.clear()
        if saved_push is MISSING or not isinstance(saved_push, dict):
            app.push.update({"version": 1, "vapid": {}, "subscriptions": [], "sent": {}})
        else:
            app.push.update(saved_push)
        app.workflows[:] = load_workflows()
        app.telegram_config.clear()
        app.telegram_config.update(load_telegram())
        app.api_config.clear()
        app.api_config.update(load_api())
        app.google_calendar_config.clear()
        app.google_calendar_config.update(load_google_calendar())
        app.hub_settings.clear()
        app.hub_settings.update(load_hub())

    app.set_storage_user = set_storage_user

    domain_files = {
        "planner": "planner.json", "workflows": "workflows.json",
        "usage": "usage.json", "push": "push.json",
        "telegram": "telegram.json", "api": "api.json",
        "calendar": "google_calendar.json", "hub": "hub.json",
    }
    domain_loaders = {
        "planner": load_planner, "workflows": load_workflows,
        "usage": load_usage, "push": load_push,
        "telegram": load_telegram, "api": load_api,
        "calendar": load_google_calendar, "hub": load_hub,
    }

    def request_load(username, domain):
        previous = storage_username()
        STORAGE_USER.username = username
        try:
            return domain_loaders[domain]()
        finally:
            STORAGE_USER.username = previous

    def request_save(username, domain, value):
        previous = storage_username()
        STORAGE_USER.username = username
        try:
            state_save(domain_files[domain], value)
        finally:
            STORAGE_USER.username = previous

    app.request_state.configure(request_load, request_save)
    return storage


STORAGE_USER = threading.local()
USER_STATE_FILES = frozenset({
    "planner.json", "chats.json", "memories.json", "jobs.json",
    "usage.json", "push.json", "workflows.json", "telegram.json",
    "google_calendar.json", "api.json", "hub.json", "circolari.json",
    "github_report.json", "local_apps.json",
})


def storage_username():
    return getattr(STORAGE_USER, "username", "") or ""


def storage_key(name):
    user = storage_username()
    if name in USER_STATE_FILES and user:
        safe = re.sub(r"[^A-Za-z0-9_.-]", "_", user)[:64]
        return f"user/{safe}/{name}"
    return name


CHAT_STORAGE = _configure_supabase_storage()
def state_load(name):
    if CHAT_STORAGE is None:
        return MISSING
    return CHAT_STORAGE.load(storage_key(name))


def state_save(name, value):
    if CHAT_STORAGE is None:
        return
    CHAT_STORAGE.save(storage_key(name), value)


# Lo scraper delle circolari legge lo stato per-utente da Supabase.
app.state_load = state_load


# La ricerca di una chiave legge api.json per ogni utente: senza cache ogni
# richiesta API farebbe molte letture Supabase. La cache è breve e limitata.
_API_KEY_CACHE = {}
_API_KEY_CACHE_TTL = 30.0
_API_KEY_CACHE_MAX = 64
_API_KEY_CACHE_LOCK = threading.Lock()


def lookup_hosted_api_key(presented):
    """Cerca la chiave API di un utente, con una cache breve."""
    if not isinstance(presented, str) or not presented:
        return "", None
    digest = hashlib.sha256(presented.encode("utf-8")).hexdigest()
    now = time.time()
    with _API_KEY_CACHE_LOCK:
        cached = _API_KEY_CACHE.get(digest)
        if cached and cached[0] > now:
            owner, record = cached[1], cached[2]
            return owner, (dict(record) if isinstance(record, dict) else record)
    owner, record = _find_hosted_api_key(presented)
    with _API_KEY_CACHE_LOCK:
        if len(_API_KEY_CACHE) >= _API_KEY_CACHE_MAX:
            for key in [k for k, item in _API_KEY_CACHE.items() if item[0] <= now]:
                _API_KEY_CACHE.pop(key, None)
            if len(_API_KEY_CACHE) >= _API_KEY_CACHE_MAX:
                _API_KEY_CACHE.pop(next(iter(_API_KEY_CACHE)))
        _API_KEY_CACHE[digest] = (
            now + _API_KEY_CACHE_TTL,
            owner,
            dict(record) if isinstance(record, dict) else record,
        )
    return owner, record


def _find_hosted_api_key(presented):
    """Cerca la chiave API di un utente nello storage Supabase."""
    auth = getattr(app, "AUTH", None)
    lister = getattr(auth, "list_users", None)
    if CHAT_STORAGE is None or not callable(lister):
        return "", None
    previous = storage_username()
    try:
        for user in lister():
            name = user.get("username") if isinstance(user, dict) else ""
            if not name or name == getattr(auth, "username", ""):
                continue
            STORAGE_USER.username = name
            saved = state_load("api.json")
            if not isinstance(saved, dict) or not saved.get("enabled"):
                continue
            record = api_access.find_api_key(saved, presented)
            if record is not None:
                return name, record
    finally:
        STORAGE_USER.username = previous
    return "", None


app.API_KEY_LOOKUP = lookup_hosted_api_key


def load_memories():
    if CHAT_STORAGE is not None:
        saved = state_load("memories.json")
        if saved is MISSING:
            return []
        return user_memory.validate_memories(saved)
    try:
        with MEMORY_FILE.open("r", encoding="utf-8") as memory_file:
            saved = json.load(memory_file)
    except FileNotFoundError:
        return []
    return user_memory.validate_memories(saved)


def save_memories(memories):
    validated = user_memory.validate_memories(memories)
    if CHAT_STORAGE is not None:
        state_save("memories.json", validated)
    else:
        app.save_json_file(MEMORY_FILE, validated)
    return validated


def validate_chat_artifacts(artifacts):
    if not isinstance(artifacts, list) or len(artifacts) > 10:
        raise ValueError("Allegati conversazione non validi.")
    safe = []
    for artifact in artifacts:
        if (
            not isinstance(artifact, dict)
            or not isinstance(artifact.get("filename"), str)
            or not artifact["filename"]
            or len(artifact["filename"]) > 200
            or not isinstance(artifact.get("mime_type"), str)
            or len(artifact["mime_type"]) > 100
            or not isinstance(artifact.get("bytes"), int)
            or isinstance(artifact.get("bytes"), bool)
            or artifact["bytes"] < 0
            or not isinstance(artifact.get("url"), str)
            or not re.fullmatch(r"/api/exports/[a-f0-9]{32}", artifact["url"])
        ):
            raise ValueError("Allegato conversazione non valido.")
        safe.append({
            "filename": artifact["filename"],
            "mime_type": artifact["mime_type"],
            "bytes": artifact["bytes"],
            "url": artifact["url"],
        })
    return safe


def validate_chats(chats):
    if not isinstance(chats, list) or len(chats) > 100:
        raise ValueError("Puoi conservare al massimo 100 conversazioni.")
    validated = []
    seen_ids = set()
    for chat in chats:
        if not isinstance(chat, dict):
            raise ValueError("Formato conversazione non valido.")
        chat_id = chat.get("id")
        title = chat.get("title")
        updated_at = chat.get("updated_at")
        messages = chat.get("messages")
        if not isinstance(chat_id, str) or not CHAT_ID_PATTERN.fullmatch(chat_id):
            raise ValueError("Identificativo conversazione non valido.")
        if chat_id in seen_ids:
            raise ValueError("Gli identificativi delle conversazioni devono essere unici.")
        if not isinstance(title, str) or len(title) > 120:
            raise ValueError("Titolo conversazione non valido.")
        if not isinstance(updated_at, (int, float)) or isinstance(updated_at, bool):
            raise ValueError("Data conversazione non valida.")
        if not isinstance(messages, list) or len(messages) > 500:
            raise ValueError("La conversazione supera il limite di messaggi.")
        safe_messages = []
        for message in messages:
            if (
                not isinstance(message, dict)
                or message.get("role") not in {"user", "assistant"}
                or not isinstance(message.get("content"), str)
                or len(message["content"]) > 12000
            ):
                raise ValueError("Messaggio conversazione non valido.")
            safe_message = {"role": message["role"], "content": message["content"]}
            artifacts = message.get("artifacts")
            if artifacts is not None:
                safe_message["artifacts"] = validate_chat_artifacts(artifacts)
            attachments = message.get("attachments")
            if isinstance(attachments, list):
                safe_attachments = []
                for attachment in attachments[:10]:
                    if (
                        not isinstance(attachment, dict)
                        or not isinstance(attachment.get("name"), str)
                        or attachment.get("kind") not in {"text", "image"}
                    ):
                        continue
                    item = {
                        "name": attachment["name"][:200],
                        "kind": attachment["kind"],
                    }
                    mime_type = attachment.get("mime_type") or attachment.get("type")
                    if isinstance(mime_type, str) and mime_type.strip():
                        item["mime_type"] = mime_type.strip()[:120]
                    safe_attachments.append(item)
                if safe_attachments:
                    safe_message["attachments"] = safe_attachments
            safe_messages.append(safe_message)
        seen_ids.add(chat_id)
        validated.append({
            "id": chat_id, "title": title,
            "pinned": bool(chat.get("pinned", False)),
            "updated_at": updated_at,
            "messages": safe_messages,
        })
    return sorted(validated, key=lambda chat: chat["updated_at"], reverse=True)


def load_chats():
    if CHAT_STORAGE is not None:
        saved = state_load("chats.json")
        if saved is MISSING:
            if storage_username():
                # La cronologia del server appartiene all'amministratore: un
                # utente nuovo comincia con la propria, vuota.
                return []
            try:
                with CHAT_FILE.open("r", encoding="utf-8") as state_file:
                    saved = json.load(state_file)
            except FileNotFoundError:
                return []
            state_save("chats.json", saved)
            print("Imported existing chats.json into Supabase.")
    else:
        try:
            with CHAT_FILE.open("r", encoding="utf-8") as state_file:
                saved = json.load(state_file)
        except FileNotFoundError:
            return []
    return validate_chats(saved)


def save_chats(chats):
    validated = validate_chats(chats)
    if CHAT_STORAGE is not None:
        state_save("chats.json", validated)
    else:
        app.save_json_file(CHAT_FILE, validated)
    return validated


class AuthenticatedAppHandler(app.AppHandler):
    def _send_chat_script(self):
        try:
            body = (app.APP_DIR / "web" / "chat-history.js").read_bytes()
        except OSError:
            self._send_json(404, {"error": "Script cronologia chat non disponibile."})
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/javascript; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _send_chat_styles(self):
        try:
            body = (app.APP_DIR / "web" / "chat-history.css").read_bytes()
        except OSError:
            self._send_json(404, {"error": "Stile cronologia chat non disponibile."})
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/css; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _send_user_memory_script(self):
        try:
            body = (app.APP_DIR / "web" / "user-memory.js").read_bytes()
        except OSError:
            self._send_json(404, {"error": "Script memoria non disponibile."})
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/javascript; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _send_home(self):
        try:
            body = (app.APP_DIR / "web" / "index.html").read_bytes()
            body = body.replace(
                b"</head>",
                b'<link rel="stylesheet" href="/chat-history.css">'
                b'<script src="/chat-history.js" defer></script>'
                b'<script src="/user-memory.js" defer></script></head>',
            )
        except OSError:
            self._send_json(500, {"error": "Interfaccia web non disponibile."})
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self'; script-src 'self'; "
            "connect-src 'self'; media-src 'self' https: http: blob:; "
            "base-uri 'none'; frame-ancestors 'none'",
        )
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if app.local_apps_service.intercept(self, app):
            return
        # Google redirects the browser here without Basic credentials; the
        # single-use OAuth state ties the callback to an authenticated start.
        path = self.path.split("?", 1)[0]
        if path != "/oauth/google/callback" and not path.startswith(
            app.API_PREFIX
        ):
            # /api/v1/* carries its own key instead of the browser password.
            if not self._require_web_auth():
                return
        if self.path == "/":
            self._send_home()
            return
        if self.path == "/chat-history.js":
            self._send_chat_script()
            return
        if self.path == "/chat-history.css":
            self._send_chat_styles()
            return
        if self.path == "/user-memory.js":
            self._send_user_memory_script()
            return
        if self.path == "/api/chats":
            if not self._require_permission("chat"):
                return
            try:
                with CHAT_LOCK:
                    chats = load_chats()
                self._send_json(200, {"chats": chats})
            except Exception as error:
                print(f"Unable to load chats: {error}")
                self._send_json(502, {"error": "Impossibile caricare le conversazioni."})
            return
        super().do_GET()

    def do_POST(self):
        if app.local_apps_service.intercept(self, app):
            return
        if not self.path.startswith(app.API_PREFIX):
            if not self._require_web_auth():
                return
        if self.path != "/api/chats":
            super().do_POST()
            return
        if not self._require_permission("chat"):
            return
        try:
            data = self._read_json()
            if not isinstance(data, dict):
                raise ValueError("La richiesta deve essere un oggetto JSON.")
            action = data.get("action")
            with CHAT_LOCK:
                chats = load_chats()
                if action == "save":
                    chat = data.get("chat")
                    if not isinstance(chat, dict):
                        raise ValueError("Conversazione non valida.")
                    chat_id = chat.get("id")
                    if not isinstance(chat_id, str) or not CHAT_ID_PATTERN.fullmatch(chat_id):
                        raise ValueError("Identificativo conversazione non valido.")
                    replacement = validate_chats([chat])[0]
                    index = next((i for i, item in enumerate(chats) if item["id"] == chat_id), None)
                    if index is None:
                        if len(chats) >= 100:
                            raise ValueError("Hai raggiunto il limite di 100 conversazioni.")
                        chats.append(replacement)
                    else:
                        chats[index] = replacement
                    chats = save_chats(chats)
                    self._send_json(200, {"chats": chats})
                    return
                if action == "delete":
                    chat_id = data.get("id")
                    if not isinstance(chat_id, str) or not CHAT_ID_PATTERN.fullmatch(chat_id):
                        raise ValueError("Identificativo conversazione non valido.")
                    chats = [chat for chat in chats if chat["id"] != chat_id]
                    chats = save_chats(chats)
                    self._send_json(200, {"chats": chats})
                    return
                raise ValueError("Azione conversazione non valida.")
        except ValueError as error:
            self._send_json(400, {"error": str(error)})
        except Exception as error:
            print(f"Unable to save chats: {error}")
            self._send_json(502, {"error": "Impossibile salvare le conversazioni."})


def collect_chat_search_documents():
    """Saved conversations are searchable too on the hosted branch."""
    try:
        with CHAT_LOCK:
            chats = load_chats()
    except Exception:  # noqa: BLE001 - search must not break on storage
        return []
    documents = []
    for chat in chats[:100]:
        text = "\n".join(
            message.get("content", "") for message in chat["messages"][-12:]
        )
        documents.append(
            make_document("chat", chat["id"], chat["title"], text)
        )
    return documents


app.search_extra_provider = collect_chat_search_documents

user_memory.install(app, AuthenticatedAppHandler, load_memories, save_memories)


if __name__ == "__main__":
    configure_auth()
    app.HOST = "0.0.0.0"
    app.PORT = int(os.environ.get("PORT", "10000"))
    app.start_telegram_polling()
    app.start_workflow_scheduler()
    print("Web search: " + ", ".join(app.search_providers()), flush=True)
    print(f"NOKK listening on {app.HOST}:{app.PORT}", flush=True)
    ThreadingHTTPServer((app.HOST, app.PORT), AuthenticatedAppHandler).serve_forever()
