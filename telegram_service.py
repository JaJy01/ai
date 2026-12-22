"""Client Telegram e promemoria."""

import json
import re
import time
import uuid
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import circolari_service
import github_report_service
import personal_data

runtime = None

def _telegram_api_result(request, timeout):
    try:
        with runtime.urlopen(request, timeout=timeout) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        error.close()
        raise RuntimeError("Telegram ha rifiutato la richiesta API.") from None
    except URLError:
        raise RuntimeError("Impossibile raggiungere l'API di Telegram.") from None
    except (OSError, TimeoutError):
        raise RuntimeError("Timeout durante la comunicazione con Telegram.") from None
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise RuntimeError("Telegram ha restituito una risposta non valida.") from None
    if not isinstance(result, dict) or result.get("ok") is not True:
        raise RuntimeError("Telegram non ha completato la richiesta API.")
    return result.get("result")


def telegram_api_call(token, method, parameters, timeout=15):
    request = Request(
        f"https://api.telegram.org/bot{token}/{method}",
        data=json.dumps(parameters).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    return runtime._telegram_api_result(request, timeout)


def _telegram_send_document(token, chat_id, filename, content, mime_type, caption=""):
    boundary = "----NOKK" + uuid.uuid4().hex
    parts = []
    for name, value in (("chat_id", str(chat_id)), ("caption", caption)):
        if not value:
            continue
        parts.append(
            (
                f"--{boundary}\\r\\n"
                f'Content-Disposition: form-data; name="{name}"\\r\\n\\r\\n'
                f"{value}\\r\\n"
            ).encode("utf-8")
        )
    parts.append(
        (
            f"--{boundary}\\r\\n"
            f'Content-Disposition: form-data; name="document"; '
            f'filename="{filename}"\\r\\n'
            f"Content-Type: {mime_type}\\r\\n\\r\\n"
        ).encode("utf-8")
        + content
        + b"\\r\\n"
    )
    parts.append(f"--{boundary}--\\r\\n".encode("utf-8"))
    request = Request(
        f"https://api.telegram.org/bot{token}/sendDocument",
        data=b"".join(parts),
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    runtime._telegram_api_result(request, 30)


def _telegram_planner_tasks():
    with runtime.config_lock:
        return [item.copy() for item in runtime.planner.get("tasks", [])]


def _telegram_reminder_now():
    return runtime._local_now(runtime.TELEGRAM_REMINDER_TIMEZONE)


def _telegram_memory_facts():
    loader = runtime.user_memory_loader
    if not callable(loader):
        return []
    try:
        facts = loader()
    except Exception as error:
        print(f"Telegram promemoria: memoria non disponibile: {error}")
        return []
    return facts if isinstance(facts, list) else []


def _telegram_reminder_loop(stop_event):
    while not stop_event.is_set():
        runtime._wait_while_paused(stop_event)
        if stop_event.is_set():
            return
        for username in personal_data.background_users():
            if stop_event.is_set():
                break
            with personal_data.user_context(username):
                try:
                    runtime._maybe_send_telegram_reminder()
                    runtime._maybe_send_task_reminders()
                    runtime._maybe_send_due_soon_reminders()
                    runtime._maybe_send_briefing()
                    circolari_service.check_due(runtime)
                    github_report_service.check_due(runtime)
                    runtime._maybe_send_push_reminders()
                    runtime._check_machine_alerts()
                except Exception as error:
                    print(f"Telegram promemoria ({username or 'server'}): {error}")
        stop_event.wait(20)


def _telegram_poll_loop(stop_event):
    published = {}
    while not stop_event.is_set():
        runtime._wait_while_paused(stop_event)
        if stop_event.is_set():
            return
        for username in personal_data.background_users():
            if stop_event.is_set():
                return
            with personal_data.user_context(username):
                with runtime.telegram_lock:
                    active_config = runtime.telegram_config.copy()
                token = active_config["token"]
                if not token:
                    continue
                if published.get(username) != token:
                    runtime.publish_telegram_commands(token)
                    published[username] = token
                try:
                    updates = runtime.telegram_api_call(
                        token,
                        "getUpdates",
                        {
                            "offset": active_config["offset"],
                            "timeout": 1,
                            "allowed_updates": ["message"],
                        },
                        timeout=10,
                    )
                    if not isinstance(updates, list):
                        raise RuntimeError(
                            "Telegram ha restituito aggiornamenti non validi."
                        )
                    for update in updates:
                        if stop_event.is_set():
                            return
                        if not isinstance(update, dict):
                            continue
                        update_id = update.get("update_id")
                        if not isinstance(update_id, int) or isinstance(
                            update_id, bool
                        ):
                            continue
                        with runtime.telegram_lock:
                            if token != runtime.telegram_config["token"]:
                                break
                            if update_id >= runtime.telegram_config["offset"]:
                                advanced = runtime.telegram_config.copy()
                                advanced["offset"] = update_id + 1
                                try:
                                    runtime.save_telegram_file(advanced)
                                except OSError:
                                    print(
                                        "Telegram: impossibile salvare la "
                                        "posizione degli aggiornamenti."
                                    )
                                    break
                                runtime.telegram_config.update(advanced)
                        runtime._handle_telegram_update(update)
                except RuntimeError as error:
                    if not stop_event.is_set():
                        print(f"Telegram ({username or 'server'}): {error}")
        stop_event.wait(1)
