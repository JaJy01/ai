import json
import unittest
from pathlib import Path

import app

WEB = Path(__file__).resolve().parent.parent / "web"


class ContextBudgetTests(unittest.TestCase):
    def test_the_first_request_and_the_latest_turns_are_kept(self):
        messages = [{"role": "user", "content": "requisito iniziale " * 20}]
        for index in range(60):
            messages.append({
                "role": "user" if index % 2 == 0 else "assistant",
                "content": f"messaggio {index} " * 10,
            })
        trimmed = app.trim_chat_context(messages, 2000)
        self.assertEqual(trimmed[0], messages[0])
        self.assertEqual(trimmed[-1], messages[-1])
        self.assertLess(len(trimmed), len(messages))

    def test_a_short_conversation_is_untouched(self):
        messages = [{"role": "user", "content": "ciao"}]
        self.assertEqual(app.trim_chat_context(messages, 16000), messages)


class StreamingParserTests(unittest.TestCase):
    def test_google_sse_accumulates_text(self):
        events = [
            {"candidates": [{"content": {"parts": [{"text": "Ciao "}]}}]},
            {"candidates": [{"content": {"parts": [{"text": "mondo"}]}}]},
        ]
        lines = [f"data: {json.dumps(event)}" for event in events]
        message, calls = app.parse_stream_response("google", iter(lines), "job")
        self.assertEqual(message["content"], "Ciao mondo")
        self.assertEqual(calls, [])

    def test_anthropic_sse_accumulates_text_and_tool_calls(self):
        events = [
            {"type": "content_block_start", "index": 0,
             "content_block": {"type": "text", "text": ""}},
            {"type": "content_block_delta", "index": 0,
             "delta": {"type": "text_delta", "text": "Ecco"}},
            {"type": "content_block_start", "index": 1,
             "content_block": {"type": "tool_use", "id": "t1",
                               "name": "web_search", "input": {}}},
            {"type": "content_block_delta", "index": 1,
             "delta": {"type": "input_json_delta",
                       "partial_json": '{"query": "meteo"}'}},
        ]
        lines = [f"data: {json.dumps(event)}" for event in events]
        message, calls = app.parse_stream_response("anthropic", iter(lines), "job")
        self.assertEqual(message["content"], "Ecco")
        self.assertEqual(calls[0]["name"], "web_search")
        self.assertEqual(calls[0]["arguments"], {"query": "meteo"})


class SettingsWiringTests(unittest.TestCase):
    def test_the_new_settings_and_changelog_are_wired(self):
        page = (WEB / "index.html").read_text(encoding="utf-8")
        for marker in (
            'id="provider-test"', 'id="fallback-provider"',
            'id="daily-token-budget"', 'id="context-token-budget"',
            'id="update-rollback"', 'id="update-changelog"',
            'id="update-changelog-list"',
            'id="activity-list"', "Novità di questa versione",
        ):
            self.assertIn(marker, page)
        script = (WEB / "app.js").read_text(encoding="utf-8")
        for marker in (
            "confirmTokenBudget", "loadActivity", "loadOllamaModels",
            "renderUpdateChangelog", "update-pending",
        ):
            self.assertIn(marker, script)
        history = (WEB / "chat-history.js").read_text(encoding="utf-8")
        self.assertIn("chat-save-status", history)
        self.assertIn("pinned", history)
        self.assertIn("nokkOpenChatFromSearch", history)
        self.assertIn("nokkConversation?.highlight", history)
        self.assertIn("refreshHistory", history)
        self.assertIn('note.kind === "chat"', script)
        self.assertIn("highlightSearchResult", script)
        self.assertIn('id="tts-voice"', page)
        self.assertIn('id="tts-rate"', page)
        for marker in (
            "speechActive", "editDistanceAtMostOne", "initVoiceSettings",
            "notifyReplyInBackground",
        ):
            self.assertIn(marker, script)
        self.assertIn('href="/favicon.svg"', page)
        self.assertIn('src="/theme-boot.js"', page)
        self.assertNotIn("<script>\n", page)
        boot = (WEB / "theme-boot.js").read_text(encoding="utf-8")
        for skin in ("nuclear", "midnight", "sand", "focus", "search", "studio"):
            self.assertIn(skin, boot)
        self.assertIn("notification.onclick", script)
        self.assertIn('action: "media"', script)


