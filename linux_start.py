import json
import re
import threading
import time
from http.server import ThreadingHTTPServer
from pathlib import Path

from updater import auto_update

auto_update(notify=print, restart_required=False)

from env_service import apply_environment, default_env_file, load_env_file

apply_environment(load_env_file(default_env_file()))

import app
import shared_memory
from user_memory import install, validate_memories


MEMORY_FILE = app.CONFIG_FILE.with_name("memories.json")
SHARED_MEMORY_FILE = app.CONFIG_FILE.with_name("shared_memory.json")


def _memory_path():
    return app.user_state.path("memories.json", MEMORY_FILE)


def load_memories():
    try:
        with _memory_path().open("r", encoding="utf-8") as memory_file:
            saved = json.load(memory_file)
    except FileNotFoundError:
        return []
    return validate_memories(saved)


def save_memories(memories):
    app.save_json_file(_memory_path(), validate_memories(memories))


def _shared_memory_path():
    return app.user_state.path("shared_memory.json", SHARED_MEMORY_FILE)


def load_shared_memory():
    try:
        with _shared_memory_path().open("r", encoding="utf-8") as memory_file:
            saved = json.load(memory_file)
    except FileNotFoundError:
        return []
    except (OSError, ValueError) as error:
        print(f"shared_memory.json non leggibile: {error}")
        return []
    return shared_memory.validate_records(saved)


def save_shared_memory(records):
    clean = shared_memory.validate_records(records)
    memory_path = _shared_memory_path()
    # Conserva l'ultima versione leggibile prima di sovrascrivere.
    try:
        if memory_path.exists():
            backup = memory_path.with_name(memory_path.name + ".bak")
            backup.write_bytes(memory_path.read_bytes())
    except OSError as error:
        print(f"Backup memoria non riuscito: {error}")
    app.save_json_file(memory_path, clean)
    return clean


CHAT_FILE = app.CONFIG_FILE.with_name("chats.json")
CHAT_LOCK = threading.Lock()
# Le chat nuove usano 32 caratteri esadecimali; accettiamo anche gli UUID
# con trattini scritti dalle versioni precedenti, così la cronologia non si
# blocca dopo un aggiornamento.
CHAT_ID_PATTERN = re.compile(
    r"^(?:[a-f0-9]{32}|"
    r"[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12})$"
)
MAX_CHATS = 100
MAX_MESSAGES_PER_CHAT = 500
MAX_MESSAGE_CHARS = 12000


def _clean_artifacts(artifacts):
    if not isinstance(artifacts, list):
        return []
    clean = []
    for artifact in artifacts[:20]:
        if not isinstance(artifact, dict):
            continue
        filename = artifact.get("filename")
        url = artifact.get("url")
        if not isinstance(filename, str) or not isinstance(url, str):
            continue
        clean.append({"filename": filename[:200], "url": url[:2000]})
    return clean


def _clean_attachments(attachments):
    """Keep attachment labels so a reloaded chat shows what was sent."""
    if not isinstance(attachments, list):
        return []
    clean = []
    for attachment in attachments[:10]:
        if not isinstance(attachment, dict):
            continue
        name = attachment.get("name")
        kind = attachment.get("kind")
        if (
            not isinstance(name, str)
            or not name.strip()
            or kind not in {"text", "image"}
        ):
            continue
        item = {"name": name.strip()[:200], "kind": kind}
        mime_type = attachment.get("mime_type") or attachment.get("type")
        if isinstance(mime_type, str) and mime_type.strip():
            item["mime_type"] = mime_type.strip()[:120]
        clean.append(item)
    return clean


def _clean_chat(chat):
    """Ripulisce una conversazione invece di rifiutare l'intero archivio."""
    if not isinstance(chat, dict):
        return None
    chat_id = chat.get("id")
    if not isinstance(chat_id, str) or not CHAT_ID_PATTERN.fullmatch(chat_id):
        return None
    title = chat.get("title")
    if not isinstance(title, str) or not title.strip():
        title = "Nuova chat"
    title = title.strip()[:120]
    updated_at = chat.get("updated_at")
    if (
        not isinstance(updated_at, (int, float))
        or isinstance(updated_at, bool)
        or updated_at != updated_at
    ):
        updated_at = time.time()
    messages = chat.get("messages")
    if not isinstance(messages, list):
        messages = []
    clean_messages = []
    # Una chat lunga continua a funzionare: si conservano gli ultimi messaggi.
    for message in messages[-MAX_MESSAGES_PER_CHAT:]:
        if not isinstance(message, dict):
            continue
        role = message.get("role")
        if role not in {"user", "assistant"}:
            continue
        content = message.get("content")
        if not isinstance(content, str):
            content = "" if content is None else str(content)
        clean = {
            "role": role,
            "content": content[:MAX_MESSAGE_CHARS],
        }
        artifacts = _clean_artifacts(message.get("artifacts"))
        if artifacts:
            clean["artifacts"] = artifacts
        attachments = _clean_attachments(message.get("attachments"))
        if attachments:
            clean["attachments"] = attachments
        clean_messages.append(clean)
    return {
        "id": chat_id,
        "title": title,
        "pinned": bool(chat.get("pinned", False)),
        "updated_at": float(updated_at),
        "messages": clean_messages,
    }


def validate_chats(chats):
    if not isinstance(chats, list):
        return []
    clean_chats = {}
    for chat in chats:
        clean = _clean_chat(chat)
        if clean is None:
            continue
        # Con identificativi duplicati vince la versione più recente.
        previous = clean_chats.get(clean["id"])
        if previous is None or clean["updated_at"] >= previous["updated_at"]:
            clean_chats[clean["id"]] = clean
    ordered = sorted(
        clean_chats.values(), key=lambda item: item["updated_at"], reverse=True
    )
    return ordered[:MAX_CHATS]


