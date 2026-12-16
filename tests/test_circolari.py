"""Test dello scraper delle circolari scolastiche e dei comandi Telegram."""

import json
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import circolari_service
import nokk_workspace
import personal_data


def make_runtime(folder):
    sent = []
    locked = {}

    def save_json_file(path, data):
        Path(path).write_text(json.dumps(data), encoding="utf-8")

    def save_config_file(data):
        locked["saved"] = data
        Path(folder, "config.json").write_text(json.dumps(data), encoding="utf-8")

    def send_message(token, chat_id, text):
        sent.append((token, chat_id, text))

    runtime = SimpleNamespace(
        CONFIG_FILE=Path(folder) / "config.json",
        config={
            "circolari_url": circolari_service.DEFAULT_URL,
            "circolari_enabled": True,
        },
        config_lock=threading.RLock(),
        telegram_lock=threading.RLock(),
        telegram_config={
            "token": "123456:fake-token",
            "authorized_chats": ["42"],
        },
        save_json_file=save_json_file,
        save_config_file=save_config_file,
        _send_telegram_message=send_message,
    )
    return runtime, sent, locked


def entry(number, title):
    return {
        "id": f"https://example.edu.it/circolare/{number}/",
        "title": f"Circolare {number} — {title}",
        "url": f"https://example.edu.it/circolare/{number}/",
        "date": "16 Dic 2026",
        "summary": "",
    }


class CircolariConfigTests(unittest.TestCase):
    def test_default_config_has_circolari_enabled(self):
        import app
        with patch.object(app, "config", app.default_config()):
            saved = app.validate_config("openai", "gpt-4o-mini", "key")
        self.assertEqual(saved["circolari_url"], circolari_service.DEFAULT_URL)
        self.assertTrue(saved["circolari_enabled"])

    def test_circolari_url_and_toggle_are_validated(self):
        import app
        with patch.object(app, "config", app.default_config()):
            saved = app.validate_config(
                "openai", "gpt-4o-mini", "key",
                circolari_url="  https://www.example.edu.it/circolari/  ",
                circolari_enabled=False,
            )
            self.assertEqual(
                saved["circolari_url"], "https://www.example.edu.it/circolari/"
            )
            self.assertFalse(saved["circolari_enabled"])
            for bad in (
                {"circolari_url": "ftp://example.edu.it/circolari"},
                {"circolari_url": "http://localhost/circolari"},
                {"circolari_url": "http://192.168.1.5/circolari"},
                {"circolari_url": "", "circolari_enabled": True},
                {"circolari_enabled": "sì"},
            ):
                with self.subTest(bad=bad):
                    with self.assertRaises(ValueError):
                        app.validate_config("openai", "gpt-4o-mini", "key", **bad)
            disabled = app.validate_config(
                "openai", "gpt-4o-mini", "key",
                circolari_url="", circolari_enabled=False,
            )
            self.assertEqual(disabled["circolari_url"], "")
            self.assertFalse(disabled["circolari_enabled"])


class CircolariParsingTests(unittest.TestCase):
    def test_page_articles_are_read_with_number_date_and_title(self):
        page = (
            '<html><body><nav><a href="/circolare/">Le circolari</a></nav>'
            '<a class="presentation-card-link" href="/circolare/assemblea/">'
            '<article class="card card-article">'
            '<div class="date"><span class="year">2026</span>'
            '<span class="day">16</span><span class="month">Dic</span></div>'
            '<div class="card-article-content"><small>Circolare 192</small>'
            '<h2>Assemblea sindacale 21 dicembre</h2>'
            '<p>Si comunica che …</p></div></article></a>'
            '<a href="/circolare/page/2/">2</a></body></html>'
        )
        entries = circolari_service.parse_html(
            page, "https://www.pacinotti.edu.it/circolare/"
        )
        self.assertEqual(len(entries), 1)
        self.assertEqual(
            entries[0]["title"],
            "Circolare 192 — Assemblea sindacale 21 dicembre",
        )
        self.assertEqual(
            entries[0]["url"],
            "https://www.pacinotti.edu.it/circolare/assemblea/",
        )
        self.assertEqual(entries[0]["date"], "16 Dic 2026")

    def test_plain_link_list_is_read_as_fallback(self):
        page = (
            '<html><body><nav><a href="/">Home</a></nav><main>'
            '<a href="/circolari/12/">Circolare n. 12 del 15 dicembre: uscita anticipate</a>'
            '<a href="/privacy">Privacy</a></main></body></html>'
        )
        entries = circolari_service.parse_html(page, "https://example.edu.it/")
        self.assertEqual(len(entries), 1)
        self.assertIn("Circolare n. 12", entries[0]["title"])

    def test_rss_feed_is_read(self):
        feed = (
            '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>'
            '<item><title>Circolare 192 Assemblea</title>'
            '<link>https://example.edu.it/circolare/192/</link>'
            '<pubDate>Wed, 16 Dec 2026 08:18:54 +0000</pubDate>'
            '<description><![CDATA[<p>Testo</p>]]></description></item>'
            '</channel></rss>'
        )
        entries = circolari_service.parse_feed(feed, "https://example.edu.it/")
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["title"], "Circolare 192 Assemblea")
        self.assertEqual(entries[0]["url"], "https://example.edu.it/circolare/192/")
        self.assertEqual(entries[0]["summary"], "Testo")


class CircolariCheckTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.runtime, self.sent, self.saved = make_runtime(self.temp.name)
        personal_data.set_current_user("")
        self.addCleanup(personal_data.set_current_user, "")

    def test_first_check_sends_latest_and_later_checks_send_only_new(self):
        page = [entry(2, "Assemblea"), entry(1, "Uscita anticipata")]
        with patch.object(
            circolari_service, "fetch_entries", return_value=page
        ) as fetch:
            result = circolari_service.check_due(self.runtime, now=1000)
        self.assertEqual(result["sent"], 1)
        self.assertEqual(len(self.sent), 1)
        self.assertIn("Ultime circolari", self.sent[0][2])
        self.assertIn("Circolare 2", self.sent[0][2])
        self.assertIn("Circolare 1", self.sent[0][2])

        with patch.object(circolari_service, "fetch_entries", return_value=page):
            self.assertIsNone(
                circolari_service.check_due(
                    self.runtime,
                    now=1000 + circolari_service.CHECK_INTERVAL_SECONDS - 1,
                )
            )
        self.assertEqual(len(self.sent), 1)

        newer = [entry(3, "Nuova circolare")] + page
        with patch.object(
            circolari_service, "fetch_entries", return_value=newer
        ) as fetch:
            result = circolari_service.check_due(
                self.runtime,
                now=1000 + circolari_service.CHECK_INTERVAL_SECONDS + 1,
            )
        self.assertEqual(result["sent"], 1)
        self.assertEqual(len(self.sent), 2)
        self.assertIn("Nuove circolari (1)", self.sent[1][2])
        self.assertIn("Circolare 3", self.sent[1][2])
        self.assertNotIn("Circolare 2", self.sent[1][2])
        fetch.assert_called_once()

        with patch.object(circolari_service, "fetch_entries", return_value=newer):
            result = circolari_service.check_due(
                self.runtime,
                now=1000 + 2 * circolari_service.CHECK_INTERVAL_SECONDS + 2,
            )
        self.assertEqual(result["new"], [])
        self.assertEqual(len(self.sent), 2)

    def test_check_is_skipped_when_disabled_or_telegram_missing(self):
        self.runtime.config["circolari_enabled"] = False
        with patch.object(circolari_service, "fetch_entries") as fetch:
            self.assertIsNone(circolari_service.check_due(self.runtime, now=1000))
        fetch.assert_not_called()
        self.runtime.config["circolari_enabled"] = True
        self.runtime.telegram_config["authorized_chats"] = []
        with patch.object(circolari_service, "fetch_entries") as fetch:
            self.assertIsNone(circolari_service.check_due(self.runtime, now=1000))
        fetch.assert_not_called()

    def test_fetch_error_is_stored_and_reported(self):
        with patch.object(
            circolari_service, "fetch_entries", side_effect=ValueError("pagina non raggiungibile")
        ):
            self.assertIsNone(circolari_service.check_due(self.runtime, now=1000))
        state = circolari_service.load_state(self.runtime)
        self.assertIn("pagina non raggiungibile", state["last_error"])
        self.assertEqual(self.sent, [])

    def test_telegram_commands_change_config_and_check_now(self):
        reply = circolari_service.telegram_reply(
            "/circolari url https://www.example.edu.it/circolari/", self.runtime
        )
        self.assertIn("https://www.example.edu.it/circolari/", reply)
        self.assertEqual(
            self.runtime.config["circolari_url"],
            "https://www.example.edu.it/circolari/",
        )
        self.assertTrue(self.runtime.config["circolari_enabled"])
        self.assertEqual(
            self.saved["saved"]["circolari_url"],
            "https://www.example.edu.it/circolari/",
        )

        invalid = circolari_service.telegram_reply(
            "/circolari url http://localhost/circolari", self.runtime
        )
        self.assertTrue(invalid.startswith("⚠️"))
        self.assertEqual(
            self.runtime.config["circolari_url"],
            "https://www.example.edu.it/circolari/",
        )

        off = circolari_service.telegram_reply("/circolari off", self.runtime)
        self.assertIn("spento", off)
        self.assertFalse(self.runtime.config["circolari_enabled"])
        on = circolari_service.telegram_reply("/circolari on", self.runtime)
        self.assertIn("attivo", on)
        self.assertTrue(self.runtime.config["circolari_enabled"])

        page = [entry(7, "Gita scolastica")]
        with patch.object(circolari_service, "fetch_entries", return_value=page):
            check = circolari_service.telegram_reply(
                "/circolari controlla", self.runtime
            )
        self.assertIn("Circolare 7", check)
        self.assertIn("Gita scolastica", check)
        self.assertEqual(self.sent, [])

        status = circolari_service.telegram_reply("/circolari", self.runtime)
        self.assertIn("Circolari · attive", status)
        self.assertIn("Circolare 7", status)
        self.assertIn("https://www.example.edu.it/circolari/", status)

        with patch.object(circolari_service, "fetch_entries", return_value=page):
            again = circolari_service.telegram_reply(
                "/circolari controlla", self.runtime
            )
        self.assertIn("Nessuna nuova circolare", again)

    def test_unknown_or_other_commands_are_left_to_chat(self):
        self.assertIsNone(circolari_service.telegram_reply("ciao", self.runtime))
        self.assertIsNone(
            circolari_service.telegram_reply("/musica play", self.runtime)
        )

    def test_workspace_delegates_circolari_command(self):
        original = nokk_workspace.runtime
        nokk_workspace.runtime = self.runtime
        self.addCleanup(setattr, nokk_workspace, "runtime", original)
        with patch.object(
            circolari_service, "telegram_reply", return_value="🏫 ok"
        ) as handler:
            reply = nokk_workspace.telegram_reply("/circolari", now=None)
        self.assertEqual(reply, "🏫 ok")
        handler.assert_called_once()


if __name__ == "__main__":
    unittest.main()