class PromptLibraryTests(unittest.TestCase):
    def test_saved_prompts_are_wired_in_the_composer(self):
        page = (WEB / "index.html").read_text(encoding="utf-8")
        for marker in (
            'id="prompt-library"', 'id="prompt-library-toggle"',
            'id="prompt-library-save"', 'id="prompt-library-list"',
            'src="/prompt-library.js"',
        ):
            self.assertIn(marker, page)
        script = (WEB / "prompt-library.js").read_text(encoding="utf-8")
        for marker in (
            "nokk-saved-prompts-v1", "MAX_PROMPTS", "insertPrompt",
            "renderPrompts", "window.prompt", "localStorage",
        ):
            self.assertIn(marker, script)
        self.assertIn('"/prompt-library.js"', (WEB.parent / "web_static.py").read_text(encoding="utf-8"))


class MachineControlTests(unittest.TestCase):
    def test_status_is_read_only_and_has_the_new_metrics(self):
        status = app.control_machine({"action": "status"})
        for field in ("load_average", "cpu_temperature_c", "battery"):
            self.assertIn(field, status)
        self.assertNotIn("hostname", status)
        self.assertNotIn("user", status)

    def test_invalid_volume_and_urls_are_refused_before_running_commands(self):
        with self.assertRaises(ValueError):
            app.control_machine({"action": "volume", "value": 101})
        with self.assertRaises(ValueError):
            app.control_machine({"action": "open_url", "url": "file:///etc/passwd"})
        with self.assertRaises(ValueError):
            app.control_machine({"action": "spegni"})

    def test_the_assistant_tool_is_registered(self):
        tool = next(
            item for item in app.APP_TOOLS if item["name"] == "control_machine"
        )
        action = tool["parameters"]["properties"]["action"]
        self.assertNotIn("enum", action)
        self.assertIn("volume_up", action["description"])
        self.assertIn("lock", action["description"])


class FallbackConfigTests(unittest.TestCase):
    def config(self, **overrides):
        values = {
            "provider": "openai",
            "api_key": "sk-main",
            "api_keys": {"openai": "sk-main", "google": "google-key"},
            "fallback_provider": "google",
            "fallback_model": "gemini-2.0-flash",
        }
        values.update(overrides)
        return values

    def test_a_network_failure_can_switch_to_the_saved_provider(self):
        fallback = app.fallback_chat_config(self.config())
        self.assertEqual(fallback["provider"], "google")
        self.assertEqual(fallback["api_key"], "google-key")
        self.assertEqual(fallback["model"], "gemini-2.0-flash")

    def test_fallback_without_a_key_is_not_used(self):
        self.assertIsNone(app.fallback_chat_config(self.config(api_keys={})))
        self.assertIsNone(app.fallback_chat_config(self.config(
            fallback_provider="custom", fallback_model="local",
        )))


class ConfigFeatureTests(unittest.TestCase):
    def base(self, **overrides):
        values = dict(
            provider="openai", model="gpt-4o-mini", api_key="sk-test",
            workspace=str(app.APP_DIR),
        )
        values.update(overrides)
        return app.validate_config(**values)

    def test_context_and_daily_budget_are_validated(self):
        saved = self.base(context_token_budget=24000, daily_token_budget=50000)
        self.assertEqual(saved["context_token_budget"], 24000)
        self.assertEqual(saved["daily_token_budget"], 50000)
        with self.assertRaises(ValueError):
            self.base(context_token_budget=10)
        with self.assertRaises(ValueError):
            self.base(daily_token_budget=-1)

    def test_fallback_needs_both_provider_and_model(self):
        with self.assertRaises(ValueError):
            self.base(fallback_provider="openai")
        saved = self.base(
            fallback_provider="openai", fallback_model="gpt-4o-mini",
        )
        self.assertEqual(saved["fallback_provider"], "openai")


if __name__ == "__main__":
    unittest.main()