def _chat_path():
    return app.user_state.path("chats.json", CHAT_FILE)


def load_chats():
    chat_path = _chat_path()
    try:
        with chat_path.open("r", encoding="utf-8") as state_file:
            saved = json.load(state_file)
    except FileNotFoundError:
        return []
    except (OSError, ValueError) as error:
        # Un file rovinato non deve rendere inutilizzabile la cronologia: lo
        # mettiamo da parte e ripartiamo da zero.
        backup = chat_path.with_name(f"chats.json.corrupt-{int(time.time())}")
        try:
            chat_path.replace(backup)
            print(f"chats.json non leggibile, copiato in {backup.name}: {error}")
        except OSError:
            print(f"chats.json non leggibile: {error}")
        return []
    return validate_chats(saved)


def save_chats(chats):
    clean = validate_chats(chats)
    chat_path = _chat_path()
    # Conserva l'ultima versione leggibile prima di sovrascrivere.
    try:
        if chat_path.exists():
            backup = chat_path.with_name(chat_path.name + ".bak")
            backup.write_bytes(chat_path.read_bytes())
    except OSError as error:
        print(f"Backup cronologia non riuscito: {error}")
    app.save_json_file(chat_path, clean)
    return clean


def collect_chat_search_documents():
    """Make saved conversations available to the global Ctrl+K search."""
    with CHAT_LOCK:
        chats = load_chats()
    documents = []
    for chat in chats:
        text = " ".join(
            message.get("content", "")
            for message in chat.get("messages", [])[-50:]
        )
        documents.append(
            app.make_document("chat", chat["id"], chat["title"], text)
        )
    return documents


app.search_extra_provider = collect_chat_search_documents
install(app, app.AppHandler, load_memories, save_memories)
shared_memory.install(
    app, app.AppHandler, load_shared_memory, save_shared_memory
)
app.fcm_push.install(app, app.AppHandler)


class LocalAppHandler(app.AppHandler):
    def _bind_chat_user(self):
        """Legame chat-utente per la richiesta corrente."""
        return app.request_state.bind(
            app.personal_data.data_username(self._current_user())
        )

    def _send_static(self, filename, content_type):
        try:
            body = (app.APP_DIR / "web" / filename).read_bytes()
        except OSError:
            self._send_json(404, {"error": "Risorsa interfaccia non disponibile."})
            return
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if not self._require_web_auth():
            return
        # Un solo legame per richiesta: nessuna rotta locale può leggere i dati
        # di un altro utente, anche se viene aggiunta in futuro.
        token = self._bind_chat_user()
        try:
            self._serve_local_get()
        finally:
            app.request_state.unbind(token)

    def _serve_local_get(self):
        if self.path == "/":
            try:
                body = (app.APP_DIR / "web" / "index.html").read_bytes()
                insert = (
                    b'<link rel="stylesheet" href="/chat-history.css">'
                    b'<script src="/chat-history.js" defer></script>'
                    b'<script src="/user-memory.js" defer></script>'
                )
                body = body.replace(b"</head>", insert + b"</head>")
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
                "connect-src 'self'; base-uri 'none'; frame-ancestors 'none'",
            )
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path == "/chat-history.js":
            self._send_static("chat-history.js", "text/javascript; charset=utf-8")
            return
        if self.path == "/chat-history.css":
            self._send_static("chat-history.css", "text/css; charset=utf-8")
            return
        if self.path == "/user-memory.js":
            self._send_static("user-memory.js", "text/javascript; charset=utf-8")
            return
        if self.path == "/api/chats":
            try:
                with CHAT_LOCK:
                    chats = load_chats()
                self._send_json(200, {"chats": chats})
            except Exception as error:
                print(f"Unable to load chats: {error}")
                self._send_json(500, {"error": "Impossibile caricare le conversazioni."})
            return
        super().do_GET()

    def do_POST(self):
        if not self._require_web_auth():
            return
        token = self._bind_chat_user()
        try:
            self._serve_local_post()
        finally:
            app.request_state.unbind(token)

    def _serve_local_post(self):
        if self.path != "/api/chats":
            super().do_POST()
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
                    replacement = validate_chats([chat])
                    if not replacement:
                        raise ValueError("Conversazione non valida.")
                    replacement = replacement[0]
                    index = next(
                        (
                            i for i, item in enumerate(chats)
                            if item["id"] == replacement["id"]
                        ),
                        None,
                    )
                    if index is None:
                        chats.append(replacement)
                    else:
                        chats[index] = replacement
                    self._send_json(200, {"chats": save_chats(chats)})
                    return
                if action == "delete":
                    chat_id = data.get("id")
                    if not isinstance(chat_id, str) or not CHAT_ID_PATTERN.fullmatch(chat_id):
                        raise ValueError("Identificativo conversazione non valido.")
                    chats = [chat for chat in chats if chat["id"] != chat_id]
                    self._send_json(200, {"chats": save_chats(chats)})
                    return
                raise ValueError("Azione conversazione non valida.")
        except ValueError as error:
            self._send_json(400, {"error": str(error)})
        except Exception as error:
            print(f"Unable to save chats: {error}")
            self._send_json(500, {"error": "Impossibile salvare le conversazioni."})


if __name__ == "__main__":
    app.prepare_local_model()
    app.start_power_manager()
    app.start_telegram_polling()
    app.start_workflow_scheduler()
    print(f"Apri http://{app.HOST}:{app.PORT} nel browser.")
    ThreadingHTTPServer((app.HOST, app.PORT), LocalAppHandler).serve_forever()
