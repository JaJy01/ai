"""Dispatch delle richieste GET dell'interfaccia web.

Le funzioni di dominio restano raggiungibili tramite il runtime passato dal
chiamante, così i test possono continuare a sostituirle su ``app``.
"""

import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit

import bot_pipelines
import cicada_service
import nokk_workspace
import personal_data
from bot_routes import bots_payload
from web_static import serve_static


def dispatch_get(self, runtime):
    if self.path.split("?", 1)[0] == "/api/health":
        self._send_json(200, {"ok": True, "service": "NOKK", "host": runtime.HOST})
        return
    if self.path.split("?", 1)[0] == "/api/session":
        self._handle_session()
        return
    if self.path.split("?", 1)[0] == "/api/power":
        self._send_json(200, runtime.power.status())
        return
    if self.path.split("?", 1)[0] == "/api/models":
        self._send_json(200, runtime.model_catalog_payload())
        return
    if not self._enforce_path_permission(
        runtime.GET_PATH_PERMISSIONS, self.path.split("?", 1)[0]
    ):
        return
    if self.path.split("?", 1)[0] == "/api/users":
        self._handle_users()
        return
    if self.path.startswith(runtime.API_PREFIX):
        self._handle_api_get()
        return
    if self.path.split("?", 1)[0] == "/api/search":
        self._send_search_results()
        return
    if self.path.split("?", 1)[0] == "/api/ollama-models":
        base_url = (parse_qs(urlsplit(self.path).query).get("base_url") or [""])[0]
        try:
            models = runtime.list_ollama_models(base_url)
        except ValueError as error:
            self._send_json(400, {"error": str(error)})
            return
        self._send_json(200, {"models": models})
        return
    if self.path.split("?", 1)[0] == "/api/plugins":
        self._plugins_store()
        return
    if self.path.split("?", 1)[0] == "/api/plugin-commands":
        self._plugin_commands()
        return
    if self.path.split("?", 1)[0] == "/api/mcp":
        self._mcp_store()
        return
    if self.path.split("?", 1)[0] == "/api/doctor":
        self._send_json(200, runtime.build_doctor_report())
        return
    if self.path == "/api/api-keys":
        with runtime.api_lock:
            snapshot = runtime._public_api_keys(runtime.api_config)
        self._send_json(200, snapshot)
        return
    if self.path == "/api/telegram":
        with runtime.telegram_lock:
            status = {
                "configured": bool(runtime.telegram_config["token"]),
                "bot_username": runtime.telegram_config["bot_username"],
                "authorized_chats": len(runtime.telegram_config["authorized_chats"]),
                "reminder_enabled": runtime.telegram_config.get(
                    "reminder_enabled", True
                ),
                "reminder_time": runtime.telegram_config.get(
                    "reminder_time", runtime.TELEGRAM_REMINDER_DEFAULT_TIME
                ),
            }
        self._send_json(200, status)
        return
    if self.path == "/api/env":
        self._send_json(200, runtime.public_environment())
        return
    if self.path == "/api/bots":
        self._send_json(200, bots_payload())
        return
    if self.path == "/api/bot-pipelines":
        self._send_json(200, bot_pipelines.payload())
        return
    if self.path == "/api/workspace":
        self._send_json(200, nokk_workspace.payload())
        return
    if self.path.split("?", 1)[0] == "/api/cicada/playlists":
        effective = self._effective_config()
        base_url = effective.get("cicada_url", "")
        token = effective.get("cicada_token", "")
        if not base_url or not token:
            self._send_json(400, {
                "error": "Cicada non è collegato: salva indirizzo e token."
            })
            return
        try:
            items = cicada_service.list_playlists(base_url, token)
        except ValueError as error:
            self._send_json(400, {"error": str(error)})
            return
        self._send_json(200, {"playlists": items})
        return
    if self.path == "/api/config":
        effective = self._effective_config()
        with runtime.config_lock:
            public_config = {
                "provider": runtime.config["provider"],
                "model": runtime.config["model"],
                "models": runtime.config["models"],
                "base_url": runtime.config["base_url"],
                "configured": bool(runtime.config["api_key"]),
                "configured_providers": runtime.configured_providers(runtime.config),
                "search_configured": runtime.search_configured(),
                "search_providers": runtime.search_providers(),
                "google_calendar_configured": bool(
                    (
                        runtime.google_calendar_config["client_id"]
                        or runtime.GOOGLE_CLIENT_ID
                    )
                    and (
                        runtime.google_calendar_config["client_secret"]
                        or runtime.GOOGLE_CLIENT_SECRET
                    )
                ),
                "google_calendar_connected": bool(
                    runtime.google_calendar_config["refresh_token"]
                ),
                "terminal_enabled": runtime.config["terminal_enabled"],
                "approval_mode": runtime.config["approval_mode"],
                "approval_timeout_seconds": runtime.config.get(
                    "approval_timeout_seconds", 600
                ),
                "workspace": runtime.config["workspace"],
                "system_prompt": runtime.config["system_prompt"],
                "wake_phrase": runtime.config["wake_phrase"],
                "transcribe_model": runtime.config["transcribe_model"],
                "wake_window_seconds": runtime.config["wake_window_seconds"],
                "tts_auto_play": runtime.config["tts_auto_play"],
                "notifications_enabled": runtime.config["notifications_enabled"],
                "weather_enabled": runtime.config["weather_enabled"],
                "weather_city": runtime.config["weather_city"],
                "alerts_enabled": runtime.config["alerts_enabled"],
                "alerts_disk_percent": runtime.config["alerts_disk_percent"],
                "alerts_memory_percent": runtime.config["alerts_memory_percent"],
                "auto_compact": runtime.config["auto_compact"],
                "auto_compact_threshold": runtime.config["auto_compact_threshold"],
                "briefing_enabled": runtime.config.get("briefing_enabled", False),
                "briefing_time": runtime.config.get(
                    "briefing_time", runtime.BRIEFING_DEFAULT_TIME
                ),
                "home_assistant_url": runtime.config.get(
                    "home_assistant_url", ""
                ),
                "home_assistant_configured": bool(
                    runtime.config.get("home_assistant_url")
                    and runtime.config.get("home_assistant_token")
                ),
                "cicada_url": effective.get("cicada_url", ""),
                "cicada_playlists": list(
                    effective.get("cicada_playlists") or []
                ),
                "cicada_playlist_modes": dict(
                    effective.get("cicada_playlist_modes") or {}
                ),
                "cicada_aliases": dict(effective.get("cicada_aliases") or {}),
                "cicada_configured": bool(
                    effective.get("cicada_url")
                    and effective.get("cicada_token")
                ),
                "image_base_url": runtime.config.get("image_base_url", ""),
                "image_model": runtime.config.get("image_model", ""),
                "image_configured": bool(runtime.config.get("image_model")),
                "workflows": list(runtime.workflows),
                "suggested_model": runtime.hardware.suggested_model(),
                "model_tip": runtime.MODEL_TIP,
                "first_start": not runtime.CONFIG_FILE.exists(),
            }
        public_config.update(
            {
                key: effective[key]
                for key in personal_data.PERSONAL_FIELDS
                if key in effective and key not in ("api_key", "cicada_token")
            }
        )
        public_config["workspace"] = effective["workspace"]
        public_config["configured"] = bool(effective.get("api_key"))
        public_config["configured_providers"] = runtime.configured_providers(effective)
        self._send_json(200, public_config)
        return
    if self.path.split("?", 1)[0] == "/api/camera":
        values = {
            key: item[0]
            for key, item in parse_qs(urlsplit(self.path).query).items()
        }
        address = values.get("url", "")
        try:
            if values.get("stream") == "1":
                runtime.camera_stream(self, address)
                return
            record = runtime.camera_probe(address)
            if record is None:
                self._send_json(502, {
                    "error": "Questa telecamera non manda una foto adesso.",
                })
                return
            if values.get("probe") == "1":
                size = runtime._camera_size(record["body"]) or (0, 0)
                self._send_json(200, {
                    "changed": bool(record["changed"]),
                    "live": runtime.camera_is_live_stream(address),
                    "width": int(size[0]),
                    "height": int(size[1]),
                    "at": int(record["at"]),
                })
                return
        except ValueError as error:
            self._send_json(400, {"error": str(error)})
            return
        runtime.camera_send_image(self, record["body"], record["kind"], record["changed"])
        return
    if self.path.split("?", 1)[0] == "/api/point":
        values = {
            key: item[0]
            for key, item in parse_qs(urlsplit(self.path).query).items()
        }
        try:
            place = runtime.globe_point(
                runtime._globe_point_coordinate(values.get("lat"), 90),
                runtime._globe_point_coordinate(values.get("lon"), 180),
            )
        except ValueError as error:
            self._send_json(400, {"error": str(error)})
            return
        self._send_json(200, place)
        return
    if self.path.split("?", 1)[0] == "/api/globe":
        values = {
            key: item[0]
            for key, item in parse_qs(urlsplit(self.path).query).items()
        }
        try:
            result = runtime.globe_data(values)
        except ValueError as error:
            self._send_json(400, {"error": str(error)})
            return
        except (
            URLError, HTTPError, OSError, TimeoutError,
            json.JSONDecodeError, RuntimeError,
        ):
            self._send_json(503, {"error": "La fonte non risponde, riprova."})
            return
        self._send_json(200, result)
        return
    if self.path == "/api/hub":
        with runtime.hub_lock:
            public_hub = dict(runtime.hub_settings)
        self._send_json(200, public_hub)
        return
    if self.path == "/api/workflows":
        with runtime.config_lock:
            public_workflows = [item.copy() for item in runtime.workflows]
        self._send_json(200, {"workflows": public_workflows})
        return
    if self.path == "/api/planner":
        with runtime.config_lock:
            public_planner = {
                kind: [item.copy() for item in runtime.planner[kind]]
                for kind in ("events", "tasks")
            }
        self._send_json(200, public_planner)
        return
    if self.path == "/api/google-calendar":
        self._send_json(
            200, runtime.google_calendar_status(self._google_redirect_uri())
        )
        return
    if self.path == "/api/google-calendar/start":
        try:
            destination = runtime.google_oauth_start(self._google_redirect_uri())
        except (ValueError, RuntimeError) as error:
            self._send_json(400, {"error": str(error)})
            return
        self._redirect(destination)
        return
    callback = urlsplit(self.path)
    if callback.path == "/oauth/google/callback":
        params = parse_qs(callback.query)
        code = (params.get("code") or [""])[0]
        state = (params.get("state") or [""])[0]
        denied = (params.get("error") or [""])[0]
        if denied:
            self._redirect("/?google_calendar=denied")
            return
        try:
            runtime.google_oauth_complete(
                code, state, self._google_redirect_uri()
            )
        except (ValueError, RuntimeError, OSError) as problem:
            self.log_error(
                "Collegamento Google Calendar non riuscito: %s", problem
            )
            self._redirect("/?google_calendar=error")
            return
        self._redirect("/?google_calendar=connected")
        return
    if self.path == "/api/system":
        self._send_json(200, runtime.machine_status())
        return
    if self.path == "/api/weather":
        self._send_weather()
        return
    if self.path == "/api/godseye":
        self._send_json(200, runtime.godseye_status(self.headers.get("Host")))
        return
    if self.path == "/api/export":
        body = json.dumps(runtime.export_snapshot(), ensure_ascii=False, indent=2)
        self._send_download(
            body.encode("utf-8"), "application/json; charset=utf-8",
            "nokk-backup.json",
        )
        return
    if self.path == "/api/calendar.ics":
        self._send_download(
            runtime.build_calendar_ics().encode("utf-8"),
            "text/calendar; charset=utf-8",
            "nokk-calendario.ics",
        )
        return
    export_match = re.fullmatch(r"/api/exports/([a-f0-9]{32})", self.path)
    if export_match:
        artifact = runtime.read_export(export_match.group(1))
        if (
            artifact is None
            or (artifact.get("user") or "") != personal_data.current_user()
        ):
            self._send_json(404, {"error": "File non disponibile o scaduto."})
            return
        content_type = artifact["mime_type"]
        if content_type.startswith("text/"):
            content_type = f"{content_type}; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(artifact["content"])))
        self.send_header(
            "Content-Disposition",
            f'attachment; filename="{artifact["filename"]}"',
        )
        self.send_header("Cache-Control", "private, no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(artifact["content"])
        return
    if self.path.split("?", 1)[0] == "/api/jobs":
        self._send_json(200, {"jobs": runtime.list_chat_jobs()})
        return
    job_match = re.fullmatch(r"/api/jobs/([a-f0-9]{32})", self.path)
    if job_match:
        with runtime.chat_jobs_lock:
            runtime._prune_chat_jobs_locked()
            job = runtime.chat_jobs.get(job_match.group(1))
            if (
                job is None
                or (job.get("user") or "") != personal_data.current_user()
            ):
                self._send_json(404, {"error": "Attività non trovata o scaduta."})
                return
            public_job = {
                key: job[key]
                for key in (
                    "status", "action", "reply", "partial_reply",
                    "tool_events", "error", "details", "hint", "artifacts",
                    "view", "chat_id", "decided_by",
                )
                if key in job
            }
        self._send_json(200, public_job)
        return
    serve_static(
        self,
        [runtime.gods_eye_frame_origin()],
        runtime.gods_eye_browser_url(self.headers.get("Host")),
    )
