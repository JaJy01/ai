"""Push FCM per l'approvazione dei comandi dal telefono."""

import io
import json
import os
import tempfile
import threading
import time
import unittest
import uuid
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import urlopen

import app
import fcm_push
import request_state


TOKEN = "d" * 152
OTHER_TOKEN = "e" * 152
EMPTY_PUSH_STATE = {"version": 1, "vapid": {}, "subscriptions": [], "sent": {}}
ACCOUNT = {
    "client_email": "nokk@progetto.iam.gserviceaccount.com",
    "project_id": "progetto",
    "private_key": "-----BEGIN PRIVATE KEY-----\nchiave\n-----END PRIVATE KEY-----\n",
}


class FakeResponse:
    def __init__(self, body=b"{}"):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return self.body


class FakeOpener:
    """Registra le richieste e risponde come Firebase."""

    def __init__(self, statuses=None):
        self.requests = []
        self.statuses = list(statuses or [])

    def __call__(self, request, timeout=None):
        self.requests.append(request)
        if request.full_url == fcm_push.TOKEN_URL:
            return FakeResponse(json.dumps({
                "access_token": "oauth-token", "expires_in": 3600,
            }).encode("utf-8"))
        status = self.statuses.pop(0) if self.statuses else 200
        if status != 200:
            raise HTTPError(
                request.full_url, status, "errore", {}, io.BytesIO(b"{}")
            )
        return FakeResponse(b"{}")


