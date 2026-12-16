"""Test delle app locali: installazione, proxy, README e server MCP."""

import http.client
import json
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import app
import local_apps_service
import web_auth


FAKE_MCP_SERVER = r'''
import json
import sys

for line in sys.stdin:
    line = line.strip()
    if not line:
        continue
    message = json.loads(line)
    method = message.get("method")
    request_id = message.get("id")
    if method == "initialize":
        result = {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "fake", "version": "1"},
        }
    elif method == "notifications/initialized":
        continue
    elif method == "tools/list":
        result = {"tools": [{
            "name": "echo",
            "description": "Ripete il testo.",
            "inputSchema": {"type": "object", "properties": {}},
        }]}
    else:
        result = {}
    if request_id is not None:
        print(json.dumps({"jsonrpc": "2.0", "id": request_id, "result": result}))
        sys.stdout.flush()
'''


class FakeUpstreamHandler(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def do_GET(self):
        if self.path == "/go":
            self.send_response(302)
            self.send_header("Location", "/landing")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        body = (
            b"<html><head><title>App di prova</title></head>"
            b"<body>ok upstream</body></html>"
        )
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        data = self.rfile.read(length)
        body = json.dumps({
            "path": self.path,
            "body": data.decode("utf-8", errors="replace"),
        }).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def make_runtime(folder):
    folder = Path(folder)
    saved = {}

    def save_json_file(path, data):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(json.dumps(data), encoding="utf-8")

    def save_config_file(data):
        saved["config"] = data
        save_json_file(folder / "config.json", data)

    runtime = SimpleNamespace(
        APP_DIR=folder,
        CONFIG_FILE=folder / "config.json",
        PORT=0,
        config={
            "public_url": "https://nokk.dpdns.org",
            "mcp_servers": [],
        },
        config_lock=threading.RLock(),
        save_json_file=save_json_file,
        save_config_file=save_config_file,
        default_config=lambda: {"mcp_servers": []},
    )
    return runtime, saved


class LocalAppsConfigTests(unittest.TestCase):
    def test_public_url_has_default_and_validates(self):
        with patch.object(app, "config", app.default_config()):
            saved = app.validate_config("openai", "gpt-4o-mini", "key")
        self.assertEqual(saved["public_url"], local_apps_service.DEFAULT_PUBLIC_URL)
        with patch.object(app, "config", app.default_config()):
            custom = app.validate_config(
                "openai", "gpt-4o-mini", "key",
                public_url="  https://nokk.example.org/  ",
            )
            empty = app.validate_config(
                "openai", "gpt-4o-mini", "key", public_url="",
            )
        self.assertEqual(custom["public_url"], "https://nokk.example.org")
        self.assertEqual(empty["public_url"], "")
        for bad in (
            "ftp://nokk.example.org",
            "https://user:pass@nokk.example.org",
            "https://nokk.example.org/?x=1",
            "non-un-url",
            123,
        ):
            with self.subTest(bad=bad):
                with patch.object(app, "config", app.default_config()):
                    with self.assertRaises(ValueError):
                        app.validate_config(
                            "openai", "gpt-4o-mini", "key", public_url=bad,
                        )

    def test_readme_mcp_discovery(self):
        readme = (
            "# Demo MCP\n\n"
            "Un server di esempio per NOKK.\n\n"
            "```json\n"
            "{\"mcpServers\": {\"demo\": {\"command\": \"npx\", "
            "\"args\": [\"-y\", \"@example/mcp-demo\"]}}}\n"
            "```\n\n"
            "Poi esegui:\n\n"
            "```bash\n"
            "uvx mcp-server-time\n"
            "```\n"
        )
        info = local_apps_service.inspect_readme(readme)
        self.assertEqual(info["title"], "Demo MCP")
        self.assertIn("server di esempio", info["summary"])
        names = {item["name"] for item in info["mcp_candidates"]}
        self.assertIn("demo", names)
        self.assertIn("mcp-server-time", names)


class LocalAppsProxyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.upstream = ThreadingHTTPServer(("127.0.0.1", 0), FakeUpstreamHandler)
        cls.upstream_thread = threading.Thread(
            target=cls.upstream.serve_forever, daemon=True
        )
        cls.upstream_thread.start()
        cls.upstream_port = cls.upstream.server_port
        cls.directory = tempfile.TemporaryDirectory()
        cls.root = Path(cls.directory.name)
        cls.old_config_file = app.CONFIG_FILE
        cls.old_config = dict(app.config)
        cls.old_auth = app.AUTH
        app.CONFIG_FILE = cls.root / "config.json"
        with app.config_lock:
            app.config.clear()
            app.config.update(app.default_config())
            app.config["public_url"] = "https://nokk.dpdns.org"
        app.AUTH = web_auth.AuthGate(state_file=None, username="nokk")
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), app.AppHandler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()
        cls.upstream.shutdown()
        cls.upstream.server_close()
        cls.upstream_thread.join()
        with app.config_lock:
            app.config.clear()
            app.config.update(cls.old_config)
        app.CONFIG_FILE = cls.old_config_file
        app.AUTH = cls.old_auth
        cls.directory.cleanup()

    def setUp(self):
        (self.root / "local_apps.json").unlink(missing_ok=True)

    def request(self, method, path, headers=None, body=None):
        connection = http.client.HTTPConnection(
            "127.0.0.1", self.server.server_port, timeout=15
        )
        connection.request(method, path, body=body, headers=headers or {})
        response = connection.getresponse()
        raw = response.read()
        result = response.status, raw, response.headers
        connection.close()
        return result

    def test_path_proxy_forwards_get_post_and_redirects(self):
        status, raw, headers = self.request(
            "GET", f"/proxy/{self.upstream_port}/"
        )
        self.assertEqual(status, 200, raw)
        self.assertIn(b"App di prova", raw)
        self.assertIn("text/html", headers.get("Content-Type", ""))

        status, _raw, headers = self.request(
            "GET", f"/proxy/{self.upstream_port}"
        )
        self.assertEqual(status, 302)
        self.assertEqual(
            headers.get("Location"), f"/proxy/{self.upstream_port}/"
        )

        status, _raw, headers = self.request(
            "GET", f"/proxy/{self.upstream_port}/go"
        )
        self.assertEqual(status, 302)
        self.assertEqual(
            headers.get("Location"), f"/proxy/{self.upstream_port}/landing"
        )

        payload = json.dumps({"ciao": "mondo"}).encode("utf-8")
        status, raw, _headers = self.request(
            "POST", f"/proxy/{self.upstream_port}/echo",
            headers={"Content-Type": "application/json"},
            body=payload,
        )
        self.assertEqual(status, 200, raw)
        echoed = json.loads(raw)
        self.assertEqual(echoed["path"], "/echo")
        self.assertIn("mondo", echoed["body"])

    def test_proxy_rejects_invalid_ports_and_lists_apps(self):
        status, raw, _headers = self.request("GET", "/proxy/80/")
        self.assertEqual(status, 400, raw)
        status, raw, _headers = self.request("GET", "/proxy/")
        self.assertEqual(status, 200, raw)
        self.assertIn(b"App locali", raw)
        self.assertIn(b"127.0.0.1", raw)

    def test_host_proxy_uses_token_cookie(self):
        result = local_apps_service.register_existing(app, {
            "name": "demo", "port": self.upstream_port,
        })
        self.assertEqual(result["host_base_url"], "https://demo.nokk.dpdns.org/")
        token = result["host_url"].split("nokk_token=", 1)[1]
        base_headers = {"Host": "demo.nokk.dpdns.org"}

        status, _raw, _headers = self.request(
            "GET", "/", headers=base_headers
        )
        self.assertEqual(status, 401)

        status, _raw, headers = self.request(
            "GET", f"/?nokk_token={token}", headers=base_headers
        )
        self.assertEqual(status, 302)
        self.assertTrue(headers.get("Set-Cookie", "").startswith("nokk_proxy="))
        self.assertEqual(headers.get("Location"), "/")

        status, raw, _headers = self.request(
            "GET", "/", headers={
                "Host": "demo.nokk.dpdns.org",
                "Cookie": f"nokk_proxy={token}",
            },
        )
        self.assertEqual(status, 200, raw)
        self.assertIn(b"App di prova", raw)

        status, raw, _headers = self.request(
            "GET", "/", headers={"Host": "sconosciuta.nokk.dpdns.org"}
        )
        self.assertEqual(status, 404, raw)


class LocalAppsInstallTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name)
        self.runtime, self.saved = make_runtime(self.root / "nokk")
        self.source = self.root / "demo-app"
        self.source.mkdir()
        self.fake_mcp = self.root / "fake_mcp.py"
        self.fake_mcp.write_text(FAKE_MCP_SERVER, encoding="utf-8")
        readme = (
            "# Demo App\n\n"
            "Piccola app di prova per le app locali di NOKK.\n\n"
            "```json\n"
            + json.dumps({
                "mcpServers": {
                    "demo-mcp": {
                        "command": sys.executable,
                        "args": [str(self.fake_mcp)],
                    },
                },
            })
            + "\n```\n"
        )
        (self.source / "README.md").write_text(readme, encoding="utf-8")
        (self.source / "index.html").write_text(
            "<!doctype html><title>Demo App</title><p>ciao</p>",
            encoding="utf-8",
        )
        self.started = []

    def tearDown(self):
        for name in list(local_apps_service.load_state(self.runtime)["apps"]):
            try:
                local_apps_service.remove_app(self.runtime, {"name": name})
            except Exception:
                pass
        self.directory.cleanup()

    def test_install_readme_mcp_start_stop_remove(self):
        result = local_apps_service.install_app(self.runtime, {
            "source": str(self.source), "name": "demo", "wait": 15,
        })
        self.assertTrue(result["installed"])
        self.assertEqual(result["status"], "running")
        self.assertTrue(result["test"]["ok"], result["test"])
        self.assertEqual(result["test"]["title"], "Demo App")
        port = result["port"]
        self.assertGreaterEqual(port, 1024)
        self.assertEqual(
            result["path_url"], f"https://nokk.dpdns.org/proxy/{port}/"
        )
        self.assertTrue(result["host_url"].startswith(
            "https://demo.nokk.dpdns.org/?nokk_token="
        ))
        self.assertEqual(result["readme_title"], "Demo App")
        self.assertEqual(
            [item["name"] for item in result["mcp_candidates"]], ["demo-mcp"]
        )

        listed = local_apps_service.run_action(self.runtime, {"action": "list"})
        self.assertEqual([item["name"] for item in listed["apps"]], ["demo"])
        tested = local_apps_service.run_action(
            self.runtime, {"action": "test", "name": "demo"}
        )
        self.assertTrue(tested["ok"])

        added = local_apps_service.run_action(
            self.runtime, {"action": "mcp_add", "name": "demo"}
        )
        self.assertTrue(added["ok"], added)
        self.assertEqual(added["server"]["name"], "demo-mcp")
        self.assertEqual(added["test"]["tools"], ["echo"])
        self.assertEqual(
            self.saved["config"]["mcp_servers"][0]["name"], "demo-mcp"
        )
        self.assertEqual(
            self.runtime.config["mcp_servers"][0]["command"], sys.executable
        )
        with self.assertRaises(ValueError):
            local_apps_service.run_action(
                self.runtime, {"action": "mcp_add", "name": "demo"}
            )

        stopped = local_apps_service.run_action(
            self.runtime, {"action": "stop", "name": "demo"}
        )
        self.assertTrue(stopped["ok"])
        deadline = time.time() + 5
        while time.time() < deadline and local_apps_service._port_open(port):
            time.sleep(0.2)
        self.assertFalse(local_apps_service._port_open(port))

        restarted = local_apps_service.run_action(
            self.runtime, {"action": "start", "name": "demo", "wait": 15}
        )
        self.assertTrue(restarted["test"]["ok"], restarted["test"])

        removed = local_apps_service.run_action(
            self.runtime, {"action": "remove", "name": "demo"}
        )
        self.assertTrue(removed["removed_folder"])
        self.assertFalse(
            (Path(self.runtime.APP_DIR) / "local_apps" / "demo").exists()
        )
        self.assertEqual(
            local_apps_service.load_state(self.runtime)["apps"], {}
        )

    def test_register_existing_and_unknown_actions(self):
        result = local_apps_service.register_existing(self.runtime, {"port": 8765})
        self.assertEqual(result["name"], "porta-8765")
        self.assertFalse(result["test"]["ok"])
        with self.assertRaises(ValueError):
            local_apps_service.run_action(self.runtime, {"action": "boh"})
        with self.assertRaises(ValueError):
            local_apps_service.run_action(
                self.runtime, {"action": "stop", "name": "manca"}
            )


if __name__ == "__main__":
    unittest.main()
