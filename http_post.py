"""Dispatch delle richieste POST dell'interfaccia web."""

import json
import os
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit

import local_apps_service
import nokk_workspace
from bot_routes import handle_bot_pipelines, handle_bots
from image_routes import test_image_provider


def dispatch_post(self, runtime):
    if local_apps_service.intercept(self, runtime):
        return
    if not self._require_web_auth():
        return
    if self.path.startswith(runtime.API_PREFIX):
        self._handle_api_post()
        return
    approval_match = re.fullmatch(
        r"/api/jobs/([a-f0-9]{32})/approval", self.path
    )
    cancel_match = re.fullmatch(
        r"/api/jobs/([a-f0-9]{32})/cancel", self.path
    )
    if self.path == "/api/logout":
        try:
            logout_data = self._read_json()
        except ValueError:
            logout_data = None
        self._handle_logout(logout_data if isinstance(logout_data, dict) else None)
        return
    if self.path not in {
        "/api/config", "/api/chat", "/api/workflows", "/api/extract",
        "/api/planner", "/api/planner/import", "/api/workflows/run",
        "/api/reminders", "/api/telegram",
        "/api/google-calendar", "/api/api-keys", "/api/transcribe",
        "/api/world", "/api/godseye", "/api/hub", "/api/maintenance",
        "/api/power", "/api/models",
        "/api/provider-test", "/api/image-provider-test", "/api/env",
        "/api/machine", "/api/login",
        "/api/password", "/api/setup", "/api/plugins", "/api/mcp",
        "/api/users", "/api/chat/compact", "/api/bots",
        "/api/bot-pipelines", "/api/workspace",
    } and not approval_match and not cancel_match:
        self._send_json(404, {"error": "Endpoint non trovato."})
        return
    try:
        data = self._read_json()
        if not isinstance(data, dict):
            raise ValueError("Il corpo della richiesta deve essere un oggetto JSON.")
        required_permission = runtime.POST_PATH_PERMISSIONS.get(self.path)
        if self.path == "/api/image-provider-test":
            required_permission = "settings"
        if required_permission is not None and not self._require_permission(
            required_permission
        ):
            return
        if (approval_match or cancel_match) and not self._require_permission(
            "chat"
        ):
            return
        if self.path == "/api/login":
            self._handle_login(data)
            return
        if self.path == "/api/setup":
            self._handle_setup(data)
            return
        if self.path == "/api/password":
            self._handle_password(data)
            return
        if self.path == "/api/transcribe":
            self._transcribe_audio(data)
        elif self.path == "/api/plugins":
            self._plugins_action(data)
        elif self.path == "/api/mcp":
            self._mcp_action(data)
        elif self.path == "/api/env":
            self._send_json(200, runtime.save_environment(data))
        elif self.path == "/api/power":
            self._send_json(200, runtime.apply_power_update(data))
        elif self.path == "/api/models":
            self._send_json(200, runtime.apply_model_choice(data))
        elif self.path == "/api/config":
            self._save_config(data)
        elif self.path == "/api/users":
            self._handle_users(data)
        elif self.path == "/api/chat/compact":
            self._compact_chat(data)
        elif self.path == "/api/world":
            self._send_world(data)
        elif self.path == "/api/godseye":
            self._send_godseye(data)
        elif self.path == "/api/hub":
            self._save_hub(data)
        elif self.path == "/api/telegram":
            self._save_telegram(data)
        elif self.path == "/api/bots":
            handle_bots(self, data)
        elif self.path == "/api/bot-pipelines":
            handle_bot_pipelines(self, data)
        elif self.path == "/api/workspace":
            self._send_json(200, nokk_workspace.action(data))
        elif self.path == "/api/chat":
            self._start_chat(data)
        elif self.path == "/api/workflows":
            self._save_workflow(data)
        elif self.path == "/api/extract":
            self._extract_document(data)
        elif self.path == "/api/reminders":
            self._save_reminder(data)
        elif self.path == "/api/planner":
            self._save_planner(data)
        elif self.path == "/api/workflows/run":
            workflow_id = data.get("id")
            if not isinstance(workflow_id, str):
                raise ValueError("Identificativo procedura non valido.")
            self._send_json(200, runtime.start_workflow_run(
                workflow_id, data.get("values")
            ))
        elif self.path == "/api/planner/import":
            self._send_json(200, runtime.import_calendar_events(data))
        elif self.path == "/api/push/subscribe":
            self._send_json(200, runtime.register_push_subscription(data))
        elif self.path == "/api/push/unsubscribe":
            self._send_json(200, runtime.unregister_push_subscription(data))
        elif self.path == "/api/google-calendar":
            self._save_google_calendar(data)
        elif self.path == "/api/api-keys":
            self._save_api_keys(data)
        elif self.path == "/api/machine":
            try:
                self._send_json(200, runtime.control_machine(data))
            except ValueError as error:
                self._send_json(400, {"error": str(error)})
        elif self.path == "/api/provider-test":
            provider = data.get("provider")
            model = data.get("model") or ""
            base_url = data.get("base_url") or ""
            if not isinstance(provider, str) or provider not in runtime.PROVIDERS:
                raise ValueError("Scegli un provider da verificare.")
            if not isinstance(model, str) or len(model) > 120:
                raise ValueError("Modello non valido.")
            if not isinstance(base_url, str):
                raise ValueError("Indirizzo API non valido.")
            self._send_json(200, runtime.probe_provider(provider, model.strip(), base_url))
        elif self.path == "/api/image-provider-test":
            self._send_json(200, test_image_provider(
                data, runtime.config, runtime.config_lock
            ))
        elif self.path == "/api/maintenance":
            self._maintenance(data)
        elif cancel_match:
            self._cancel_job(cancel_match.group(1))
        else:
            self._approve_action(approval_match.group(1), data)
    except ValueError as error:
        self._send_json(400, {"error": str(error)})
    except RuntimeError as error:
        self._send_json(502, {"error": str(error)})
    except Exception as error:  # noqa: BLE001 - the browser expects JSON
        self.log_error("Errore imprevisto su %s: %r", self.path, error)
        self._send_json(500, {"error": "Errore interno del server. Riprova."})
