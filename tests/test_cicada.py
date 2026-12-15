"""The cicada tool: requests to the Cicada app bridge and its config."""

import io
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

import cicada_service


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


class CicadaServiceTests(unittest.TestCase):
    def call_with(self, payload, status=200):
        return FakeResponse(json.dumps(payload).encode("utf-8"))

    def test_search_sends_query_and_limit_with_bearer_token(self):
        with patch(
            "cicada_service.urlopen",
            return_value=self.call_with({"ok": True, "tracks": []}),
        ) as urlopen:
            result = cicada_service.request(
                "http://192.168.1.10:8787/", "tok-123",
                {"action": "search", "query": "Daft Punk", "limit": 5},
            )
        self.assertEqual(result["ok"], True)
        req = urlopen.call_args.args[0]
        self.assertEqual(req.full_url, "http://192.168.1.10:8787/search?q=Daft+Punk&limit=5")
        self.assertEqual(req.get_header("Authorization"), "Bearer tok-123")

    def test_play_posts_playlist_or_query(self):
        with patch(
            "cicada_service.urlopen",
            return_value=self.call_with({"ok": True}),
        ) as urlopen:
            cicada_service.request(
                "http://phone:8787", "tok",
                {"action": "play", "playlist": "Preferiti", "query": "One More Time"},
            )
        req = urlopen.call_args.args[0]
        self.assertEqual(req.full_url, "http://phone:8787/play")
        self.assertEqual(req.get_method(), "POST")
        self.assertEqual(
            json.loads(req.data.decode("utf-8")),
            {"playlist": "Preferiti", "query": "One More Time"},
        )

    def test_playlists_and_playlist_read_routes(self):
        with patch(
            "cicada_service.urlopen",
            side_effect=lambda *a, **k: self.call_with({"ok": True}),
        ) as urlopen:
            cicada_service.request("http://phone:8787", "t", {"action": "playlists"})
            self.assertEqual(urlopen.call_args.args[0].full_url, "http://phone:8787/playlists")
            cicada_service.request(
                "http://phone:8787", "t", {"action": "playlist", "playlist": "La mia lista"}
            )
            self.assertEqual(
                urlopen.call_args.args[0].full_url,
                "http://phone:8787/playlist?id=La+mia+lista",
            )

    def test_controls_post_to_their_route(self):
        for action in ("pause", "resume", "next", "previous", "status"):
            with self.subTest(action=action):
                with patch(
                    "cicada_service.urlopen",
                    return_value=self.call_with({"ok": True}),
                ) as urlopen:
                    cicada_service.request("http://phone:8787", "t", {"action": action})
                req = urlopen.call_args.args[0]
                if action == "status":
                    self.assertEqual(req.full_url, "http://phone:8787/status")
                    self.assertEqual(req.get_method(), "GET")
                else:
                    self.assertEqual(req.full_url, f"http://phone:8787/{action}")
                    self.assertEqual(req.get_method(), "POST")

    def test_app_error_message_is_shown(self):
        error = HTTPError(
            "http://phone:8787/play", 400, "Bad Request", {},
            io.BytesIO(json.dumps({"ok": False, "error": "playlist non trovata"}).encode("utf-8")),
        )
        with patch("cicada_service.urlopen", side_effect=error):
            with self.assertRaises(ValueError) as caught:
                cicada_service.request(
                    "http://phone:8787", "t", {"action": "play", "playlist": "X"}
                )
        self.assertIn("playlist non trovata", str(caught.exception))

    def test_unreachable_app_has_a_clear_error(self):
        with patch("cicada_service.urlopen", side_effect=URLError("down")):
            with self.assertRaises(ValueError) as caught:
                cicada_service.request("http://phone:8787", "t", {"action": "status"})
        self.assertIn("Cicada non raggiungibile", str(caught.exception))

    def test_messy_action_still_finds_the_real_one(self):
        with patch(
            "cicada_service.urlopen",
            return_value=self.call_with({"ok": True, "tracks": []}),
        ) as urlopen:
            cicada_service.request(
                "http://phone:8787", "t",
                {"action": "<value#0f456630>\nsearch", "query": "syrup"},
            )
        req = urlopen.call_args.args[0]
        self.assertEqual(req.full_url, "http://phone:8787/search?q=syrup")

    def test_action_wrapped_in_tags_still_works(self):
        with patch(
            "cicada_service.urlopen",
            return_value=self.call_with({"ok": True}),
        ) as urlopen:
            cicada_service.request(
                "http://phone:8787", "t",
                {
                    "action": "<value#0071b27c>play</value#0071b27c>",
                    "query": "syrup",
                },
            )
        req = urlopen.call_args.args[0]
        self.assertEqual(req.full_url, "http://phone:8787/play")
        self.assertEqual(json.loads(req.data.decode("utf-8")), {"query": "syrup"})

    def test_wrapped_query_is_cleaned_before_search_and_play(self):
        with patch(
            "cicada_service.urlopen",
            side_effect=lambda *a, **k: self.call_with({"ok": True}),
        ) as urlopen:
            cicada_service.request(
                "http://phone:8787", "t",
                {
                    "action": "<value#e2e3ab76>play</value#e2e3ab76>",
                    "query": "<value#e2e3ab76>syrup</value#e2e3ab76>",
                },
            )
            req = urlopen.call_args.args[0]
            self.assertEqual(
                json.loads(req.data.decode("utf-8")), {"query": "syrup"}
            )
            cicada_service.request(
                "http://phone:8787", "t",
                {"action": "search", "query": "<value#e2e3ab76>syrup</value#e2e3ab76>"},
            )
        req = urlopen.call_args.args[0]
        self.assertEqual(req.full_url, "http://phone:8787/search?q=syrup")

    def test_query_without_action_plays_the_song(self):
        with patch(
            "cicada_service.urlopen",
            return_value=self.call_with({"ok": True}),
        ) as urlopen:
            cicada_service.request(
                "http://phone:8787", "t", {"query": "syrup"}
            )
        req = urlopen.call_args.args[0]
        self.assertEqual(req.full_url, "http://phone:8787/play")
        self.assertEqual(json.loads(req.data.decode("utf-8")), {"query": "syrup"})

    def test_saved_playlist_name_in_query_plays_the_playlist(self):
        with patch(
            "cicada_service.urlopen",
            return_value=self.call_with({"ok": True}),
        ) as urlopen:
            cicada_service.request(
                "http://phone:8787", "t",
                {
                    "action": "<value#x>play</value#x>",
                    "query": "<value#x>Auto</value#x>",
                },
                playlists=["Auto", "Palestra"],
            )
        req = urlopen.call_args.args[0]
        self.assertEqual(req.full_url, "http://phone:8787/play")
        self.assertEqual(
            json.loads(req.data.decode("utf-8")), {"playlist": "Auto"}
        )

    def test_saved_playlist_modes_are_sent_with_play(self):
        with patch(
            "cicada_service.urlopen",
            return_value=self.call_with({"ok": True}),
        ) as urlopen:
            cicada_service.request(
                "http://phone:8787", "t",
                {"action": "play", "query": "<value#x>auto</value#x>"},
                playlists=["Auto"],
                playlist_modes={"Auto": {"shuffle": True, "repeat": "all"}},
            )
        req = urlopen.call_args.args[0]
        self.assertEqual(req.full_url, "http://phone:8787/play")
        self.assertEqual(
            json.loads(req.data.decode("utf-8")),
            {"playlist": "Auto", "shuffle": True, "repeat": "all"},
        )

    def test_play_arguments_override_saved_modes(self):
        with patch(
            "cicada_service.urlopen",
            return_value=self.call_with({"ok": True}),
        ) as urlopen:
            cicada_service.request(
                "http://phone:8787", "t",
                {"action": "play", "playlist": "Auto", "shuffle": False, "repeat": "one"},
                playlists=["Auto"],
                playlist_modes={"Auto": {"shuffle": True, "repeat": "all"}},
            )
        payload = json.loads(urlopen.call_args.args[0].data.decode("utf-8"))
        self.assertEqual(
            payload,
            {"playlist": "Auto", "shuffle": False, "repeat": "one"},
        )

    def test_shuffle_and_repeat_actions(self):
        with patch(
            "cicada_service.urlopen",
            side_effect=lambda *a, **k: self.call_with({"ok": True}),
        ) as urlopen:
            cicada_service.request(
                "http://phone:8787", "t", {"action": "shuffle", "shuffle": "on"}
            )
            req = urlopen.call_args.args[0]
            self.assertEqual(req.full_url, "http://phone:8787/shuffle")
            self.assertEqual(req.get_method(), "POST")
            self.assertEqual(json.loads(req.data.decode("utf-8")), {"on": True})
            cicada_service.request(
                "http://phone:8787", "t", {"action": "repeat", "repeat": "brano"}
            )
            req = urlopen.call_args.args[0]
            self.assertEqual(req.full_url, "http://phone:8787/repeat")
            self.assertEqual(json.loads(req.data.decode("utf-8")), {"mode": "one"})
            cicada_service.request(
                "http://phone:8787", "t", {"action": "repeat", "repeat": "playlist"}
            )
            self.assertEqual(
                json.loads(urlopen.call_args.args[0].data.decode("utf-8")),
                {"mode": "all"},
            )

    def test_bad_shuffle_or_repeat_are_rejected(self):
        for arguments in (
            {"action": "shuffle"},
            {"action": "shuffle", "shuffle": "forse"},
            {"action": "repeat"},
            {"action": "repeat", "repeat": "sempre"},
        ):
            with self.subTest(arguments=arguments):
                with patch("cicada_service.urlopen") as urlopen:
                    with self.assertRaises(ValueError):
                        cicada_service.request("http://phone:8787", "t", arguments)
                urlopen.assert_not_called()

    def test_query_not_saved_stays_a_song(self):
        with patch(
            "cicada_service.urlopen",
            return_value=self.call_with({"ok": True}),
        ) as urlopen:
            cicada_service.request(
                "http://phone:8787", "t",
                {"action": "play", "query": "Auto"},
                playlists=["Palestra"],
            )
        req = urlopen.call_args.args[0]
        self.assertEqual(
            json.loads(req.data.decode("utf-8")), {"query": "Auto"}
        )

    def test_list_playlists_reads_names_from_cicada(self):
        with patch(
            "cicada_service.urlopen",
            return_value=self.call_with({
                "ok": True,
                "playlists": [
                    {"id": "abc", "name": " Auto ", "owner": "io"},
                    {"id": "x"},
                    "boh",
                ],
            }),
        ) as urlopen:
            result = cicada_service.list_playlists("http://phone:8787", "t")
        self.assertEqual(
            result, [{"id": "abc", "name": "Auto", "owner": "io"}]
        )
        req = urlopen.call_args.args[0]
        self.assertEqual(req.full_url, "http://phone:8787/playlists")
        self.assertEqual(req.get_header("Authorization"), "Bearer t")

    def test_bad_arguments_are_rejected_before_any_call(self):
        for arguments in (
            {"action": "search"},
            {"action": "play"},
            {"action": "playlist"},
            {"action": "boh"},
        ):
            with self.subTest(arguments=arguments):
                with patch("cicada_service.urlopen") as urlopen:
                    with self.assertRaises(ValueError):
                        cicada_service.request("http://phone:8787", "t", arguments)
                urlopen.assert_not_called()


