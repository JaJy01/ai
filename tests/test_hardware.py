import json
import os
import unittest
from unittest.mock import patch

import app
import hardware


class HardwarePolicyTests(unittest.TestCase):
    def tearDown(self):
        os.environ.pop("NOKK_LIGHT_MODE", None)

    def test_gpu_names_are_classified(self):
        self.assertTrue(hardware.is_dedicated_gpu_name("AMD Radeon RX 7800 XT"))
        self.assertTrue(hardware.is_dedicated_gpu_name("NVIDIA GeForce RTX 3060"))
        self.assertTrue(hardware.is_dedicated_gpu_name("Intel(R) Arc(TM) A770 Graphics"))
        self.assertFalse(hardware.is_dedicated_gpu_name("AMD Radeon(TM) Graphics"))
        self.assertFalse(hardware.is_dedicated_gpu_name("Intel(R) UHD Graphics 620"))
        self.assertFalse(hardware.is_dedicated_gpu_name("AMD Radeon 780M Graphics"))
        self.assertFalse(hardware.is_dedicated_gpu_name("Microsoft Basic Display Adapter"))
        self.assertFalse(hardware.is_dedicated_gpu_name(""))

    def test_light_mode_is_forced_by_env(self):
        with patch.dict(os.environ, {"NOKK_LIGHT_MODE": "1"}):
            self.assertTrue(hardware.use_light_model())
            self.assertEqual(hardware.model_for_local_ollama(), hardware.LIGHT_MODEL)
        with patch.dict(os.environ, {"NOKK_LIGHT_MODE": "0"}):
            self.assertFalse(hardware.use_light_model())
            self.assertEqual(hardware.model_for_local_ollama(), hardware.FULL_MODEL)
        with patch.dict(os.environ, {"NOKK_LIGHT_MODE": ""}):
            with patch.object(hardware, "has_dedicated_gpu", return_value=False):
                self.assertTrue(hardware.use_light_model())
            with patch.object(hardware, "has_dedicated_gpu", return_value=True):
                self.assertFalse(hardware.use_light_model())

    def test_policy_never_switches_automatically(self):
        local = {
            "provider": "custom", "model": hardware.FULL_MODEL,
            "base_url": "http://localhost:11434/v1",
            "models": {"custom": hardware.FULL_MODEL},
        }
        with patch.dict(os.environ, {"NOKK_LIGHT_MODE": ""}):
            with patch.object(hardware, "has_dedicated_gpu", return_value=False):
                # Senza GPU il modello scelto dall'utente resta quello.
                self.assertEqual(app.apply_hardware_model_policy(local), local)
            with patch.object(hardware, "has_dedicated_gpu", return_value=True):
                light = dict(local, model=hardware.LIGHT_MODEL,
                             models={"custom": hardware.LIGHT_MODEL})
                self.assertEqual(app.apply_hardware_model_policy(light), light)

    def test_policy_swaps_local_ollama_model_only_when_forced(self):
        local = {
            "provider": "custom", "model": hardware.FULL_MODEL,
            "base_url": "http://localhost:11434/v1",
            "models": {"custom": hardware.FULL_MODEL},
        }
        with patch.dict(os.environ, {"NOKK_LIGHT_MODE": "1"}):
            updated = app.apply_hardware_model_policy(local)
            self.assertEqual(updated["model"], hardware.LIGHT_MODEL)
            self.assertEqual(updated["models"]["custom"], hardware.LIGHT_MODEL)
            # Il dizionario di partenza non viene modificato.
            self.assertEqual(local["model"], hardware.FULL_MODEL)
            cloud = dict(local, base_url="https://llm.example.com/v1")
            self.assertEqual(app.apply_hardware_model_policy(cloud), cloud)
            personal = dict(local, model="my-own-model")
            self.assertEqual(app.apply_hardware_model_policy(personal), personal)
            openrouter = dict(local, provider="openrouter")
            self.assertEqual(app.apply_hardware_model_policy(openrouter), openrouter)
        with patch.dict(os.environ, {"NOKK_LIGHT_MODE": "0"}):
            light = dict(local, model=hardware.LIGHT_MODEL,
                         models={"custom": hardware.LIGHT_MODEL})
            updated = app.apply_hardware_model_policy(light)
            self.assertEqual(updated["model"], hardware.FULL_MODEL)

    def test_first_start_suggests_model_by_hardware(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / "config.json"
            with patch.object(app, "CONFIG_FILE", missing):
                with patch.dict(os.environ, {"NOKK_LIGHT_MODE": ""}):
                    with patch.object(hardware, "has_dedicated_gpu", return_value=True):
                        loaded = app.load_config_file()
                        self.assertEqual(loaded["provider"], "custom")
                        self.assertEqual(loaded["model"], hardware.FULL_MODEL)
                        self.assertEqual(loaded["models"]["custom"], hardware.FULL_MODEL)
                        self.assertEqual(loaded["base_url"], "http://localhost:11434/v1")
                        self.assertIn("cambiarlo", app.MODEL_TIP)
                    with patch.object(hardware, "use_light_model", return_value=True):
                        loaded = app.load_config_file()
                        self.assertEqual(loaded["model"], hardware.LIGHT_MODEL)
                        self.assertEqual(loaded["models"]["custom"], hardware.LIGHT_MODEL)
                self.assertFalse(missing.exists())

    def test_model_list_parses_remote_shapes(self):
        self.assertEqual(
            hardware.parse_model_list({"models": [{"name": "a"}, {"id": "b"}, "c", "a"]}),
            ["a", "b", "c"],
        )
        self.assertEqual(
            hardware.parse_model_list({"data": [{"id": "gpt-x"}]}),
            ["gpt-x"],
        )
        self.assertEqual(hardware.parse_model_list(["m2", "m1"]), ["m1", "m2"])
        self.assertEqual(hardware.parse_model_list({"altro": 1}), [])

    def test_available_models_uses_site_then_local_ollama(self):
        class Reply:
            def __init__(self, payload):
                self.payload = payload

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def read(self, _size=None):
                return json.dumps(self.payload).encode("utf-8")

        def site_ok(_request, timeout=None):
            return Reply({"models": ["gemma4:e2b-8k", "qwen3.5:2b-8k"]})

        def site_down(_request, timeout=None):
            raise OSError("sito non raggiungibile")

        with patch.object(hardware, "ollama_models") as local:
            result = hardware.available_models(opener=site_ok)
        self.assertEqual(result, {
            "models": ["gemma4:e2b-8k", "qwen3.5:2b-8k"], "source": "nokk",
        })
        local.assert_not_called()

        with patch.object(hardware, "ollama_models", return_value={"zeta", "alfa"}) as local:
            result = hardware.available_models(
                "http://localhost:11434/v1", opener=site_down,
            )
        self.assertEqual(result, {"models": ["alfa", "zeta"], "source": "ollama"})
        local.assert_called_once_with(timeout=2.0, root="http://localhost:11434")

        with patch.object(hardware, "ollama_models", return_value=None):
            result = hardware.available_models(opener=site_down)
        self.assertEqual(result, {"models": [], "source": "none"})


if __name__ == "__main__":
    unittest.main()
