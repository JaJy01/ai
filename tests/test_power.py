import json
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch

import app
import power


class PowerLeaseTests(unittest.TestCase):
    def setUp(self):
        power.reset()

    def tearDown(self):
        power.reset()
        app._local_model_loaded = False
        app._local_model_touched = 0.0

    def test_warm_needs_all_sources_to_release_and_expires(self):
        self.assertTrue(power.set_warm("conversation", True, 30, now=100.0))
        self.assertTrue(power.set_warm("settings", True, 30, now=100.0))
        self.assertTrue(power.warm_active(now=110.0))
        self.assertTrue(power.set_warm("conversation", False, now=110.0))
        self.assertTrue(power.warm_active(now=110.0))
        self.assertFalse(power.set_warm("settings", False, now=110.0))
        self.assertFalse(power.warm_active(now=110.0))
        # Un permesso scade da solo se chi lo chiede non lo rinnova.
        power.set_warm("conversation", True, 5, now=200.0)
        self.assertTrue(power.warm_active(now=204.0))
        self.assertFalse(power.warm_active(now=206.0))

    def test_game_mode_expires_on_its_own(self):
        self.assertTrue(power.set_game(True, 5, now=300.0))
        self.assertTrue(power.game_active(now=301.0))
        self.assertFalse(power.game_active(now=306.0))
        self.assertTrue(power.set_game(True, 5, now=400.0))
        self.assertFalse(power.set_game(False, now=401.0))
        self.assertFalse(power.game_active(now=401.0))

    def test_power_update_validates_and_updates_status(self):
        status = app.apply_power_update({
            "source": "conversation", "warm": True, "seconds": 30,
        })
        self.assertTrue(status["warm"])
        self.assertIn("conversation", status["sources"])
        status = app.apply_power_update({"source": "conversation", "warm": False})
        self.assertFalse(status["warm"])
        status = app.apply_power_update({"source": "game", "game": True, "seconds": 10})
        self.assertTrue(status["game"])
        with self.assertRaises(ValueError):
            app.apply_power_update({"source": "conversation", "warm": "si"})
        with self.assertRaises(ValueError):
            app.apply_power_update({"source": "conversation", "seconds": 30})
        with self.assertRaises(ValueError):
            app.apply_power_update({"source": "conversation", "warm": True, "seconds": -1})


class FakeOllama(BaseHTTPRequestHandler):
    calls = []
    loaded = ["gemma4:e2b-8k"]

    def log_message(self, *_args):
        return

    def _json(self, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/api/ps":
            self._json({"models": [{"name": name} for name in FakeOllama.loaded]})
        else:
            self._json({})

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length) or b"{}")
        FakeOllama.calls.append((self.path, body))
        self._json({"done": True})


class OllamaControlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeOllama)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_address[1]}/v1"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        FakeOllama.calls.clear()
        FakeOllama.loaded = ["gemma4:e2b-8k"]
        power.reset()
        app._local_model_loaded = False
        app._local_model_touched = 0.0

    def tearDown(self):
        power.reset()
        app._local_model_loaded = False
        app._local_model_touched = 0.0

    def test_ollama_root_and_commands(self):
        self.assertEqual(power.ollama_root("http://localhost:11434/v1"), "http://localhost:11434")
        self.assertEqual(power.ollama_root("collegamento-non-valido"), "")
        self.assertTrue(power.unload_model(self.base_url, "gemma4:e2b-8k"))
        self.assertTrue(power.keep_model(self.base_url, "gemma4:e2b-8k", 600))
        self.assertEqual(len(FakeOllama.calls), 2)
        self.assertEqual(FakeOllama.calls[0][0], "/api/generate")
        self.assertEqual(FakeOllama.calls[0][1], {"model": "gemma4:e2b-8k", "keep_alive": 0})
        self.assertEqual(FakeOllama.calls[1][1]["keep_alive"], 600)
        self.assertEqual(power.loaded_models(self.base_url), {"gemma4:e2b-8k"})

    def test_tick_unloads_in_game_even_if_recent(self):
        app._local_model_loaded = True
        app._local_model_touched = time.monotonic()
        with patch.object(app, "local_ollama_target", return_value=(self.base_url, "gemma4:e2b-8k")), \
                patch.object(power, "warm_active", return_value=False), \
                patch.object(power, "game_active", return_value=True), \
                patch.object(power, "set_low_priority") as low:
            app._power_tick()
            low.assert_called_with(True)
        self.assertIn(("model", "gemma4:e2b-8k"), [(k, v) for path, body in FakeOllama.calls for k, v in body.items()])
        self.assertFalse(app._local_model_loaded)

    def test_tick_keeps_model_while_conversation_is_open(self):
        app._local_model_loaded = True
        app._local_model_touched = time.monotonic() - 500
        with patch.object(app, "local_ollama_target", return_value=(self.base_url, "gemma4:e2b-8k")), \
                patch.object(power, "warm_active", return_value=True), \
                patch.object(power, "game_active", return_value=False), \
                patch.object(power, "set_low_priority"):
            app._power_tick()
        self.assertTrue(any(body.get("keep_alive", 0) > 0 for _, body in FakeOllama.calls))
        self.assertTrue(app._local_model_loaded)

    def test_tick_waits_before_unloading_then_frees(self):
        app._local_model_loaded = True
        app._local_model_touched = time.monotonic()
        with patch.object(app, "local_ollama_target", return_value=(self.base_url, "gemma4:e2b-8k")), \
                patch.object(power, "warm_active", return_value=False), \
                patch.object(power, "game_active", return_value=False), \
                patch.object(power, "set_low_priority"):
            app._power_tick()
            self.assertEqual(FakeOllama.calls, [])
            app._local_model_touched = time.monotonic() - 5
            app._power_tick()
        self.assertTrue(any(body.get("keep_alive") == 0 for _, body in FakeOllama.calls))
        self.assertFalse(app._local_model_loaded)


class ModelPolicyTests(unittest.TestCase):
    def test_local_target_works_with_any_local_ollama_model(self):
        local = {
            "provider": "custom", "model": "gemma4:e2b-8k",
            "base_url": "http://localhost:11434/v1",
        }
        self.assertEqual(
            app.local_ollama_target(local),
            ("http://localhost:11434/v1", "gemma4:e2b-8k"),
        )
        # Anche un modello scelto dall'utente segue le regole di risparmio.
        self.assertEqual(
            app.local_ollama_target(dict(local, model="mio-modello")),
            ("http://localhost:11434/v1", "mio-modello"),
        )
        self.assertIsNone(app.local_ollama_target(dict(local, model="")))
        self.assertIsNone(app.local_ollama_target(dict(local, provider="openai")))
        self.assertIsNone(
            app.local_ollama_target(dict(local, base_url="https://api.example.com/v1"))
        )


if __name__ == "__main__":
    unittest.main()
