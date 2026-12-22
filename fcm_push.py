"""Notifiche push vere per NOKK Mobile con Firebase Cloud Messaging (HTTP v1).

I telefoni registrano qui il proprio token FCM. Quando un job va in attesa di
approvazione, NOKK invia una push con i dati per aprire la chat giusta. Senza
un service account Firebase configurato il modulo scrive solo nel log e non
blocca l'approvazione normale.
"""

import base64
import json
import os
import re
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import Request, urlopen

from config_service import (
    APPROVAL_TIMEOUT_DEFAULT,
    APPROVAL_TIMEOUT_MAX,
    APPROVAL_TIMEOUT_MIN,
)


FCM_SCOPE = "https://www.googleapis.com/auth/firebase.messaging"
TOKEN_URL = "https://oauth2.googleapis.com/token"
SEND_URL = "https://fcm.googleapis.com/v1/projects/{project}/messages:send"
APPROVAL_SOURCES = ("phone", "web", "cli", "unknown")
TOKEN_PATTERN = re.compile(r"^[A-Za-z0-9_:.\-]{20,4096}$")
CHAT_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
MAX_DEVICES = 20
REQUEST_TIMEOUT = 8

_token_lock = threading.Lock()
_token_cache = {}


def _app():
    """Il modulo app, importato solo quando serve (evita cicli di import)."""
    import app as app_module

    return app_module


def clean_chat_id(value):
    """Accetta solo un identificativo chat semplice; altrimenti stringa vuota."""
    if not isinstance(value, str):
        return ""
    value = value.strip()
    return value if CHAT_ID_PATTERN.fullmatch(value) else ""


def approval_source(value):
    """Chi ha risposto all'approvazione: phone, web, cli o unknown."""
    if value is None or value == "":
        return "unknown"
    if not isinstance(value, str):
        raise ValueError("Origine dell'approvazione non valida.")
    value = value.strip().lower()
    if value not in APPROVAL_SOURCES:
        raise ValueError(
            "Origine dell'approvazione non valida: usa phone, web, cli o unknown."
        )
    return value


def approval_timeout(config):
    """Secondi di attesa dell'approvazione, con un limite ragionevole."""
    value = None
    if isinstance(config, dict):
        value = config.get("approval_timeout_seconds")
    if isinstance(value, bool) or not isinstance(value, int):
        return APPROVAL_TIMEOUT_DEFAULT
    return max(APPROVAL_TIMEOUT_MIN, min(value, APPROVAL_TIMEOUT_MAX))


def validate_device_token(value):
    if not isinstance(value, str) or not TOKEN_PATTERN.fullmatch(value.strip()):
        raise ValueError("Token push del telefono non valido.")
    return value.strip()


# ---------------------------------------------------------------------------
# Archivio dei dispositivi (nel file push.json, uno per utente)
# ---------------------------------------------------------------------------

def _push_path(app_module):
    return app_module.user_state.path("push.json", app_module.PUSH_FILE)