class StorageTestCase(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.old_config_file = app.CONFIG_FILE
        self.old_push_file = app.PUSH_FILE
        app.CONFIG_FILE = Path(self.directory.name) / "config.json"
        app.PUSH_FILE = app.CONFIG_FILE.with_name("push.json")
        self.addCleanup(setattr, app, "CONFIG_FILE", self.old_config_file)
        self.addCleanup(setattr, app, "PUSH_FILE", self.old_push_file)
        with app.push_lock:
            app.push.clear()
            app.push.update(EMPTY_PUSH_STATE)
        self.token = request_state.bind("anna")
        self.addCleanup(request_state.unbind, self.token)

    def push_file(self, user="anna"):
        if not user:
            return app.CONFIG_FILE.with_name("push.json")
        return app.CONFIG_FILE.parent / "users" / user / "push.json"


class DeviceRegistryTests(StorageTestCase):
    def test_register_keeps_the_token_in_the_user_push_file(self):
        result = fcm_push.register_device({"token": TOKEN, "platform": "android"})
        self.assertEqual(result, {"ok": True, "devices": 1})
        saved = json.loads(self.push_file().read_text(encoding="utf-8"))
        self.assertEqual(saved["fcm_devices"][0]["token"], TOKEN)

    def test_the_same_token_is_not_stored_twice(self):
        fcm_push.register_device({"token": TOKEN})
        fcm_push.register_device({"token": TOKEN, "platform": "ios"})
        devices = fcm_push.list_devices()
        self.assertEqual(len(devices), 1)
        self.assertEqual(devices[0]["platform"], "ios")

    def test_another_user_does_not_see_the_device(self):
        fcm_push.register_device({"token": TOKEN})
        token = request_state.bind("bruno")
        try:
            self.assertEqual(fcm_push.list_devices(), [])
        finally:
            request_state.unbind(token)

    def test_remove_device_by_token(self):
        fcm_push.register_device({"token": TOKEN})
        result = fcm_push.remove_device({"token": OTHER_TOKEN})
        self.assertEqual(result["devices"], 1)
        result = fcm_push.remove_device({"token": TOKEN})
        self.assertEqual(result["devices"], 0)
        self.assertEqual(fcm_push.list_devices(), [])

    def test_invalid_token_is_refused(self):
        with self.assertRaises(ValueError):
            fcm_push.register_device({"token": "corto"})
        with self.assertRaises(ValueError):
            fcm_push.register_device({})

    def test_a_web_push_save_keeps_the_fcm_devices(self):
        fcm_push.register_device({"token": TOKEN})
        app._save_push_state({
            "version": 1, "vapid": {}, "subscriptions": [], "sent": {},
        })
        saved = json.loads(self.push_file().read_text(encoding="utf-8"))
        self.assertEqual(saved["fcm_devices"][0]["token"], TOKEN)


class ApprovalPayloadTests(unittest.TestCase):
    def test_source_defaults_to_unknown(self):
        self.assertEqual(fcm_push.approval_source(None), "unknown")
        self.assertEqual(fcm_push.approval_source(""), "unknown")
        self.assertEqual(fcm_push.approval_source(" Phone "), "phone")
        self.assertEqual(fcm_push.approval_source("web"), "web")
        self.assertEqual(fcm_push.approval_source("cli"), "cli")

    def test_invalid_source_is_refused(self):
        with self.assertRaises(ValueError):
            fcm_push.approval_source("telegram")
        with self.assertRaises(ValueError):
            fcm_push.approval_source(3)

    def test_timeout_is_read_from_config_with_safe_limits(self):
        self.assertEqual(fcm_push.approval_timeout({}), 600)
        self.assertEqual(
            fcm_push.approval_timeout({"approval_timeout_seconds": 900}), 900
        )
        self.assertEqual(
            fcm_push.approval_timeout({"approval_timeout_seconds": 10}), 30
        )
        self.assertEqual(
            fcm_push.approval_timeout({"approval_timeout_seconds": 99999}), 3600
        )
        self.assertEqual(
            fcm_push.approval_timeout({"approval_timeout_seconds": "x"}), 600
        )

    def test_chat_id_is_cleaned(self):
        chat_id = "0123456789abcdef0123456789abcdef"
        self.assertEqual(fcm_push.clean_chat_id(chat_id), chat_id)
        self.assertEqual(fcm_push.clean_chat_id("non valido!"), "")
        self.assertEqual(fcm_push.clean_chat_id(None), "")

    def test_payload_has_everything_the_phone_needs(self):
        payload = fcm_push.build_approval_payload(
            "job123",
            {"id": "a" * 32, "command": "rm -rf build", "workspace": "/tmp/x"},
            "chat1",
        )
        self.assertEqual(payload["job_id"], "job123")
        self.assertEqual(payload["chat_id"], "chat1")
        self.assertEqual(payload["command"], "rm -rf build")
        self.assertEqual(payload["workspace"], "/tmp/x")
        self.assertEqual(payload["type"], "approval")
        self.assertTrue(payload["title"])


class FcmSendTests(StorageTestCase):
    def test_send_delivers_the_data_payload(self):
        fcm_push.register_device({"token": TOKEN})
        opener = FakeOpener()
        with (
            patch.object(fcm_push, "service_account", return_value=ACCOUNT),
            patch.object(fcm_push, "access_token", return_value="oauth-token"),
        ):
            delivered = fcm_push.send_approval_push(
                "job123",
                {"command": "ls", "workspace": "/tmp"},
                "chat1",
                opener=opener,
            )
        self.assertEqual(delivered, 1)
        sent = json.loads(opener.requests[0].data.decode("utf-8"))
        message = sent["message"]
        self.assertEqual(message["token"], TOKEN)
        self.assertEqual(message["android"]["priority"], "high")
        self.assertEqual(message["data"]["job_id"], "job123")
        self.assertEqual(message["data"]["chat_id"], "chat1")
        self.assertEqual(message["data"]["command"], "ls")
        self.assertEqual(message["data"]["workspace"], "/tmp")
        self.assertIn("/v1/projects/progetto/messages:send", opener.requests[0].full_url)

    def test_a_dead_token_is_removed_on_404(self):
        fcm_push.register_device({"token": TOKEN})
        opener = FakeOpener(statuses=[404])
        with (
            patch.object(fcm_push, "service_account", return_value=ACCOUNT),
            patch.object(fcm_push, "access_token", return_value="oauth-token"),
        ):
            delivered = fcm_push.send_approval_push(
                "job123", {"command": "ls", "workspace": "/tmp"}, "chat1",
                opener=opener,
            )
        self.assertEqual(delivered, 0)
        self.assertEqual(fcm_push.list_devices(), [])

    def test_a_dead_token_is_removed_on_410(self):
        fcm_push.register_device({"token": TOKEN})
        opener = FakeOpener(statuses=[410])
        with (
            patch.object(fcm_push, "service_account", return_value=ACCOUNT),
            patch.object(fcm_push, "access_token", return_value="oauth-token"),
        ):
            fcm_push.send_approval_push("job123", {}, "", opener=opener)
        self.assertEqual(fcm_push.list_devices(), [])

    def test_a_server_error_keeps_the_token(self):
        fcm_push.register_device({"token": TOKEN})
        opener = FakeOpener(statuses=[500])
        with (
            patch.object(fcm_push, "service_account", return_value=ACCOUNT),
            patch.object(fcm_push, "access_token", return_value="oauth-token"),
        ):
            delivered = fcm_push.send_approval_push("job123", {}, "", opener=opener)
        self.assertEqual(delivered, 0)
        self.assertEqual(len(fcm_push.list_devices()), 1)

    def test_without_service_account_only_a_log_line_is_written(self):
        fcm_push.register_device({"token": TOKEN})
        with (
            patch.dict(os.environ, {"FCM_SERVICE_ACCOUNT_JSON": ""}),
            patch("builtins.print") as printed,
        ):
            delivered = fcm_push.notify_approval("job123", {}, "")
        self.assertEqual(delivered, 0)
        self.assertTrue(any("FCM non configurato" in str(call) for call in printed.call_args_list))

    def test_service_account_comes_from_the_environment(self):
        with patch.dict(os.environ, {
            "FCM_SERVICE_ACCOUNT_JSON": json.dumps(ACCOUNT),
        }):
            self.assertEqual(fcm_push.service_account(), ACCOUNT)

    def test_access_token_signs_a_jwt_assertion(self):
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric import rsa

        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        pem = key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        ).decode("utf-8")
        account = dict(ACCOUNT, private_key=pem)
        fcm_push._token_cache.clear()
        opener = FakeOpener()
        token = fcm_push.access_token(account, opener=opener)
        self.assertEqual(token, "oauth-token")
        body = opener.requests[0].data.decode("utf-8")
        self.assertIn("grant_type=", body)
        self.assertIn("assertion=", body)
        assertion = [
            part.split("=", 1)[1]
            for part in body.split("&") if part.startswith("assertion=")
        ][0]
        from urllib.parse import unquote
        self.assertEqual(unquote(assertion).count("."), 2)
        self.assertEqual(fcm_push.access_token(account, opener=opener), "oauth-token")
        self.assertEqual(len(opener.requests), 1)