class CicadaToolSchemaTests(unittest.TestCase):
    def test_action_accepts_free_text_so_wrapped_values_reach_the_service(self):
        import app
        tool = next(item for item in app.APP_TOOLS if item["name"] == "cicada")
        action = tool["parameters"]["properties"]["action"]
        self.assertNotIn("enum", action)
        for name in cicada_service.ACTIONS:
            self.assertIn(name, action["description"])


class CicadaConfigTests(unittest.TestCase):
    def test_validates_url_and_token_pair(self):
        import app
        with patch.object(app, "config", app.default_config()):
            base = {
                "provider": "openai", "model": "gpt-4o-mini", "api_key": "k",
            }
            saved = app.validate_config(
                **base, cicada_url="http://192.168.1.10:8787/", cicada_token="abc"
            )
            self.assertEqual(saved["cicada_url"], "http://192.168.1.10:8787")
            self.assertEqual(saved["cicada_token"], "abc")
            self.assertEqual(saved["cicada_playlists"], [])
            with_lists = app.validate_config(
                **base,
                cicada_url="http://192.168.1.10:8787",
                cicada_token="abc",
                cicada_playlists=[" Auto ", "Auto", "Palestra"],
                cicada_playlist_modes={
                    "Auto": {"shuffle": True, "repeat": "all"},
                    "Palestra": {"shuffle": False, "repeat": "off"},
                    "Non salvata": {"shuffle": True, "repeat": "all"},
                },
            )
            self.assertEqual(with_lists["cicada_playlists"], ["Auto", "Palestra"])
            self.assertEqual(
                with_lists["cicada_playlist_modes"],
                {"Auto": {"shuffle": True, "repeat": "all"}},
            )
            for bad_modes in ("Auto", {"Auto": {"shuffle": "sì"}}, {"Auto": {"repeat": "x"}}, {"Auto": 1}):
                with self.subTest(bad_modes=bad_modes):
                    with self.assertRaises(ValueError):
                        app.validate_config(
                            **base,
                            cicada_url="http://192.168.1.10:8787",
                            cicada_token="abc",
                            cicada_playlists=["Auto"],
                            cicada_playlist_modes=bad_modes,
                        )
            self.assertEqual(
                app.validate_config(**base)["cicada_playlists"], []
            )
            for bad in (
                {"cicada_playlists": "Auto"},
                {"cicada_playlists": [1]},
                {"cicada_playlists": [""]},
                {"cicada_playlists": ["x" * 121]},
                {"cicada_playlists": [f"p{i}" for i in range(51)]},
            ):
                with self.subTest(bad=bad):
                    with self.assertRaises(ValueError):
                        app.validate_config(**base, **bad)
            for bad in (
                {"cicada_url": "ftp://phone:8787", "cicada_token": "abc"},
                {"cicada_url": "http://phone:8787"},
                {"cicada_token": "abc"},
            ):
                with self.subTest(bad=bad):
                    with self.assertRaises(ValueError):
                        app.validate_config(**base, **bad)


if __name__ == "__main__":
    unittest.main()
