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

        porta_headers = {
            "Host": f"porta-{self.upstream_port}.nokk.dpdns.org",
        }
        status, _raw, headers = self.request(
            "GET", f"/?nokk_token={token}", headers=porta_headers
        )
        self.assertEqual(status, 302)
        status, raw, _headers = self.request(
            "GET", "/", headers={
                "Host": f"porta-{self.upstream_port}.nokk.dpdns.org.",
                "Cookie": f"nokk_proxy={token}",
            },
        )
        self.assertEqual(status, 200, raw)
        self.assertIn(b"App di prova", raw)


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


class LocalAppsDetectionTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name)

    def tearDown(self):
        self.directory.cleanup()

    def write(self, relative, content):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def test_referer_from_proxied_page_points_to_app_port(self):
        with tempfile.TemporaryDirectory() as directory:
            runtime, _saved = make_runtime(Path(directory) / "nokk")
            self.assertEqual(
                local_apps_service._referer_proxy_target(
                    runtime,
                    "https://nokk.dpdns.org/proxy/8123/projects/2",
                ),
                ("8123", 8123),
            )
            self.assertEqual(
                local_apps_service._referer_proxy_target(
                    runtime, "https://nokk.dpdns.org/proxy/80/"
                ),
                None,
            )
            self.assertIsNone(
                local_apps_service._referer_proxy_target(
                    runtime, "https://nokk.dpdns.org/chat"
                )
            )

    def test_proxy_rewrites_root_assets_under_prefix(self):
        data = (
            b"<html><head><title>App</title>"
            b'<script src="/assets/app.js"></script>'
            b'<link href="/assets/app.css"></head>'
            b'<body><a href="/login">x</a></body></html>'
        )
        out = local_apps_service._rewrite_html(
            data, "/proxy/8123", port=8123
        ).decode()
        self.assertIn('<base href="/proxy/8123/">', out)
        self.assertIn(
            '<script src="/proxy/8123/__nokk_proxy.js"></script>', out
        )
        script = local_apps_service._proxy_script("/proxy/8123", 8123)
        self.assertIn('"/proxy/8123"', script)
        self.assertIn('"localhost:" + PORT', script)
        self.assertIn('"8123"', script)
        self.assertIn('src="/proxy/8123/assets/app.js"', out)
        self.assertIn('href="/proxy/8123/assets/app.css"', out)
        self.assertIn('href="/proxy/8123/login"', out)
        again = local_apps_service._rewrite_html(
            out.encode(), "/proxy/8123"
        ).decode()
        self.assertEqual(again.count("<base "), 1)
        self.assertNotIn("/proxy/8123//proxy/8123", again)

    def test_vite_dev_and_start_scripts_get_host_and_port(self):
        self.write("package.json", json.dumps({
            "scripts": {"dev": "vite"},
            "devDependencies": {"vite": "^5.0.0"},
        }))
        _setup, command, hint = local_apps_service._detect_run(self.root, 8123)
        self.assertEqual(
            command, "npm run dev -- --host 127.0.0.1 --port 8123"
        )
        self.assertEqual(hint, "package.json: dev")
        self.write("pnpm-lock.yaml", "lockfileVersion: '9'\n")
        _setup, command, _hint = local_apps_service._detect_run(self.root, 8124)
        self.assertEqual(command, "pnpm run dev --host 127.0.0.1 --port 8124")

        self.write("package.json", json.dumps({
            "scripts": {"start": "vite --host 0.0.0.0"},
        }))
        (self.root / "pnpm-lock.yaml").unlink()
        _setup, command, _hint = local_apps_service._detect_run(self.root, 8125)
        self.assertEqual(
            command, "npm run start -- --host 127.0.0.1 --port 8125"
        )

    def test_vite_config_alone_is_enough_but_plain_node_is_not_touched(self):
        self.write("vite.config.ts", "export default {}\n")
        self.write("package.json", json.dumps({
            "scripts": {"dev": "vite"},
            "devDependencies": {"vite": "^5.0.0"},
        }))
        _setup, command, _hint = local_apps_service._detect_run(self.root, 8126)
        self.assertIn("--host 127.0.0.1 --port 8126", command)

        self.write("package.json", json.dumps({
            "scripts": {"start": "node server.js"},
            "devDependencies": {"vite": "^5.0.0"},
        }))
        _setup, command, hint = local_apps_service._detect_run(self.root, 8127)
        self.assertEqual(command, "npm run start")
        self.assertEqual(hint, "package.json: start")

    def test_fastapi_app_runs_with_uvicorn_and_installs_dependencies(self):
        self.write(
            "main.py",
            "from fastapi import FastAPI\n\napi = FastAPI(title='Demo')\n\n"
            "@api.get('/')\ndef home():\n    return {'ok': True}\n",
        )
        setup, command, hint = local_apps_service._detect_run(self.root, 8128)
        self.assertEqual(hint, "FastAPI/uvicorn: main.py")
        self.assertEqual(
            command,
            ".venv/bin/python -m uvicorn main:api --host 127.0.0.1 --port 8128",
        )
        self.assertTrue(
            any("-m pip install fastapi uvicorn" in item for item in setup), setup
        )

    def test_docker_compose_is_detected_and_uses_published_port(self):
        self.write(
            "docker-compose.yml",
            "services:\n"
            "  web:\n"
            "    image: vikunja/vikunja\n"
            "    ports:\n"
            "      - \"3456:3456\"\n",
        )
        setup, command, hint = local_apps_service._detect_run(self.root, 8100)
        self.assertEqual(setup, [])
        self.assertEqual(command, "docker compose up")
        self.assertEqual(hint, "Docker Compose: docker-compose.yml")
        self.assertEqual(local_apps_service._compose_port(self.root), 3456)

    def test_compose_yaml_and_long_syntax_ports(self):
        self.write(
            "compose.yaml",
            "services:\n"
            "  web:\n"
            "    image: demo\n"
            "    ports:\n"
            "      - target: 80\n"
            "        published: 8088\n",
        )
        setup, command, hint = local_apps_service._detect_run(self.root, 8100)
        self.assertEqual(command, "docker compose up")
        self.assertEqual(hint, "Docker Compose: compose.yaml")
        self.assertEqual(local_apps_service._compose_port(self.root), 8088)

    def test_compose_default_port_in_variable_and_port_variable(self):
        self.write(
            "compose.yml",
            "services:\n"
            "  web:\n"
            "    image: demo\n"
            "    ports:\n"
            "      - \"${APP_PORT:-9000}:80\"\n",
        )
        self.assertEqual(local_apps_service._compose_port(self.root), 9000)
        self.write(
            "compose.yml",
            "services:\n"
            "  web:\n"
            "    image: demo\n"
            "    ports:\n"
            "      - \"${PORT}:80\"\n",
        )
        self.assertIsNone(local_apps_service._compose_port(self.root))

    def test_compose_wins_over_package_json_and_can_install(self):
        self.write(
            "docker-compose.yml",
            "services:\n"
            "  web:\n"
            "    image: demo\n"
            "    ports:\n"
            "      - \"8126:80\"\n",
        )
        self.write("package.json", "{\"scripts\": {\"dev\": \"vite\"}}")
        setup, command, hint = local_apps_service._detect_run(self.root, 8126)
        self.assertEqual(command, "docker compose up")
        self.assertEqual(hint, "Docker Compose: docker-compose.yml")

    def test_fastapi_adds_only_missing_packages_from_requirements(self):
        self.write(
            "app.py",
            "import fastapi\n\napp = fastapi.FastAPI()\n",
        )
        self.write("requirements.txt", "fastapi==0.115.0\n")
        setup, command, _hint = local_apps_service._detect_run(self.root, 8129)
        self.assertEqual(
            command,
            ".venv/bin/python -m uvicorn app:app --host 127.0.0.1 --port 8129",
        )
        installs = [item for item in setup if "pip install" in item]
        self.assertEqual(installs, [
            ".venv/bin/python -m pip install -r requirements.txt",
            ".venv/bin/python -m pip install uvicorn",
        ])

        self.write(
            "requirements.txt", "fastapi==0.115.0\nuvicorn[standard]==0.30.0\n"
        )
        setup, _command, _hint = local_apps_service._detect_run(self.root, 8130)
        self.assertEqual(
            [item for item in setup if "pip install" in item],
            [".venv/bin/python -m pip install -r requirements.txt"],
        )


class LocalAppsPermissionTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name)
        self.runtime, _saved = make_runtime(self.root / "nokk")
        self.gate = web_auth.AuthGate(
            state_file=lambda: self.root / "nokk-auth.json", username="nokk",
        )
        self.gate.set_password("password-lunga")
        self.gate.create_user("marta", "password-lunga", "user")
        self.gate.create_user(
            "luca", "password-lunga", "user", ["chat", "tools"],
        )
        self.runtime.AUTH = self.gate

    def tearDown(self):
        self.directory.cleanup()

    def test_restricted_actions_require_tools_permission_or_admin(self):
        for action in ("install", "remove", "stop", "mcp_add"):
            with self.subTest(action=action), patch(
                "local_apps_service." + {
                    "install": "install_app",
                    "remove": "remove_app",
                    "stop": "stop_app",
                    "mcp_add": "add_mcp_server",
                }[action],
                return_value={"ok": True},
            ) as handler:
                with patch("personal_data.current_user", return_value="marta"):
                    with self.assertRaises(ValueError) as caught:
                        local_apps_service.run_action(
                            self.runtime, {"action": action}
                        )
                self.assertIn("Strumenti", str(caught.exception))
                handler.assert_not_called()

                with patch("personal_data.current_user", return_value="luca"):
                    self.assertEqual(
                        local_apps_service.run_action(
                            self.runtime, {"action": action}
                        ),
                        {"ok": True},
                    )
                handler.assert_called_once()

                handler.reset_mock()
                with patch("personal_data.current_user", return_value=""):
                    self.assertEqual(
                        local_apps_service.run_action(
                            self.runtime, {"action": action}
                        ),
                        {"ok": True},
                    )
                handler.assert_called_once()

    def test_read_only_actions_and_missing_auth_stay_allowed(self):
        with patch("personal_data.current_user", return_value="marta"):
            self.assertEqual(
                local_apps_service.run_action(
                    self.runtime, {"action": "list"}
                )["apps"],
                [],
            )
        self.runtime.AUTH = None
        with patch("local_apps_service.install_app", return_value={}) as handler:
            with patch("personal_data.current_user", return_value="marta"):
                local_apps_service.run_action(
                    self.runtime, {"action": "install"}
                )
        handler.assert_called_once()

    def test_wrapped_or_noisy_action_still_works(self):
        with patch("local_apps_service.install_app", return_value={}) as handler:
            for action in (
                "<value#26558398>install\n</value#26558398>",
                "<value#x>install",
                "  INSTALL  ",
            ):
                local_apps_service.run_action(
                    self.runtime, {"action": action}
                )
        self.assertEqual(handler.call_count, 3)

    def test_action_schema_accepts_free_text_for_wrapped_values(self):
        import app
        tool = next(
            item for item in app.APP_TOOLS if item["name"] == "local_apps"
        )
        action = tool["parameters"]["properties"]["action"]
        self.assertNotIn("enum", action)
        for name in local_apps_service.APP_ACTIONS:
            self.assertIn(name, action["description"])
        properties = tool["parameters"]["properties"]
        for name in ("port", "wait"):
            self.assertIn("string", properties[name]["type"])

    def test_start_all_starts_stopped_apps_and_skips_running(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            app_dir = root / "demo"
            app_dir.mkdir()
            runtime, _saved = make_runtime(root / "nokk")
            state = {"version": 1, "apps": {
                "demo": {
                    "name": "demo", "port": 8133, "command": "python app.py",
                    "root": str(app_dir), "pid": None,
                    "log_file": str(app_dir / ".nokk.log"),
                },
                "running": {
                    "name": "running", "port": 8134, "command": "python app.py",
                    "root": str(app_dir), "pid": 999999,
                    "log_file": str(app_dir / ".nokk.log"),
                },
            }}
            with patch(
                "local_apps_service.load_state", return_value=state
            ), patch("local_apps_service.save_state") as save, patch(
                "local_apps_service._launch", return_value=4242
            ) as launch, patch(
                "local_apps_service._pid_alive",
                side_effect=lambda pid: pid == 999999,
            ), patch("local_apps_service._port_open", return_value=False):
                local_apps_service.start_all(runtime)
            launch.assert_called_once()
            self.assertEqual(state["apps"]["demo"]["pid"], 4242)
            self.assertEqual(state["apps"]["running"]["pid"], 999999)
            save.assert_called_once()

    def test_start_all_never_stops_nokk_startup(self):
        runtime, _saved = make_runtime(Path(tempfile.gettempdir()) / "nokk-start")
        with patch(
            "local_apps_service.load_state", side_effect=OSError("disco")
        ):
            self.assertEqual(
                local_apps_service.start_all(runtime),
                {"version": 1, "apps": {}},
            )
        state = {"version": 1, "apps": {"demo": {
            "name": "demo", "port": 8135, "command": "python app.py",
            "root": str(Path(tempfile.gettempdir())), "pid": None,
        }}}
        with patch(
            "local_apps_service.load_state", return_value=state
        ), patch("local_apps_service._pid_alive", return_value=False), patch(
            "local_apps_service._port_open", return_value=False
        ), patch("local_apps_service._launch", return_value=11), patch(
            "local_apps_service.save_state", side_effect=OSError("disco")
        ):
            result = local_apps_service.start_all(runtime)
        self.assertEqual(result["apps"]["demo"]["pid"], 11)

    def test_local_apps_api_lists_and_controls_services(self):
        class Handler:
            def __init__(self, body=None):
                self.body = body
                self.status = None
                self.payload = None
                self.permissions = []

            def _require_web_auth(self):
                return True

            def _require_permission(self, permission):
                self.permissions.append(permission)
                return True

            def _send_json(self, status, payload):
                self.status = status
                self.payload = payload

            def _read_json(self):
                return self.body

        runtime, _saved = make_runtime(Path(tempfile.gettempdir()) / "nokk-api")
        apps = [{
            "name": "vikunja", "port": 3456, "status": "running",
            "path_url": "/proxy/3456/",
        }]
        handler = Handler()
        with patch(
            "local_apps_service.list_apps",
            return_value={"public_base": "", "apps": apps},
        ):
            self.assertTrue(
                local_apps_service._handle_local_apps_api(
                    handler, runtime, "GET"
                )
            )
        self.assertEqual(handler.status, 200)
        self.assertEqual(handler.payload["apps"], apps)
        self.assertEqual(handler.permissions, ["tools"])

        handler = Handler({
            "action": "<value#a>stop</value#a>",
            "name": "<value#b>vikunja\n</value#b>",
        })
        with patch(
            "local_apps_service.list_apps",
            return_value={"public_base": "", "apps": apps},
        ), patch("local_apps_service.stop_app") as stop:
            self.assertTrue(
                local_apps_service._handle_local_apps_api(
                    handler, runtime, "POST"
                )
            )
        self.assertEqual(handler.status, 200)
        stop.assert_called_once_with(runtime, {"name": "vikunja"})
        self.assertEqual(handler.payload["ok"], True)

    def test_settings_services_section_is_present(self):
        web = Path(__file__).resolve().parent.parent / "web"
        html = (web / "index.html").read_text(encoding="utf-8")
        script = (web / "app.js").read_text(encoding="utf-8")
        self.assertIn('data-settings-tab="services"', html)
        self.assertIn('data-settings-panel="services"', html)
        self.assertIn('id="settings-panel-services"', html)
        self.assertIn("/api/local-apps", script)
        self.assertIn("services: \"tools\"", script)

    def test_string_port_and_wait_are_accepted(self):
        self.assertEqual(
            local_apps_service._coerce_int("<value#x>8123\n</value#x>"),
            8123,
        )
        self.assertEqual(local_apps_service._coerce_int("8124"), 8124)
        self.assertEqual(local_apps_service._coerce_int(8125), 8125)
        self.assertIsNone(local_apps_service._coerce_int(True))
        self.assertIsNone(local_apps_service._coerce_int("nessuna"))
        self.assertEqual(local_apps_service._wait_seconds("15"), 15)
        result = local_apps_service.register_existing(
            self.runtime, {"port": "8766"}
        )
        self.assertEqual(result["name"], "porta-8766")
        self.assertFalse(result["test"]["ok"])
        with self.assertRaises(ValueError):
            local_apps_service.register_existing(self.runtime, {"port": "boh"})


if __name__ == "__main__":
    unittest.main()