class Handler(app.AppHandler):
    pass


fcm_push.install(app, Handler)


class PushApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory()
        base = Path(cls.directory.name)
        app.CONFIG_FILE = base / "config.json"
        app.PUSH_FILE = base / "push.json"
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()
        cls.directory.cleanup()

    def setUp(self):
        with app.chat_jobs_lock:
            app.chat_jobs.clear()
        with app.push_lock:
            app.push.clear()
            app.push.update(EMPTY_PUSH_STATE)

    def request(self, method, path, payload=None):
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        request = app.Request(
            f"{self.base_url}{path}",
            data=data,
            headers={"Content-Type": "application/json"},
            method=method,
        )
        try:
            with urlopen(request) as response:
                return response.status, json.loads(response.read())
        except app.HTTPError as error:
            return error.code, json.loads(error.read())

    def test_register_and_remove_a_device(self):
        status, payload = self.request("POST", "/api/push/devices", {"token": TOKEN})
        self.assertEqual(status, 200, payload)
        self.assertEqual(payload["devices"], 1)
        status, payload = self.request(
            "DELETE", f"/api/push/devices?token={TOKEN}"
        )
        self.assertEqual(status, 200, payload)
        self.assertEqual(payload["devices"], 0)

    def test_invalid_device_is_rejected(self):
        status, payload = self.request("POST", "/api/push/devices", {"token": "x"})
        self.assertEqual(status, 400, payload)


class JobApprovalTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.old_config_file = app.CONFIG_FILE
        app.CONFIG_FILE = Path(self.directory.name) / "config.json"
        self.addCleanup(setattr, app, "CONFIG_FILE", self.old_config_file)
        app._chat_jobs_loaded = False
        with app.chat_jobs_lock:
            app.chat_jobs.clear()
        self.addCleanup(self.clear)

    def clear(self):
        with app.chat_jobs_lock:
            app.chat_jobs.clear()
        app._chat_jobs_loaded = False

    def make_waiting_job(self, chat_id="0123456789abcdef0123456789abcdef"):
        job_id = uuid.uuid4().hex
        with app.chat_jobs_lock:
            app.chat_jobs[job_id] = {
                "status": "awaiting_approval",
                "created_at": time.time(),
                "updated_at": time.time(),
                "tool_events": [],
                "workspace": str(Path.cwd()),
                "approved": None,
                "chat_id": chat_id,
                "action": {
                    "id": "a" * 32, "command": "ls", "workspace": str(Path.cwd()),
                },
                "approval_event": threading.Event(),
            }
        return job_id

    def test_jobs_list_includes_action_and_chat_id(self):
        chat_id = "0123456789abcdef0123456789abcdef"
        job_id = self.make_waiting_job(chat_id)
        listed = {job["id"]: job for job in app.list_chat_jobs(limit=50)}
        self.assertEqual(listed[job_id]["action"]["command"], "ls")
        self.assertEqual(listed[job_id]["chat_id"], chat_id)

    def test_approval_decision_is_saved_and_returned(self):
        job_id = self.make_waiting_job()
        handler = Handler.__new__(Handler)
        handler._current_user = lambda: {}
        sent = {}
        handler._send_json = lambda status, payload: sent.update(
            {"status": status, "payload": payload}
        )
        handler._approve_action(job_id, {
            "action_id": "a" * 32, "approved": True, "source": "phone",
        })
        self.assertEqual(sent["status"], 200)
        with app.chat_jobs_lock:
            self.assertEqual(app.chat_jobs[job_id]["decided_by"], "phone")

    def test_missing_source_is_unknown(self):
        job_id = self.make_waiting_job()
        handler = Handler.__new__(Handler)
        handler._current_user = lambda: {}
        handler._send_json = lambda status, payload: None
        handler._approve_action(job_id, {"action_id": "a" * 32, "approved": False})
        with app.chat_jobs_lock:
            self.assertEqual(app.chat_jobs[job_id]["decided_by"], "unknown")

    def test_invalid_source_is_rejected_and_does_not_approve(self):
        job_id = self.make_waiting_job()
        handler = Handler.__new__(Handler)
        handler._current_user = lambda: {}
        handler._send_json = lambda status, payload: None
        with self.assertRaises(ValueError):
            handler._approve_action(
                job_id, {"action_id": "a" * 32, "approved": True, "source": "fax"},
            )
        with app.chat_jobs_lock:
            self.assertIsNone(app.chat_jobs[job_id]["approved"])

    def test_decision_survives_a_restart(self):
        job_id = uuid.uuid4().hex
        now = time.time()
        with app.chat_jobs_lock:
            app.chat_jobs[job_id] = {
                "status": "complete",
                "created_at": now,
                "started_at": now,
                "finished_at": now,
                "updated_at": now,
                "chat_id": "chat1",
                "decided_by": "cli",
            }
            app._save_chat_jobs_locked()
            app.chat_jobs.clear()
        app._chat_jobs_loaded = False
        with app.chat_jobs_lock:
            app._ensure_chat_jobs_loaded_locked()
            restored = app.chat_jobs[job_id]
        self.assertEqual(restored["chat_id"], "chat1")
        self.assertEqual(restored["decided_by"], "cli")

    def test_wait_for_approval_sends_push_and_uses_the_configured_timeout(self):
        job_id = self.make_waiting_job("chat1")
        waited = []
        sent = []
        with app.config_lock:
            previous = app.config.get("approval_timeout_seconds")
            app.config["approval_timeout_seconds"] = 900
        try:
            with (
                patch.object(
                    fcm_push, "notify_approval",
                    side_effect=lambda *args: sent.append(args) or 1,
                ),
                patch(
                    "threading.Event.wait",
                    side_effect=lambda timeout=None: waited.append(timeout) or False,
                ),
            ):
                result = app._wait_for_approval(job_id, "ls")
        finally:
            with app.config_lock:
                app.config["approval_timeout_seconds"] = previous
        self.assertEqual(waited, [900])
        self.assertEqual(sent[0][0], job_id)
        self.assertEqual(sent[0][1]["command"], "ls")
        self.assertEqual(sent[0][2], "chat1")
        self.assertFalse(result["executed"])


if __name__ == "__main__":
    unittest.main()
