"""Test del report settimanale GitHub e dei comandi Telegram."""

import datetime
import json
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import github_report_service
import personal_data


def make_runtime(folder):
    sent = []
    saved = {}

    def save_json_file(path, data):
        Path(path).write_text(json.dumps(data), encoding="utf-8")

    def save_config_file(data):
        saved["config"] = data
        Path(folder, "config.json").write_text(json.dumps(data), encoding="utf-8")

    def send_message(token, chat_id, text):
        sent.append((token, chat_id, text))

    runtime = SimpleNamespace(
        CONFIG_FILE=Path(folder) / "config.json",
        config={
            "github_report_enabled": True,
            "github_report_day": 6,
            "github_report_time": "09:00",
        },
        config_lock=threading.RLock(),
        telegram_lock=threading.RLock(),
        telegram_config={"token": "123456:fake-token", "authorized_chats": ["42"]},
        save_json_file=save_json_file,
        save_config_file=save_config_file,
        _send_telegram_message=send_message,
    )
    return runtime, sent, saved


def repo(index, category="MCP", stars=100):
    name = f"owner/{category.lower()}-repo-{index}"
    return {
        "id": f"https://github.com/{name}",
        "title": name,
        "full_name": name,
        "url": f"https://github.com/{name}",
        "description": f"Descrizione del repository {index}",
        "stars": stars,
        "language": "Python" if category == "MCP" else "Kotlin",
        "category": category,
    }


def api_item(name, stars=100, description="Tool interessante per NOKK", **extra):
    item = {
        "full_name": name,
        "html_url": f"https://github.com/{name}",
        "description": description,
        "stargazers_count": stars,
        "language": "Python",
        "archived": False,
        "disabled": False,
        "fork": False,
    }
    item.update(extra)
    return item


class GithubConfigTests(unittest.TestCase):
    def test_schedule_fields_have_defaults_and_validate(self):
        import app
        with patch.object(app, "config", app.default_config()):
            saved = app.validate_config("openai", "gpt-4o-mini", "key")
            self.assertTrue(saved["github_report_enabled"])
            self.assertEqual(saved["github_report_day"], 6)
            self.assertEqual(saved["github_report_time"], "09:00")
            custom = app.validate_config(
                "openai", "gpt-4o-mini", "key",
                github_report_enabled=False,
                github_report_day=0,
                github_report_time=" 18:30 ",
            )
            self.assertFalse(custom["github_report_enabled"])
            self.assertEqual(custom["github_report_day"], 0)
            self.assertEqual(custom["github_report_time"], "18:30")
            for bad in (
                {"github_report_enabled": "sì"},
                {"github_report_day": 7},
                {"github_report_day": -1},
                {"github_report_day": True},
                {"github_report_time": "25:00"},
                {"github_report_time": "9:00"},
                {"github_report_time": 900},
            ):
                with self.subTest(bad=bad):
                    with self.assertRaises(ValueError):
                        app.validate_config("openai", "gpt-4o-mini", "key", **bad)