def _read_state(app_module):
    try:
        saved = json.loads(_push_path(app_module).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return saved if isinstance(saved, dict) else {}


def clear_devices(state):
    devices = state.get("fcm_devices") if isinstance(state, dict) else None
    if not isinstance(devices, list):
        return []
    clean = []
    seen = set()
    for item in devices:
        if not isinstance(item, dict):
            continue
        token = item.get("token")
        if not isinstance(token, str) or token in seen:
            continue
        if not TOKEN_PATTERN.fullmatch(token):
            continue
        platform = item.get("platform")
        entry = {
            "token": token,
            "platform": platform if isinstance(platform, str) else "android",
            "created_at": item.get("created_at"),
            "updated_at": item.get("updated_at"),
        }
        clean.append(entry)
        seen.add(token)
    return clean[-MAX_DEVICES:]


def list_devices():
    app_module = _app()
    return clear_devices(_read_state(app_module))


def save_devices(devices):
    app_module = _app()
    state = _read_state(app_module)
    state["fcm_devices"] = clear_devices({"fcm_devices": devices})
    app_module.save_json_file(_push_path(app_module), state)
    return state["fcm_devices"]


def register_device(data):
    """Aggiunge o aggiorna il token push del telefono dell'utente corrente."""
    if not isinstance(data, dict):
        raise ValueError("Dati del dispositivo non validi.")
    token = validate_device_token(data.get("token") or data.get("fcm_token"))
    platform = data.get("platform", "android")
    if not isinstance(platform, str) or not platform.strip():
        platform = "android"
    platform = platform.strip().lower()[:20]
    now = time.time()
    devices = [item for item in list_devices() if item["token"] != token]
    devices.append({
        "token": token,
        "platform": platform,
        "created_at": now,
        "updated_at": now,
    })
    devices = save_devices(devices)
    return {"ok": True, "devices": len(devices)}


def remove_device(data=None, token=None):
    """Toglie il token del telefono; senza token non fa nulla."""
    if not isinstance(data, dict):
        data = {}
    token = token or data.get("token") or data.get("fcm_token")
    if not isinstance(token, str) or not token.strip():
        raise ValueError("Token push del telefono non valido.")
    token = token.strip()
    devices = [item for item in list_devices() if item["token"] != token]
    devices = save_devices(devices)
    return {"ok": True, "devices": len(devices)}


# ---------------------------------------------------------------------------
# Firebase Cloud Messaging HTTP v1
# ---------------------------------------------------------------------------

def service_account(config=None):
    """Legge il service account Firebase da FCM_SERVICE_ACCOUNT_JSON o config."""
    raw = os.environ.get("FCM_SERVICE_ACCOUNT_JSON", "").strip()
    if not raw and isinstance(config, dict):
        saved = config.get("fcm_service_account_json")
        if isinstance(saved, str):
            raw = saved.strip()
    if not raw:
        return None
    try:
        account = json.loads(raw)
    except ValueError:
        print("FCM non configurato: FCM_SERVICE_ACCOUNT_JSON non è JSON valido.")
        return None
    if not isinstance(account, dict):
        print("FCM non configurato: il service account deve essere un oggetto JSON.")
        return None
    for key in ("client_email", "private_key", "project_id"):
        if not isinstance(account.get(key), str) or not account[key].strip():
            print(f"FCM non configurato: manca {key} nel service account.")
            return None
    return account


def _b64(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b"=")


def _signed_assertion(account, now=None):
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding

    issued = int(now if now is not None else time.time())
    header = _b64(json.dumps({"alg": "RS256", "typ": "JWT"}).encode("utf-8"))
    claims = _b64(json.dumps({
        "iss": account["client_email"],
        "scope": FCM_SCOPE,
        "aud": TOKEN_URL,
        "iat": issued,
        "exp": issued + 3600,
    }).encode("utf-8"))
    signing_input = header + b"." + claims
    key = serialization.load_pem_private_key(
        account["private_key"].encode("utf-8"), password=None
    )
    signature = key.sign(signing_input, padding.PKCS1v15(), hashes.SHA256())
    return (signing_input + b"." + _b64(signature)).decode("ascii")


def access_token(account, opener=None, now=None):
    """Token OAuth2 del service account, riusato finché è valido."""
    current = now if now is not None else time.time()
    cache_key = account["client_email"]
    with _token_lock:
        cached = _token_cache.get(cache_key)
        if cached and cached["expires_at"] > current + 60:
            return cached["token"]
    opener = opener or urlopen
    body = urlencode({
        "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
        "assertion": _signed_assertion(account, current),
    }).encode("utf-8")
    request = Request(
        TOKEN_URL,
        data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    with opener(request, timeout=REQUEST_TIMEOUT) as response:
        result = json.loads(response.read() or b"{}")
    token = result.get("access_token") if isinstance(result, dict) else None
    if not isinstance(token, str) or not token:
        raise RuntimeError("Firebase non ha restituito un token di accesso.")
    expires_in = result.get("expires_in")
    if not isinstance(expires_in, (int, float)) or expires_in <= 0:
        expires_in = 3600
    with _token_lock:
        _token_cache[cache_key] = {
            "token": token,
            "expires_at": current + expires_in,
        }
    return token


def build_approval_payload(job_id, action, chat_id):
    """Dati che NOKK Mobile usa per aprire la chat del comando."""
    action = action if isinstance(action, dict) else {}
    command = action.get("command")
    workspace = action.get("workspace")
    return {
        "type": "approval",
        "title": "NOKK chiede un'approvazione",
        "command": command if isinstance(command, str) else "",
        "workspace": workspace if isinstance(workspace, str) else "",
        "job_id": job_id if isinstance(job_id, str) else "",
        "chat_id": clean_chat_id(chat_id),
    }


def send_to_device(account, device_token, data, opener=None):
    """Invia un messaggio dati FCM. False se il token non è più valido."""
    opener = opener or urlopen
    token = access_token(account, opener=opener)
    payload = {
        "message": {
            "token": device_token,
            "data": {key: str(value) for key, value in data.items()},
            "android": {"priority": "high"},
        }
    }
    request = Request(
        SEND_URL.format(project=account["project_id"]),
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with opener(request, timeout=REQUEST_TIMEOUT) as response:
            response.read()
        return True
    except HTTPError as error:
        if error.code in (404, 410):
            return False
        raise


def send_approval_push(job_id, action, chat_id, config=None, opener=None):
    """Invia la push di approvazione a tutti i telefoni dell'utente."""
    account = service_account(config)
    if account is None:
        print("Push approvazione non inviata: FCM non configurato.")
        return 0
    devices = list_devices()
    if not devices:
        return 0
    payload = build_approval_payload(job_id, action, chat_id)
    dead = []
    delivered = 0
    for device in devices:
        try:
            if send_to_device(account, device["token"], payload, opener=opener):
                delivered += 1
            else:
                dead.append(device["token"])
        except (HTTPError, URLError, OSError, TimeoutError, RuntimeError) as error:
            print(f"Push approvazione non riuscita: {error}")
    if dead:
        save_devices([
            item for item in list_devices() if item["token"] not in dead
        ])
    return delivered


def notify_approval(job_id, action, chat_id, config=None):
    """Punto d'ingresso usato da _wait_for_approval; non solleva mai errori."""
    try:
        return send_approval_push(job_id, action, chat_id, config=config)
    except Exception as error:  # noqa: BLE001 - l'approvazione deve continuare
        print(f"Push approvazione non inviata: {error}")
        return 0


# ---------------------------------------------------------------------------
# Rotte HTTP: /api/push/devices
# ---------------------------------------------------------------------------

def _bind_user(handler):
    app_module = _app()
    token = handler._current_user() if hasattr(handler, "_current_user") else None
    username = app_module.personal_data.data_username(token)
    return app_module.request_state.bind(username)


def _device_token_from_request(handler):
    values = {
        key: item[0]
        for key, item in parse_qs(urlsplit(handler.path).query).items()
    }
    if values.get("token"):
        return values["token"]
    try:
        data = handler._read_json()
    except ValueError:
        return None
    return data.get("token") if isinstance(data, dict) else None


def install(app, handler_class):
    """Aggiunge POST e DELETE /api/push/devices al gestore HTTP."""
    if getattr(handler_class, "_fcm_push_installed", False):
        return
    original_post = handler_class.do_POST
    original_delete = getattr(handler_class, "do_DELETE", None)

    def do_post(self):
        if self.path.split("?", 1)[0] != "/api/push/devices":
            return original_post(self)
        if not self._require_web_auth():
            return
        token = _bind_user(self)
        try:
            try:
                data = self._read_json()
                if not isinstance(data, dict):
                    raise ValueError("Dati del dispositivo non validi.")
                self._send_json(200, register_device(data))
            except ValueError as error:
                self._send_json(400, {"error": str(error)})
            except Exception as error:  # noqa: BLE001 - the browser expects JSON
                print(f"Dispositivo push non salvato: {error}")
                self._send_json(500, {"error": "Impossibile salvare il telefono."})
        finally:
            _app().request_state.unbind(token)

    def do_delete(self):
        if self.path.split("?", 1)[0] != "/api/push/devices":
            if original_delete is not None:
                return original_delete(self)
            return self._send_json(404, {"error": "Endpoint non trovato."})
        if not self._require_web_auth():
            return
        token = _bind_user(self)
        try:
            try:
                self._send_json(200, remove_device(token=_device_token_from_request(self)))
            except ValueError as error:
                self._send_json(400, {"error": str(error)})
            except Exception as error:  # noqa: BLE001 - the browser expects JSON
                print(f"Dispositivo push non rimosso: {error}")
                self._send_json(500, {"error": "Impossibile rimuovere il telefono."})
        finally:
            _app().request_state.unbind(token)

    handler_class.do_POST = do_post
    handler_class.do_DELETE = do_delete
    handler_class._fcm_push_installed = True