class GithubCollectionTests(unittest.TestCase):
    def fake_search(self, query, sort="stars", per_page=50):
        if "mcp-server" in query:
            return [
                api_item(f"mcp/server-{i}", stars=500 - i)
                for i in range(1, 9)
            ]
        if "android-app" in query:
            return [
                api_item(f"android/app-{i}", stars=400 - i, description="App Android")
                for i in range(1, 9)
            ]
        if "self-hosted" in query:
            return [
                api_item(f"tool/automation-{i}", stars=300 - i)
                for i in range(1, 9)
            ]
        return []

    def test_report_has_at_least_ten_diverse_repos(self):
        now = datetime.datetime(2026, 12, 16, 10, 0)
        with patch.object(
            github_report_service, "github_search", side_effect=self.fake_search
        ):
            repos = github_report_service.collect_repos(now, [])
        self.assertEqual(len(repos), 10)
        names = [item["full_name"] for item in repos]
        self.assertEqual(len(set(names)), 10)
        categories = {item["category"] for item in repos}
        self.assertEqual(categories, {"MCP", "Android", "Tool"})
        self.assertTrue(all("full_name" in item and "url" in item for item in repos))

    def test_already_seen_repos_are_avoided(self):
        now = datetime.datetime(2026, 12, 16, 10, 0)
        with patch.object(
            github_report_service, "github_search", side_effect=self.fake_search
        ):
            first = github_report_service.collect_repos(now, [])
            seen = [item["full_name"] for item in first]
            second = github_report_service.collect_repos(now, seen)
        self.assertEqual(len(second), 10)
        self.assertFalse(set(item["full_name"] for item in second) & set(seen))

    def test_invalid_or_archived_repos_are_skipped(self):
        items = [
            api_item("ok/repo-1", stars=50),
            api_item("bad/archived", stars=99, archived=True),
            api_item("bad/fork", stars=99, fork=True),
            api_item("bad/empty", stars=99, description=""),
        ]
        # Meno di 10 repo validi: la funzione deve fallire, non inviare un report corto.
        with patch.object(
            github_report_service, "github_search", return_value=items
        ):
            with self.assertRaises(ValueError):
                github_report_service.collect_repos(
                    datetime.datetime(2026, 12, 16), []
                )

    def test_message_has_links_and_stays_short(self):
        repos = [repo(i, "MCP", stars=1200 - i) for i in range(1, 11)]
        text = github_report_service.format_report(
            repos, datetime.datetime(2026, 12, 20, 9, 0)
        )
        self.assertIn("GitHub · idee della settimana", text)
        self.assertEqual(text.count("[MCP]"), 10)
        self.assertIn("[owner/mcp-repo-1](https://github.com/owner/mcp-repo-1)", text)
        self.assertLessEqual(len(text), 3900)


class GithubScheduleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.runtime, self.sent, self.saved = make_runtime(self.temp.name)
        personal_data.set_current_user("")
        self.addCleanup(personal_data.set_current_user, "")
        self.repos = [repo(i) for i in range(1, 11)]

    def test_weekly_send_once_and_again_next_week(self):
        sunday = datetime.datetime(2026, 12, 20, 9, 5)
        with patch.object(
            github_report_service, "collect_repos", return_value=self.repos
        ):
            result = github_report_service.check_due(self.runtime, now=sunday)
        self.assertEqual(result["sent"], 1)
        self.assertEqual(len(self.sent), 1)
        self.assertIn("idee della settimana", self.sent[0][2])
        state = github_report_service.load_state(self.runtime)
        self.assertEqual(state["last_week"], "2026-W51")

        with patch.object(
            github_report_service, "collect_repos", return_value=self.repos
        ) as collect:
            self.assertIsNone(
                github_report_service.check_due(
                    self.runtime, now=sunday + datetime.timedelta(hours=1)
                )
            )
        collect.assert_not_called()
        self.assertEqual(len(self.sent), 1)

        next_sunday = sunday + datetime.timedelta(days=7)
        with patch.object(
            github_report_service, "collect_repos", return_value=self.repos
        ):
            result = github_report_service.check_due(
                self.runtime, now=next_sunday
            )
        self.assertEqual(result["sent"], 1)
        self.assertEqual(len(self.sent), 2)
        self.assertEqual(
            github_report_service.load_state(self.runtime)["last_week"], "2026-W52"
        )

    def test_missed_sunday_is_sent_when_nokk_restarts(self):
        monday = datetime.datetime(2026, 12, 21, 8, 0)
        with patch.object(
            github_report_service, "collect_repos", return_value=self.repos
        ):
            result = github_report_service.check_due(self.runtime, now=monday)
        self.assertEqual(result["sent"], 1)
        self.assertEqual(
            github_report_service.load_state(self.runtime)["last_week"], "2026-W51"
        )

    def test_skips_when_disabled_or_telegram_missing(self):
        sunday = datetime.datetime(2026, 12, 20, 9, 5)
        self.runtime.config["github_report_enabled"] = False
        with patch.object(github_report_service, "collect_repos") as collect:
            self.assertIsNone(github_report_service.check_due(self.runtime, now=sunday))
        collect.assert_not_called()
        self.runtime.config["github_report_enabled"] = True
        self.runtime.telegram_config["authorized_chats"] = []
        with patch.object(github_report_service, "collect_repos") as collect:
            self.assertIsNone(github_report_service.check_due(self.runtime, now=sunday))
        collect.assert_not_called()

    def test_failure_is_retried_later_not_every_tick(self):
        sunday = datetime.datetime(2026, 12, 20, 9, 5)
        with patch.object(
            github_report_service, "collect_repos",
            side_effect=ValueError("GitHub non è raggiungibile"),
        ) as collect:
            self.assertIsNone(github_report_service.check_due(self.runtime, now=sunday))
        self.assertEqual(collect.call_count, 1)
        state = github_report_service.load_state(self.runtime)
        self.assertIn("GitHub non è raggiungibile", state["last_error"])
        with patch.object(
            github_report_service, "collect_repos",
            side_effect=ValueError("GitHub non è raggiungibile"),
        ) as collect:
            self.assertIsNone(
                github_report_service.check_due(
                    self.runtime, now=sunday + datetime.timedelta(minutes=5)
                )
            )
        collect.assert_not_called()
        with patch.object(
            github_report_service, "collect_repos", return_value=self.repos
        ):
            result = github_report_service.check_due(
                self.runtime,
                now=sunday + datetime.timedelta(seconds=github_report_service.RETRY_SECONDS + 1),
            )
        self.assertEqual(result["sent"], 1)

    def test_telegram_commands(self):
        now = datetime.datetime(2026, 12, 16, 10, 0)
        with patch.object(
            github_report_service, "collect_repos", return_value=self.repos
        ), patch.object(github_report_service, "_now", return_value=now):
            report = github_report_service.telegram_reply("/github", self.runtime)
        self.assertIn("GitHub · idee della settimana", report)
        self.assertEqual(report.count("[MCP]"), 10)

        status = github_report_service.telegram_reply("/github stato", self.runtime)
        self.assertIn("Report GitHub · attivo", status)
        self.assertIn("Ogni domenica alle 09:00", status)
        self.assertIn("owner/mcp-repo-1", status)

        off = github_report_service.telegram_reply("/github off", self.runtime)
        self.assertIn("spento", off)
        self.assertFalse(self.runtime.config["github_report_enabled"])
        on = github_report_service.telegram_reply("/github on", self.runtime)
        self.assertIn("attivo", on)
        self.assertTrue(self.runtime.config["github_report_enabled"])

        day = github_report_service.telegram_reply("/github giorno 2", self.runtime)
        self.assertIn("martedì", day)
        self.assertEqual(self.runtime.config["github_report_day"], 1)
        self.assertEqual(self.saved["config"]["github_report_day"], 1)
        day_name = github_report_service.telegram_reply(
            "/github giorno domenica", self.runtime
        )
        self.assertIn("domenica", day_name)
        self.assertEqual(self.runtime.config["github_report_day"], 6)

        hour = github_report_service.telegram_reply("/github ora 18:30", self.runtime)
        self.assertIn("18:30", hour)
        self.assertEqual(self.runtime.config["github_report_time"], "18:30")
        bad = github_report_service.telegram_reply("/github ora 25:99", self.runtime)
        self.assertIn("HH:MM", bad)
        self.assertEqual(self.runtime.config["github_report_time"], "18:30")

        self.assertIsNone(
            github_report_service.telegram_reply("/circolari", self.runtime)
        )


if __name__ == "__main__":
    unittest.main()
