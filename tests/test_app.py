import io
import base64
import datetime
import json
import os
import re
import sys
import tempfile
import threading
import time
import unittest
import zipfile
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qsl, unquote_plus, urlsplit
from urllib.request import Request, urlopen

from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

import app
import support


class FakeResponse:
    def __init__(self, payload=None):
        self.payload = payload or {
            "choices": [{"message": {"content": "Ciao dal modello."}}],
        }

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return json.dumps(self.payload).encode("utf-8")


class FakeStreamResponse:
    def __init__(self, lines):
        self.lines = lines

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def __iter__(self):
        return iter(self.lines)

    def read(self):
        return b"".join(self.lines)


class FakeHtmlResponse:
    def __init__(self, html):
        self.html = html

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self, _size=None):
        return self.html.encode("utf-8")


class FakePictureResponse:
    """A camera address answered: bytes plus the type the host claims."""

    def __init__(self, body, content_type):
        self.body = body
        self.headers = {"Content-Type": content_type}

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self, _size=None):
        return self.body


class FakeStatusHtmlResponse(FakeHtmlResponse):
    def __init__(self, html, status=200):
        super().__init__(html)
        self.status = status


class AppRouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config_directory = tempfile.TemporaryDirectory()
        app.CONFIG_FILE = Path(cls.config_directory.name) / "config.json"
        app.WORKFLOWS_FILE = Path(cls.config_directory.name) / "workflows.json"
        app.PLANNER_FILE = Path(cls.config_directory.name) / "planner.json"
        app.TELEGRAM_FILE = Path(cls.config_directory.name) / "telegram.json"
        app.GOOGLE_CALENDAR_FILE = (
            Path(cls.config_directory.name) / "google_calendar.json"
        )
        app.API_FILE = Path(cls.config_directory.name) / "api.json"
        app.HUB_FILE = Path(cls.config_directory.name) / "hub.json"
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), app.AppHandler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()
        cls.config_directory.cleanup()

    def setUp(self):
        app.CONFIG_FILE.unlink(missing_ok=True)
        app.WORKFLOWS_FILE.unlink(missing_ok=True)
        app.PLANNER_FILE.unlink(missing_ok=True)
        app.TELEGRAM_FILE.unlink(missing_ok=True)
        app.GOOGLE_CALENDAR_FILE.unlink(missing_ok=True)
        app.API_FILE.unlink(missing_ok=True)
        app.HUB_FILE.unlink(missing_ok=True)
        app.globe_cache.clear()
        with app.hub_lock:
            app.hub_settings.clear()
            app.hub_settings.update(app.default_hub_settings())
        with app.api_lock:
            app.api_config.clear()
            app.api_config.update(app.default_api_config())
        app.api_rate_limiter.reset()
        with app.exports_lock:
            app.exports.clear()
        with app.google_calendar_lock:
            app.google_calendar_config.clear()
            app.google_calendar_config.update(app.default_google_calendar())
            app.google_oauth_states.clear()
            app.google_access_token_cache["token"] = None
            app.google_access_token_cache["expires_at"] = 0.0
        with app.config_lock:
            app.config.update(app.default_config())
            app.workflows.clear()
            app.planner.clear()
            app.planner.update(app.default_planner())
        with app.telegram_lock:
            app.telegram_config.clear()
            app.telegram_config.update({
                "token": None,
                "bot_username": None,
                "authorized_chats": [],
                "offset": 0,
            })
            app.telegram_pairing = None
        with app.telegram_conversations_lock:
            app.telegram_conversations.clear()

    def request_json(self, path, payload):
        request = Request(
            f"{self.base_url}{path}",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request) as response:
            return json.loads(response.read())


    def test_image_provider_test_returns_catalog(self):
        payload = {"models": [{"id": "sensenova/sensenova-u1.5-lite",
                               "name": "SenseNova U1.5 Lite"}], "count": 1}
        with patch("http_post.test_image_provider", return_value=payload) as probe:
            result = self.request_json(
                "/api/image-provider-test",
                {"base_url": "https://api.xkiro.com/v1", "api_key": "segreto"},
            )
        self.assertEqual(result, payload)
        args, _ = probe.call_args
        self.assertEqual(args[0], {
            "base_url": "https://api.xkiro.com/v1",
            "api_key": "segreto",
        })

    def test_environment_route_saves_without_returning_values(self):
        path = app.CONFIG_FILE.with_name("env-route.json")
        old_path = app.ENVIRONMENT_FILE
        old_values = dict(app.environment_values)
        app.ENVIRONMENT_FILE = path
        with app.environment_lock:
            app.environment_values.clear()
        try:
            saved = self.request_json(
                "/api/env", {"name": "NOKK_ROUTE_TEST", "value": "segreto"}
            )
            self.assertEqual(saved["count"], 1)
            self.assertNotIn("segreto", json.dumps(saved))
            with urlopen(f"{self.base_url}/api/env") as response:
                listed = json.loads(response.read())
            self.assertEqual(listed["variables"][0]["name"], "NOKK_ROUTE_TEST")
            self.assertNotIn("segreto", json.dumps(listed))
            import os
            self.assertEqual(os.environ["NOKK_ROUTE_TEST"], "segreto")
        finally:
            import os
            os.environ.pop("NOKK_ROUTE_TEST", None)
            with app.environment_lock:
                app.environment_values.clear()
                app.environment_values.update(old_values)
            app.ENVIRONMENT_FILE = old_path
            path.unlink(missing_ok=True)


    def test_godseye_status_reports_the_local_globe(self):
        app.godseye_cache.update({"at": 0.0, "tools": None})
        with patch(
            "app._godseye_rpc",
            return_value={"tools": [{"name": "aircraft_in_area"}]},
        ), urlopen(f"{self.base_url}/api/godseye") as response:
            status = json.loads(response.read())
        self.assertTrue(status["reachable"])
        self.assertEqual(status["tools"], 1)
        self.assertEqual(status["url"], app.GODS_EYE_DEFAULT_URL)
        self.assertTrue(status["embed"].endswith("/?embed=1"))

    def test_godseye_route_returns_the_globe_link(self):
        place = {"name": "Milano", "country": "IT", "latitude": 45.4642,
                 "longitude": 9.19}
        call = {"structuredContent": {
            "summary": "3 aerei sopra Milano",
            "url": "http://localhost:4173/?view=milano",
        }}
        with patch("app.world_city", return_value=place), patch(
            "app._godseye_rpc", return_value=call
        ):
            result = self.request_json(
                "/api/godseye", {"action": "planes", "city": "Milano"}
            )
        self.assertEqual(result["view"]["kind"], "godseye")
        self.assertEqual(result["url"], "http://localhost:4173/?view=milano")
        self.assertIn("3 aerei", result["reply"])
        globe = result["view"]["globe"]
        self.assertTrue(globe["embed"].endswith("/?embed=1"))
        self.assertEqual(globe["view"], {})

    def test_godseye_route_embeds_the_globe(self):
        place = {"name": "Milano", "country": "IT", "latitude": 45.4642,
                 "longitude": 9.19}
        globe_view = {
            "camera": {"lat": 45.4642, "lon": 9.19, "altitude": 20000},
            "layers": ["aircraft"],
        }
        call = {"structuredContent": {
            "summary": "3 aerei sopra Milano",
            "url": "http://localhost:4173/?view=milano",
            "view": globe_view,
        }}
        with patch("app.world_city", return_value=place), patch(
            "app._godseye_rpc", return_value=call
        ):
            result = self.request_json(
                "/api/godseye", {"action": "planes", "city": "Milano"}
            )
        self.assertEqual(result["view"]["globe"]["view"], globe_view)
        self.assertTrue(result["view"]["globe"]["embed"].endswith("/?embed=1"))

    def test_godseye_route_reports_a_stopped_globe(self):
        place = {"name": "Milano", "country": "IT", "latitude": 45.4642,
                 "longitude": 9.19}
        with patch("app.world_city", return_value=place), patch(
            "app._godseye_rpc", side_effect=RuntimeError("God's Eye View non risponde")
        ):
            with self.assertRaises(HTTPError) as raised:
                self.request_json(
                    "/api/godseye", {"action": "planes", "city": "Milano"}
                )
        self.assertEqual(raised.exception.code, 503)
        self.assertIn("non risponde", json.loads(raised.exception.read())["error"])

    def test_the_globe_frame_uses_this_machine_address_from_another_device(self):
        app.godseye_cache.update({"at": 0.0, "tools": None})
        request = Request(
            f"{self.base_url}/api/godseye", headers={"Host": "192.168.1.50:8000"}
        )
        with patch(
            "app._godseye_rpc",
            return_value={"tools": [{"name": "aircraft_in_area"}]},
        ), urlopen(request) as response:
            status = json.loads(response.read())
        self.assertEqual(status["url"], app.GODS_EYE_DEFAULT_URL)
        self.assertEqual(status["browser_url"], "http://192.168.1.50:4173")
        self.assertEqual(status["embed"], "http://192.168.1.50:4173/?embed=1")

    def test_the_hub_page_allows_the_globe_from_another_device(self):
        request = Request(
            f"{self.base_url}/hub", headers={"Host": "192.168.1.50:8000"}
        )
        with urlopen(request) as response:
            policy = response.headers.get("Content-Security-Policy")
        self.assertIn("frame-src https://embed.windy.com", policy)
        self.assertIn("http://192.168.1.50:4173", policy)

    def test_a_public_globe_address_is_left_alone(self):
        with patch.object(
            app, "gods_eye_url", return_value="https://globe.example.com"
        ):
            browser_url = app.gods_eye_browser_url("192.168.1.50:8000")
        self.assertEqual(browser_url, "https://globe.example.com")

    def test_world_endpoint_draws_the_planes_over_a_city(self):
        payload = {"ac": [
            {"hex": "abc123", "flight": "TEST1", "lat": 45.47, "lon": 9.19,
             "alt_baro": 10000, "gs": 300, "t": "A320"},
        ]}
        place = {"name": "Milano", "country": "IT", "latitude": 45.4642,
                 "longitude": 9.19}
        app.world_cache.clear()
        with patch("app.world_city", return_value=place), patch(
            "app._world_json", return_value=payload
        ):
            result = self.request_json("/api/world", {"action": "planes"})
        self.assertEqual(result["view"]["kind"], "planes")
        self.assertEqual(result["view"]["count"], 1)
        self.assertIn("1 aerei", result["reply"])

    def test_world_endpoint_rejects_an_unknown_action(self):
        with self.assertRaises(HTTPError) as raised:
            self.request_json("/api/world", {"action": "boh"})
        self.assertEqual(raised.exception.code, 400)
        self.assertIn("immagini", json.loads(raised.exception.read())["error"])

    def test_hub_stream_settings_are_shared_between_devices(self):
        with urlopen(f"{self.base_url}/api/hub") as response:
            initial = json.loads(response.read())
        self.assertEqual(initial["stream_url"], "")
        self.assertEqual(initial["stream_name"], "")
        saved = self.request_json(
            "/api/hub",
            {
                "stream_url": "https://ice.example/radio.mp3",
                "stream_name": "Radio di casa",
            },
        )
        self.assertTrue(saved["ok"])
        with urlopen(f"{self.base_url}/api/hub") as response:
            public_hub = json.loads(response.read())
        self.assertEqual(public_hub["stream_url"], "https://ice.example/radio.mp3")
        self.assertEqual(public_hub["stream_name"], "Radio di casa")
        stored = json.loads(app.HUB_FILE.read_text(encoding="utf-8"))
        self.assertEqual(stored["stream_url"], "https://ice.example/radio.mp3")

    def test_hub_stream_settings_do_not_touch_the_provider_config(self):
        self.assertFalse(app.CONFIG_FILE.exists())
        self.request_json("/api/hub", {"stream_url": "https://ice.example/radio.mp3"})
        self.assertFalse(app.CONFIG_FILE.exists())
        with app.config_lock:
            self.assertIsNone(app.config["provider"])

    def test_hub_stream_settings_reject_a_foreign_scheme(self):
        with self.assertRaises(HTTPError) as raised:
            self.request_json("/api/hub", {"stream_url": "ftp://ice.example/radio"})
        self.assertEqual(raised.exception.code, 400)
        payload = json.loads(raised.exception.read())
        self.assertIn("http", payload["error"])

    def test_hub_address_moves_the_globe_and_the_frame_policy(self):
        saved = self.request_json(
            "/api/hub", {"gods_eye_url": "http://192.168.1.50:4173/"}
        )
        self.assertEqual(saved["gods_eye_url"], "http://192.168.1.50:4173")
        app.godseye_cache.update({"at": 0.0, "tools": None})
        with patch(
            "app._godseye_rpc",
            return_value={"tools": [{"name": "aircraft_in_area"}]},
        ), urlopen(f"{self.base_url}/api/godseye") as response:
            status = json.loads(response.read())
        self.assertEqual(status["url"], "http://192.168.1.50:4173")
        self.assertEqual(status["embed"], "http://192.168.1.50:4173/?embed=1")
        self.assertEqual(status["address"], "http://192.168.1.50:4173")
        with urlopen(f"{self.base_url}/hub") as response:
            policy = response.headers.get("Content-Security-Policy")
        self.assertIn("frame-src https://embed.windy.com http://192.168.1.50:4173", policy)

    def test_hub_address_falls_back_to_the_server_default(self):
        self.request_json("/api/hub", {"gods_eye_url": "http://192.168.1.50:4173"})
        self.request_json("/api/hub", {"gods_eye_url": ""})
        app.godseye_cache.update({"at": 0.0, "tools": None})
        with patch(
            "app._godseye_rpc",
            return_value={"tools": [{"name": "aircraft_in_area"}]},
        ), urlopen(f"{self.base_url}/api/godseye") as response:
            status = json.loads(response.read())
        self.assertEqual(status["address"], "")
        self.assertEqual(status["url"], app.GODS_EYE_DEFAULT_URL)

    def test_the_globe_reads_flights_from_the_public_feed(self):
        payload = {"ac": [
            {"hex": "abc123", "flight": "ITA123", "lat": 45.4, "lon": 9.1,
             "alt_baro": 30000, "gs": 400, "t": "A320"},
        ]}
        place = {"name": "Milano", "latitude": 45.46, "longitude": 9.19}
        with patch("app._globe_request", return_value=json.dumps(payload)) as feed, \
                patch("app.world_city", return_value=place):
            data = app.globe_data({"action": "flights", "city": "Milano"})
        self.assertEqual(data["count"], 1)
        self.assertEqual(data["items"][0]["title"], "ITA123")
        self.assertEqual(data["items"][0]["lat"], 45.4)
        self.assertIn("A320", data["items"][0]["meta"])
        self.assertIn("m", data["items"][0]["meta"])
        self.assertIn("api.adsb.lol", feed.call_args.args[0])

    def test_the_globe_summarises_earthquakes(self):
        payload = {"features": [{
            "geometry": {"coordinates": [9.1, 45.4, 10]},
            "properties": {"mag": 3.2, "place": "Milano"},
        }]}
        app.globe_cache.clear()
        with patch("app._globe_request", return_value=json.dumps(payload)):
            data = app.globe_data({"action": "earthquakes", "lat": "45.4", "lon": "9.1"})
        self.assertEqual(data["viewport"], "world")
        self.assertEqual(data["items"][0]["meta"], "M 3.2")
        self.assertEqual(data["items"][0]["lon"], 9.1)

    def test_the_globe_reads_radio_stations_and_drops_broken_ones(self):
        payload = [
            {"name": "Radio A", "url_resolved": "https://a.example/stream",
             "country": "IT", "bitrate": 128, "tags": "pop"},
            {"name": "Rotta", "url": "", "url_resolved": ""},
        ]
        app.globe_cache.clear()
        with patch("app._globe_request", return_value=json.dumps(payload)):
            data = app.globe_data({"action": "radio", "lat": "45.4", "lon": "9.1"})
        self.assertEqual(data["count"], 1)
        self.assertEqual(data["items"][0]["url"], "https://a.example/stream")

    def test_the_globe_parses_satellite_tles(self):
        text = (
            "ISS (ZARYA)\n"
            "1 25544U 98067A   24300.50000000  .00020000  00000+0  35000-3 0  9991\n"
            "2 25544  51.6400 100.0000 0005000  90.0000 270.0000 15.50000000123456\n"
        )
        app.globe_cache.clear()
        with patch("app._globe_request", return_value=text):
            data = app.globe_data({"action": "satellites", "lat": "0", "lon": "0"})
        self.assertEqual(data["count"], 1)
        self.assertEqual(data["items"][0]["title"], "ISS (ZARYA)")
        self.assertTrue(data["items"][0]["line1"].startswith("1 "))

    def test_the_globe_reads_natural_events(self):
        payload = {
            "events": [{
                "title": "Incendio sul Vesuvio",
                "categories": [{"title": "Wildfires"}],
                "geometry": [{
                    "date": "2026-11-30T10:00:00Z",
                    "type": "Point",
                    "coordinates": [14.43, 40.82],
                }],
            }]
        }
        app.globe_cache.clear()
        with patch("app._globe_request", return_value=json.dumps(payload)):
            data = app.globe_data({"action": "events", "lat": "40.8", "lon": "14.4"})
        self.assertEqual(data["count"], 1)
        self.assertEqual(data["items"][0]["lat"], 40.82)
        self.assertIn("Wildfires", data["items"][0]["meta"])
        self.assertEqual(data["viewport"], "world")

    def test_the_globe_returns_radar_tiles(self):
        payload = {
            "host": "https://tilecache.rainviewer.com",
            "radar": {"past": [{"path": "/v2/radar/123", "time": 1764500000}]},
        }
        app.globe_cache.clear()
        with patch("app._globe_request", return_value=json.dumps(payload)):
            data = app.globe_data({"action": "radar", "lat": "45.4", "lon": "9.1"})
        self.assertEqual(
            data["tiles"],
            "https://tilecache.rainviewer.com/v2/radar/123/256/{z}/{x}/{y}/2/1_1.png",
        )
        self.assertEqual(data["count"], 1)
        self.assertEqual(data["items"], [])

    def test_the_globe_reads_the_starlink_catalogue(self):
        text = (
            "STARLINK-1007\n"
            "1 44713U 19074A   24001.00000000  .00000000  00000-0  00000-0 0  9999\n"
            "2 44713  53.0000  10.0000 0001000  90.0000 270.0000 15.06000000 10000\n"
        )
        app.globe_cache.clear()
        with patch("app._globe_request", return_value=text) as feed:
            data = app.globe_data({"action": "starlink", "lat": "0", "lon": "0"})
        self.assertEqual(data["count"], 1)
        self.assertIn("GROUP=starlink", feed.call_args[0][0])

    def test_the_globe_follows_a_chosen_satellite(self):
        support.assert_globe_features(self, self.base_url)

    def test_the_radar_offers_its_frames(self):
        payload = {
            "host": "https://tilecache.rainviewer.com",
            "radar": {"past": [
                {"path": "/v2/radar/aaa", "time": 1764500000},
                {"path": "/v2/radar/bbb", "time": 1764500600},
            ]},
        }
        app.globe_cache.clear()
        with patch("app._globe_request", return_value=json.dumps(payload)):
            data = app.globe_data({"action": "radar", "lat": "45.4", "lon": "9.1"})
        self.assertEqual(len(data["steps"]), 2)
        self.assertIn("/v2/radar/bbb/256/", data["steps"][-1]["tiles"])

    def test_the_globe_filters_events_by_time_window(self):
        fresh = datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z")
        payload = {"events": [
            {
                "title": "Incendio vecchio",
                "categories": [{"title": "Wildfires"}],
                "geometry": [{"date": "2020-01-01T00:00:00Z", "type": "Point", "coordinates": [14.4, 40.8]}],
            },
            {
                "title": "Tempesta di oggi",
                "categories": [{"title": "Severe Storms"}],
                "geometry": [{"date": fresh, "type": "Point", "coordinates": [9.2, 45.5]}],
            },
        ]}
        app.globe_cache.clear()
        with patch("app._globe_request", return_value=json.dumps(payload)):
            data = app.globe_data({
                "action": "events", "since": "1", "lat": "45.4", "lon": "9.1",
            })
        self.assertEqual([item["title"] for item in data["items"]], ["Tempesta di oggi"])

    def test_the_globe_falls_back_to_opensky_for_flights(self):
        def feed(url, *args, **kwargs):
            if "adsb.lol" in url:
                raise RuntimeError("adsb.lol non raggiungibile")
            return json.dumps({"states": [[
                "abc123", "TEST123", "Italy", 1, 1, 9.19, 45.46, 10000,
                False, 200, 90, 0, None, 10000, "1234", False, 0,
            ]]})

        app.globe_cache.clear()
        with patch("app._globe_request", side_effect=feed):
            items = app.globe_flights(45.46, 9.19, 180)
        self.assertEqual(items[0]["title"], "TEST123")
        self.assertIn("10000 m", items[0]["meta"])

    def test_the_globe_reads_flights_from_adsb_fi_when_adsb_lol_refuses(self):
        payload = {"ac": [
            {"hex": "def456", "flight": "ITY456", "lat": 45.5, "lon": 9.2,
             "alt_baro": 32000, "gs": 420, "t": "A319"},
        ]}
        asked = []

        def feed(url, *args, **kwargs):
            asked.append(url)
            if "adsb.lol" in url:
                raise RuntimeError("Il servizio ha rifiutato la richiesta (HTTP 429).")
            return json.dumps(payload)

        app.globe_cache.clear()
        with patch("app._globe_request", side_effect=feed):
            items = app.globe_flights(45.46, 9.19, 180)
        self.assertEqual(items[0]["title"], "ITY456")
        self.assertTrue(any("opendata.adsb.fi" in url for url in asked))

    def test_the_globe_keeps_the_last_flights_when_every_source_is_out(self):
        payload = {"ac": [
            {"hex": "abc123", "flight": "ITA123", "lat": 45.4, "lon": 9.1,
             "alt_baro": 30000, "gs": 400, "t": "A320"},
        ]}
        app.globe_cache.clear()
        with patch("app._globe_request", return_value=json.dumps(payload)):
            first = app.globe_flights(45.46, 9.19, 180)
        # The cached answer is older than the cache window: the next call has
        # to ask the sources again.
        with app.globe_cache_lock:
            for entry in app.globe_cache.values():
                entry["at"] -= app.GLOBE_CACHE_SECONDS * 2
        with patch(
            "app._globe_request",
            side_effect=RuntimeError("Il servizio ha rifiutato la richiesta (HTTP 429)."),
        ):
            again = app.globe_flights(45.46, 9.19, 180)
        self.assertEqual([item["title"] for item in again],
                         [item["title"] for item in first])

    def test_the_globe_refits_the_view_when_the_window_changes(self):
        support.assert_globe_features(self, self.base_url)
        script = support.fetch_text(self.base_url, "/globe.js")
        self.assertIn('window.addEventListener("resize", scheduleResize)', script)
        self.assertIn("syncMapPadding({ refit: true })", script)
        # fitBounds throws on the globe projection as soon as the panel leaves
        # little room: that is what kept the points out of sight.
        self.assertIn("globeCamera(", script)
        self.assertNotIn("maplibregl.LngLatBounds", script)

    def test_the_globe_lists_what_is_nearby(self):
        app.globe_cache.clear()
        with patch("app.load_config_file", return_value={"weather_city": ""}):
            empty = app.globe_data({"action": "nearby"})
        self.assertFalse(empty["configured"])

        app.globe_cache.clear()
        with patch("app.load_config_file", return_value={"weather_city": "Milano"}),                 patch("app.world_city", return_value={
                    "latitude": 45.46, "longitude": 9.19, "name": "Milano",
                }),                 patch("app.globe_flights", return_value=[
                    {"lat": 45.5, "lon": 9.2, "title": "AEE855"},
                ]),                 patch("app.globe_earthquakes", return_value=[]),                 patch("app.globe_events", return_value=[]):
            data = app.globe_data({"action": "nearby"})
        self.assertTrue(data["configured"])
        self.assertEqual(data["center"]["name"], "Milano")
        self.assertEqual(data["items"][0]["title"], "Aerei")
        self.assertEqual(data["items"][0]["count"], 1)

    def test_the_globe_hands_a_point_to_the_chat(self):
        support.assert_globe_features(self, self.base_url)
        script = support.fetch_text(self.base_url, "/app.js")
        self.assertIn("applyIncomingLink", script)
        self.assertIn('params.get("ask")', script)

    def test_the_chat_shows_a_reply_while_it_streams(self):
        script = support.fetch_text(self.base_url, "/app.js")
        self.assertIn("partial_reply", script)
        self.assertIn("message-streaming", script)
        self.assertIn("waitForChatJob(result.job_id, pending)", script)

    def test_the_update_button_only_appears_with_an_update(self):
        page = support.fetch_text(self.base_url, "/")
        script = support.fetch_text(self.base_url, "/app.js")
        button = page.split('id="update-open"', 1)[1].split(">", 1)[0]
        self.assertIn("hidden", button)
        self.assertIn("refreshUpdateButton", script)
        self.assertIn("result.available && !result.dirty", script)

    def test_the_hub_has_the_nearby_widget(self):
        script = support.fetch_text(self.base_url, "/hub.js")
        self.assertIn("mountNearby", script)
        self.assertIn("Intorno a me", script)
        self.assertIn("/api/globe?action=nearby", script)

    def test_the_app_ships_the_theme_registry(self):
        with urlopen(f"{self.base_url}/theme.js") as response:
            script = response.read().decode("utf-8")
        for theme in ("nuclear", "midnight", "sand", "focus", "search", "studio"):
            self.assertIn(f'"{theme}"', script)
        self.assertIn("nokkTheme", script)

    def test_some_themes_rearrange_the_home(self):
        css = support.fetch_text(self.base_url, "/style.css")
        self.assertIn(':root[data-skin="focus"] .sidebar', css)
        self.assertIn(':root[data-skin="search"] .composer', css)
        self.assertIn(':root[data-skin="studio"] .sidebar', css)
        self.assertIn("order: 2", css)

    def test_every_page_offers_the_same_themes(self):
        support.assert_theme_pages(self, self.base_url)

    def test_the_globe_endpoint_answers_with_the_layer(self):
        app.globe_cache.clear()
        with patch("app._globe_request", return_value=json.dumps({"elements": []})):
            with urlopen(
                f"{self.base_url}/api/globe?action=cameras&lat=45.4&lon=9.1"
            ) as response:
                data = json.loads(response.read())
        self.assertEqual(data["action"], "cameras")
        self.assertEqual(data["count"], 0)

    def test_the_globe_races_the_overpass_mirrors_for_cameras(self):
        payload = {"elements": [
            {"type": "node", "lat": 45.4, "lon": 9.1,
             "tags": {"man_made": "surveillance", "name": "Duomo",
                       "surveillance:type": "webcam",
                       "contact:webcam": "https://cam.example/duomo.jpg"}},
        ]}
        asked = []

        def feed(url, data=None, timeout=None):
            asked.append(url)
            if "openstreetmap.fr" in url:
                raise RuntimeError("Il servizio ha rifiutato la richiesta (HTTP 502).")
            return json.dumps(payload)

        app.globe_cache.clear()
        app.camera_live.clear()
        with patch("app._globe_request", side_effect=feed), \
                patch("app.camera_picture", return_value=(b"\xff\xd8\xff", "image/jpeg")):
            items = app.globe_cameras(45.46, 9.19, 180)
        self.assertEqual(items[0]["title"], "Duomo")
        self.assertEqual(items[0]["meta"], "webcam")
        self.assertEqual(items[0]["kind"], "camera")
        self.assertEqual(items[0]["stream"], "https://cam.example/duomo.jpg")
        self.assertGreaterEqual(len(asked), 2)

    def test_the_globe_keeps_the_last_cameras_when_overpass_is_down(self):
        payload = {"elements": [
            {"type": "node", "lat": 45.4, "lon": 9.1,
             "tags": {"man_made": "surveillance", "name": "Duomo",
                       "contact:webcam": "https://cam.example/duomo.jpg"}},
        ]}
        app.globe_cache.clear()
        app.camera_live.clear()
        with patch("app._globe_request", return_value=json.dumps(payload)), \
                patch("app.camera_picture", return_value=(b"\xff\xd8\xff", "image/jpeg")):
            first = app.globe_cameras(45.46, 9.19, 180)
        with app.globe_cache_lock:
            for entry in app.globe_cache.values():
                entry["at"] -= 3600
        with patch("app._globe_request", side_effect=RuntimeError("HTTP 504")):
            again = app.globe_cameras(45.46, 9.19, 180)
        self.assertEqual([item["title"] for item in again],
                         [item["title"] for item in first])

    def test_the_rail_lists_each_source_only_once(self):
        script = (app.APP_DIR / "web" / "globe.js").read_text(encoding="utf-8")
        # Aerei and Telecamere were in both sections, and Starlink was a second
        # satellite button: the rail must show one entry per thing.
        self.assertNotIn('{ action: "planes"', script)
        self.assertNotIn('{ action: "webcams"', script)
        self.assertNotIn('{ action: "starlink"', script)
        for label in ('label: "Aerei"', 'label: "Telecamere"', 'label: "Satelliti"'):
            self.assertEqual(script.count(label), 1, label)

    def test_the_globe_draws_a_camera_layer_it_already_has(self):
        script = (app.APP_DIR / "web" / "globe.js").read_text(encoding="utf-8")
        # The client keeps the last answer per URL and asks for the cameras once
        # in the background, so picking them does not wait for Overpass.
        self.assertIn("layerCache", script)
        self.assertIn("prefetchCameras", script)

    def test_the_camera_patch_grows_with_the_rail_radius(self):
        asked = []

        def feed(url, data=None, timeout=None):
            asked.append(unquote_plus(data or ""))
            return json.dumps({"elements": []})

        app.globe_cache.clear()
        with patch("app._globe_request", side_effect=feed):
            app.globe_cameras(45.46, 9.19, 50)
            app.globe_cameras(45.46, 9.19, 600)
        # 50 km keeps the small patch, 600 km a wider one: the radius used to
        # be ignored and every option showed the same cameras.
        small = next(entry for entry in asked if "out center 250;" in entry)
        big = next(entry for entry in asked if "out center 700;" in entry)
        self.assertIn("45.9600", small)
        self.assertIn("46.8100", big)

    def test_the_city_and_radius_hide_when_the_layer_is_worldwide(self):
        page = (app.APP_DIR / "web" / "globe.html").read_text(encoding="utf-8")
        self.assertIn('id="globe-city-field"', page)
        self.assertIn('id="globe-radius-field"', page)
        # Satelliti, terremoti, eventi e radar leggono un feed mondiale: città e
        # raggio non li cambierebbero, quindi spariscono dalla barra.
        script = (app.APP_DIR / "web" / "globe.js").read_text(encoding="utf-8")
        self.assertIn("WORLD_ACTIONS", script)
        self.assertIn("els.cityField.hidden", script)

    def test_the_layer_keeps_only_the_cameras_that_send_a_picture(self):
        payload = {"elements": [
            {"type": "node", "lat": 45.4, "lon": 9.1,
             "tags": {"man_made": "surveillance", "name": "Duomo",
                      "contact:webcam": "https://cam.example/duomo.jpg"}},
            {"type": "node", "lat": 45.5, "lon": 9.2,
             "tags": {"name": "Spenta", "contact:webcam": "https://cam.example/spenta"}},
            {"type": "node", "lat": 45.6, "lon": 9.3,
             "tags": {"name": "Palo", "operator": "Comune"}},
        ]}
        asked = []

        def feed(url, data=None, timeout=None):
            asked.append(unquote_plus(data or ""))
            return json.dumps(payload)

        def picture(address):
            # The switched-off camera hands back nothing.
            if "spenta" in address:
                return None
            return (b"\xff\xd8\xff", "image/jpeg")

        app.globe_cache.clear()
        app.camera_live.clear()
        with patch("app._globe_request", side_effect=feed), \
                patch("app.camera_picture", side_effect=picture):
            items = app.globe_cameras(45.46, 9.19, 180)
        self.assertEqual([item["title"] for item in items], ["Duomo"])
        # A pole with no address is not asked for at all, and the query no
        # longer lets those nodes crowd out the cameras in its own limit.
        query = next(entry for entry in asked if "out center" in entry)
        self.assertNotIn('node["man_made"="surveillance"](', query)
        self.assertIn('nwr["contact:webcam"]', query)
        # The check is remembered: picking the layer again costs no fetch.
        app.globe_cache.clear()
        with patch("app._globe_request", side_effect=feed), \
                patch("app.camera_picture", side_effect=picture) as again:
            second = app.globe_cameras(45.46, 9.19, 180)
        self.assertEqual([item["title"] for item in second], ["Duomo"])
        self.assertFalse(again.called)

    def test_the_camera_check_keeps_the_answer_for_the_next_build(self):
        app.camera_live.clear()
        with patch("app.camera_picture", return_value=(b"\xff\xd8\xff", "image/jpeg")) as fetch:
            first = app.camera_live_links(["https://cam.example/a.jpg"])
            second = app.camera_live_links(["https://cam.example/a.jpg"])
        self.assertEqual(first, {"https://cam.example/a.jpg"})
        self.assertEqual(second, first)
        self.assertEqual(fetch.call_count, 1)
        # A camera that gave nothing is not asked again straight away either.
        app.camera_live.clear()
        with patch("app.camera_picture", return_value=None) as dead:
            self.assertEqual(app.camera_live_links(["https://cam.example/b.jpg"]), set())
            self.assertEqual(app.camera_live_links(["https://cam.example/b.jpg"]), set())
        self.assertEqual(dead.call_count, 1)

    def test_the_globe_shows_the_camera_picture_it_was_given(self):
        script = (app.APP_DIR / "web" / "globe.js").read_text(encoding="utf-8")
        self.assertIn("showCameraStream", script)
        # The frame is an element of the viewer page, not one built per call.
        page = (app.APP_DIR / "web" / "globe.html").read_text(encoding="utf-8")
        self.assertIn("globe-camera-image", page)
        # The marker carries its own item, so a tap finds the stream.
        self.assertIn("projectedPins", script)
        # The picture is asked to this hub, not to the camera's own address: on
        # iPad an OSM link is usually a page, and an http:// frame is blocked.
        self.assertIn("/api/camera?url=", script)
        self.assertNotIn('image.src = `${camera.stream}', script)
        page = (app.APP_DIR / "web" / "globe.css").read_text(encoding="utf-8")
        self.assertIn(".globe-camera-image", page)

    def test_a_camera_is_asked_again_and_says_whether_the_frame_is_new(self):
        link = "https://cam.example/frame.jpg"
        body = b"\xff\xd8\xff" + b"0" * 8000
        app.camera_watch.clear()
        with patch("app._camera_public_host", return_value=True), \
                patch("app._camera_picture",
                      return_value=(body, "image/jpeg", "https://cam.example/frame.jpg")):
            first = app.camera_probe(link)
        self.assertTrue(first["changed"])
        self.assertEqual(first["body"], body)
        # The same bytes are not a new frame, and the camera can say so itself
        # with a 304 without sending the picture at all.
        with patch("app._camera_public_host", return_value=True):
            app.camera_watch[link]["at"] = 0
            with patch("app._camera_revalidate",
                       return_value=(b"", "", "\"etag\"", None, True)):
                self.assertFalse(app.camera_probe(link)["changed"])
            app.camera_watch[link]["at"] = 0
            with patch("app._camera_revalidate",
                       return_value=(body, "image/jpeg", "\"etag\"", None, False)):
                self.assertFalse(app.camera_probe(link)["changed"])
            app.camera_watch[link]["at"] = 0
            newer = body + b"1"
            with patch("app._camera_revalidate",
                       return_value=(newer, "image/jpeg", "\"etag2\"", None, False)):
                changed = app.camera_probe(link)
        self.assertTrue(changed["changed"])
        self.assertEqual(changed["body"], newer)

    def test_the_probe_answers_json_and_says_when_the_camera_is_a_stream(self):
        body = b"\xff\xd8\xff" + b"0" * 8000
        record = {"body": body, "kind": "image/jpeg", "at": time.time(),
                  "changed": True}
        with patch("app.camera_probe", return_value=record), \
                patch("app.camera_is_live_stream", return_value=True):
            with urlopen(
                f"{self.base_url}/api/camera?url=https://cam.example/cam.jpg&probe=1"
            ) as response:
                payload = json.loads(response.read().decode("utf-8"))
        self.assertTrue(payload["changed"])
        self.assertTrue(payload["live"])
        self.assertEqual(payload["width"], 0)

    def test_the_viewer_polls_the_hub_and_watches_streams(self):
        script = (app.APP_DIR / "web" / "globe.js").read_text(encoding="utf-8")
        # A photo camera is asked more than once a second; the frame is only
        # downloaded when it changed, and swapped in without a flicker.
        self.assertIn("const CAMERA_POLL_MS", script)
        self.assertIn("&probe=1", script)
        self.assertIn("&stream=1", script)
        self.assertIn("function cameraStreamUrl", script)
        self.assertIn("swapFrame", script)
        # The old timer refreshed the same picture every 15 (or 60) seconds.
        self.assertNotIn("si aggiorna da sola ogni 15 secondi", script)
        self.assertNotIn("schedule(60000)", script)
        self.assertIn("setInterval(tick, CAMERA_POLL_MS)", script)

    def test_the_hub_finds_the_picture_inside_a_webcam_page(self):
        page = (
            b'<html><head><meta property="og:image" content="/frame/live.jpg">'
            b'</head><body><img src="/logo.png"></body></html>'
        )
        picture = b"\xff\xd8\xff" + b"0" * 8000
        asked = []

        def feed(request, *_args, **_kwargs):
            url = request.full_url
            asked.append(url)
            if url.endswith("/webcam.html"):
                return FakePictureResponse(page, "text/html; charset=utf-8")
            return FakePictureResponse(picture, "image/jpeg")

        app.camera_pictures.clear()
        with patch("app.urlopen", side_effect=feed), \
                patch("app._camera_public_host", return_value=True):
            found = app.camera_picture("https://cam.example/webcam.html")
        self.assertEqual(found, (picture, "image/jpeg"))
        self.assertIn("https://cam.example/frame/live.jpg", asked)
        # The banner around the frame must not pass for the camera.
        self.assertFalse(app._camera_frame_wanted(
            b"\x89PNG\r\n\x1a\n" + b"\x00" * 8 + (2000).to_bytes(4, "big")
            + (90).to_bytes(4, "big") + b"\x00" * 6000
        ))
        self.assertTrue(app._camera_frame_wanted(
            b"\x89PNG\r\n\x1a\n" + b"\x00" * 8 + (1280).to_bytes(4, "big")
            + (720).to_bytes(4, "big") + b"\x00" * 6000
        ))

    def test_the_hub_serves_the_camera_picture_and_refuses_local_addresses(self):
        picture = b"\xff\xd8\xff" + b"0" * 8000
        with patch(
            "app.urlopen",
            return_value=FakePictureResponse(picture, "image/jpeg"),
        ), patch("app._camera_public_host", return_value=True):
            with urlopen(
                f"{self.base_url}/api/camera?url=https://cam.example/cam.jpg"
            ) as response:
                self.assertEqual(response.headers["Content-Type"], "image/jpeg")
                self.assertEqual(response.read(), picture)
        # The hub must not become a door to this machine's own network.
        for address in (
            "http://127.0.0.1:8000/cam.jpg",
            "http://192.168.1.10/snapshot.jpg",
            "http://localhost/cam.jpg",
            "ftp://cam.example/cam.jpg",
        ):
            with self.assertRaises(ValueError, msg=address):
                app.camera_picture(address)

    def test_the_globe_draws_its_pins_on_a_canvas_not_in_the_style(self):
        page = (app.APP_DIR / "web" / "globe.html").read_text(encoding="utf-8")
        self.assertIn('id="globe-pins"', page)
        script = (app.APP_DIR / "web" / "globe.js").read_text(encoding="utf-8")
        # A style layer only exists once the style has loaded: on iPad Safari
        # that raced the load event and the globe stayed empty.
        self.assertNotIn("buildGlobeLayers", script)
        self.assertNotIn("queryRenderedFeatures", script)
        self.assertIn("function drawPins", script)
        self.assertIn("map.project([", script)
        self.assertIn('map.on("render", schedulePins)', script)

    def test_a_point_on_the_globe_answers_with_address_and_height(self):
        reverse = json.dumps({
            "display_name": "Piazza Duomo, Milano, Lombardia, Italia",
            "address": {"road": "Piazza del Duomo", "postcode": "20122",
                        "city": "Milano", "state": "Lombardia", "country": "Italia"},
            "type": "square", "osm_type": "way", "osm_id": 1234,
        })
        heights = json.dumps({"elevation": [122.0]})

        def feed(url, data=None, timeout=None):
            if "elevation" in url:
                return heights
            self.assertIn("nominatim", url)
            return reverse

        app.globe_cache.clear()
        with patch("app._globe_request", side_effect=feed):
            with urlopen(f"{self.base_url}/api/point?lat=45.4642&lon=9.19") as response:
                place = json.loads(response.read())
        self.assertIn("Piazza Duomo", place["address"])
        self.assertEqual(place["place"], "Milano")
        self.assertEqual(place["road"], "Piazza del Duomo")
        self.assertEqual(place["region"], "Lombardia")
        self.assertEqual(place["elevation"], 122.0)
        self.assertTrue(place["osm"].startswith("https://www.openstreetmap.org/"))
        # Coordinates outside the world are refused instead of sent on.
        with self.assertRaises(HTTPError) as raised:
            urlopen(f"{self.base_url}/api/point?lat=123&lon=9.19")
        self.assertEqual(raised.exception.code, 400)

    def test_a_point_is_still_answered_when_the_geocoder_is_down(self):
        app.globe_cache.clear()
        with patch("app._globe_request", side_effect=RuntimeError("HTTP 503")):
            place = app.globe_point(45.4642, 9.19)
        # The coordinates are the answer; only the address is missing.
        self.assertEqual(place["lat"], 45.4642)
        self.assertEqual(place["lon"], 9.19)
        self.assertEqual(place["address"], "")
        self.assertIsNone(place["elevation"])

    def test_the_aircraft_carry_their_heading_for_the_trail(self):
        items = app._globe_aircraft([
            {"lat": 45.4, "lon": 9.1, "flight": "ITA123", "hex": "abc123",
             "track": 271.5, "alt_baro": 30000, "gs": 420},
            {"lat": 45.5, "lon": 9.2, "flight": "NOHEAD", "hex": "def456"},
        ], "plane")
        self.assertEqual(items[0]["heading"], 271.5)
        self.assertNotIn("heading", items[1])
        # The speed in km/h goes with it: the globe draws the ground the plane
        # has just covered, so a trail is there before a second sighting.
        self.assertEqual(items[0]["speed"], round(420 * 1.852))
        self.assertNotIn("speed", items[1])

    def test_the_globe_does_not_click_a_pin_behind_the_horizon(self):
        script = (app.APP_DIR / "web" / "globe.js").read_text(encoding="utf-8")
        # The far side of the globe projects onto the same pixels as the near
        # one: without unprojecting the pixel, a pin on the other side of the
        # world was clickable at high zoom while only ocean was visible.
        self.assertIn("function projectVisible", script)
        self.assertIn("map.unproject(point)", script)
        self.assertIn("angularDistance(under.lat, under.lng, item.lat, item.lon)", script)
        self.assertNotIn("onGlobe", script)
        # The pins, the trails and the ruler all go through the same check.
        self.assertIn("projectVisible(item, width, height)", script)
        self.assertIn("projectVisible(from, width, height)", script)

    def test_the_planes_leave_a_fading_trail_like_gods_eye_view(self):
        script = (app.APP_DIR / "web" / "globe.js").read_text(encoding="utf-8")
        self.assertIn("planeTrails", script)
        self.assertIn("function trackPlanes", script)
        self.assertIn("function drawTrails", script)
        self.assertIn("trackPlanes(action, list)", script)
        # One sighting is enough to show the track: the tail behind the plane
        # is computed from its speed and heading, then replaced by the real
        # path as the sightings arrive.
        self.assertIn("function planTrailPoints", script)
        self.assertIn("function offsetBearing", script)
        self.assertIn("(last.heading + 180) % 360", script)
        # A session cache would hand the same positions back to the refresh,
        # and the trail would never grow.
        self.assertIn("loadLayer(action, { fresh: true })", script)

    def test_the_globe_names_the_places_over_the_satellite_image(self):
        script = (app.APP_DIR / "web" / "globe.js").read_text(encoding="utf-8")
        # Esri's imagery is a photograph with no writing on it: the names come
        # from the vector tiles of OpenStreetMap data.
        self.assertIn("tiles.openfreemap.org/planet", script)
        self.assertIn("tiles.openfreemap.org/fonts", script)
        # The cities are drawn beside the pins, on the canvas that already
        # works everywhere: as a style symbol layer they never appeared on some
        # devices, and the globe stayed nameless with no error to see.
        self.assertIn('map.querySourceFeatures("labels", { sourceLayer: "place" })', script)
        self.assertIn("function drawPlaceNames", script)
        self.assertIn("drawPlaceNames(context, width, height)", script)
        self.assertNotIn("globe-place-label", script)
        self.assertIn('"source-layer": "transportation_name"', script)
        self.assertIn("glyphs: LABEL_GLYPHS", script)
        # The rain must not cover the labels that are still style layers.
        self.assertIn("map.moveLayer(layer)", script)

    def test_a_camera_opens_in_the_middle_with_its_own_menu(self):
        page = (app.APP_DIR / "web" / "globe.html").read_text(encoding="utf-8")
        # The picture lives in a viewer of its own, not in the side panel.
        self.assertIn('id="globe-viewer"', page)
        self.assertIn('id="viewer-image"', page)
        self.assertIn('id="viewer-close"', page)
        self.assertIn('id="viewer-prev"', page)
        self.assertIn('id="viewer-next"', page)
        self.assertIn('id="viewer-refresh"', page)
        self.assertIn('id="viewer-link"', page)
        self.assertIn("role=\"toolbar\"", page)
        css = (app.APP_DIR / "web" / "globe.css").read_text(encoding="utf-8")
        self.assertIn(".globe-viewer {", css)
        self.assertIn(".globe-viewer-stage .globe-camera-image", css)
        script = (app.APP_DIR / "web" / "globe.js").read_text(encoding="utf-8")
        # It is no longer built inside the panel body, and the menu walks the
        # list of the layer without going back to it.
        self.assertIn("els.viewer.hidden = false", script)
        self.assertIn("function cameraList", script)
        self.assertIn("function stepCamera", script)
        self.assertNotIn("els.panelBody.append(back, frame, note)", script)

    def test_the_ruler_marks_many_points_and_is_built_for_a_finger(self):
        page = (app.APP_DIR / "web" / "globe.html").read_text(encoding="utf-8")
        self.assertIn('id="measure-bar"', page)
        self.assertIn('id="measure-total"', page)
        self.assertIn('id="measure-undo"', page)
        self.assertIn('id="measure-clear"', page)
        script = (app.APP_DIR / "web" / "globe.js").read_text(encoding="utf-8")
        # A tool of its own in the rail, not a corner of another panel.
        self.assertIn('action: "measure"', script)
        self.assertIn("function startMeasure", script)
        self.assertIn("function addMeasurePoint", script)
        self.assertIn("measurePoints.push", script)
        self.assertIn("function removeLastMeasurePoint", script)
        self.assertIn("function measureTotalKm", script)
        # Every tap adds a point, and a tap near a marker measures the marker:
        # a finger is wider than a pen, so the radius grows while measuring.
        self.assertIn("nearestPin(event.point, measureActive ? 34 : 22)", script)
        self.assertIn("function drawMeasure", script)
        # The camera steps back until the whole path is in view, both ends
        # included, with room for the panel that covers the right side.
        self.assertIn("function fitMeasure", script)
        # fitBounds returns no camera on the globe once the panel leaves little
        # room; the ruler computes the camera instead of reading its centre.
        self.assertIn("globeCamera(measurePoints", script)
        self.assertNotIn("map.fitBounds", script)
        css = (app.APP_DIR / "web" / "globe.css").read_text(encoding="utf-8")
        self.assertIn(".globe-measure-bar {", css)
        self.assertIn("min-height: 44px", css)

    def test_several_layers_can_be_on_at_once_or_none(self):
        script = (app.APP_DIR / "web" / "globe.js").read_text(encoding="utf-8")
        # The rows of the rail are switches over a list, not a single choice.
        self.assertIn("let enabledActions = [", script)
        self.assertIn("enabledActions.includes(button.dataset.action)", script)
        self.assertIn("enabledActions = [...enabledActions, action]", script)
        self.assertIn("enabledActions = enabledActions.filter((entry) => entry !== action)", script)
        # Each layer keeps its own request token and its own refresh timer, or
        # the second answer would look stale and be thrown away.
        self.assertIn("const loadTokens = new Map()", script)
        self.assertIn("const refreshTimers = new Map()", script)
        # The panel lists every layer that is on, and says when none is.
        self.assertIn("function renderLayersPanel", script)
        self.assertIn("Nessun livello acceso", script)
        self.assertIn("actions: enabledActions", script)
        page = (app.APP_DIR / "web" / "globe.html").read_text(encoding="utf-8")
        self.assertIn("Un tocco accende o spegne un livello", page)

    def test_the_radar_player_is_clear_of_the_panel_and_the_thumb(self):
        css = (app.APP_DIR / "web" / "globe.css").read_text(encoding="utf-8")
        bar = re.search(r"\.globe-radar-bar \{[^}]*\}", css)
        self.assertIsNotNone(bar)
        bar_css = bar.group(0)
        # It used to start where the position button sits and run under the
        # panel, with the time and the end of the slider hidden.
        self.assertIn("left: 64px", bar_css)
        self.assertIn("min-height: 44px", css)
        script = (app.APP_DIR / "web" / "globe.js").read_text(encoding="utf-8")
        self.assertIn("els.radarBar.style.right", script)
        # The radar has no rows: the panel explains what the picture means
        # instead of claiming the layer is unavailable.
        self.assertIn("le macchie azzurre e gialle sono la pioggia", script)
        self.assertIn('action === "radar" ? layer.label', script)

    def test_city_names_win_over_region_names(self):
        script = (app.APP_DIR / "web" / "globe.js").read_text(encoding="utf-8")
        # Cities are shown at every zoom; regions and towns only once the map is
        # close enough to have room, otherwise they crowded the cities out.
        self.assertIn('city: { priority: 1, minZoom: 1', script)
        self.assertIn('state: { priority: 4, minZoom: 4.2', script)
        self.assertIn('town: { priority: 2, minZoom: 5', script)
        self.assertIn('village: { priority: 5, minZoom: 7.5', script)
        self.assertIn("priority: style.priority - capital * 0.5", script)

    def test_a_name_is_dropped_when_it_would_sit_on_another(self):
        script = (app.APP_DIR / "web" / "globe.js").read_text(encoding="utf-8")
        # The collision pass is ours now: without it every town in the view
        # would be written over its neighbour.
        self.assertIn("const clash = boxes.some", script)
        self.assertIn("list.sort((a, b) => (a.priority - b.priority)", script)
        self.assertIn("context.strokeText(place.name, point.x, point.y)", script)

    def test_the_inspected_point_is_ringed_and_your_position_is_marked(self):
        page = (app.APP_DIR / "web" / "globe.html").read_text(encoding="utf-8")
        self.assertIn('id="globe-locate"', page)
        self.assertIn('aria-label="Mostra la mia posizione"', page)
        script = (app.APP_DIR / "web" / "globe.js").read_text(encoding="utf-8")
        # The place whose panel is open is drawn with its own ring, in a colour
        # no layer uses, so it is not one more identical marker.
        self.assertIn("function drawSelected", script)
        self.assertIn("cssVar(\"--globe-selected\"", script)
        self.assertIn("function drawHere", script)
        self.assertIn("cssVar(\"--globe-here\"", script)
        self.assertIn("let myPosition = null", script)
        self.assertIn("els.locate.addEventListener(\"click\", showMyPosition)", script)
        # Typing a city moves the query, not the person: the dot stays, so the
        # only assignment to null is the declaration itself.
        self.assertEqual(1, script.count("myPosition = null"))
        css = (app.APP_DIR / "web" / "globe.css").read_text(encoding="utf-8")
        self.assertIn("--globe-selected:", css)
        self.assertIn("--globe-here:", css)
        locate = re.search(r"\.globe-locate \{[^}]*\}", css)
        self.assertIsNotNone(locate)
        self.assertIn("width: 44px", locate.group(0))
        self.assertIn("height: 44px", locate.group(0))

    def test_the_markers_never_cover_the_panel(self):
        css = (app.APP_DIR / "web" / "globe.css").read_text(encoding="utf-8")
        pins = re.search(r"\.globe-pins \{[^}]*\}", css)
        panel = re.search(r"\.globe-panel \{[^}]*\}", css)
        self.assertIsNotNone(pins)
        self.assertIsNotNone(panel)
        pin_z = int(re.search(r"z-index: (\d+)", pins.group(0)).group(1))
        panel_z = int(re.search(r"z-index: (\d+)", panel.group(0)).group(1))
        # The canvas covers the whole stage: the panel has to sit above it, or
        # the markers of the layer are drawn on top of its text.
        self.assertGreater(panel_z, pin_z)

    def test_the_globe_has_a_point_inspector_and_a_ruler(self):
        script = (app.APP_DIR / "web" / "globe.js").read_text(encoding="utf-8")
        self.assertIn("function inspectPoint", script)
        self.assertIn("/api/point?lat=", script)
        self.assertIn("function startMeasure", script)
        self.assertIn("function drawMeasure", script)
        self.assertIn("compassPoint", script)
        self.assertIn("function formatDms", script)
        page = (app.APP_DIR / "web" / "globe.css").read_text(encoding="utf-8")
        self.assertIn(".globe-facts", page)
        self.assertIn(".globe-actions", page)

    def test_the_camera_race_stops_at_its_deadline(self):
        def stalled(url, data=None, timeout=None):
            time.sleep(3)
            raise RuntimeError("Il servizio non risponde.")

        with patch("app._globe_request", side_effect=stalled):
            started = time.monotonic()
            with self.assertRaises(RuntimeError):
                app._overpass_race("query", timeout=0.4)
        self.assertLess(time.monotonic() - started, 2.0)

    def test_the_globe_endpoint_rejects_an_unknown_layer(self):
        with self.assertRaises(HTTPError) as raised:
            urlopen(f"{self.base_url}/api/globe?action=boh")
        self.assertEqual(raised.exception.code, 400)

    def test_the_globe_is_its_own_page_with_the_native_assets(self):
        for path, content_type in (
            ("/globe", "text/html"),
            ("/globe.js", "text/javascript"),
            ("/globe.css", "text/css"),
            ("/maplibre-gl.js", "text/javascript"),
            ("/maplibre-gl.css", "text/css"),
            ("/satellite.js", "text/javascript"),
        ):
            with self.subTest(path=path), urlopen(f"{self.base_url}{path}") as response:
                self.assertEqual(response.status, 200)
                self.assertIn(content_type, response.headers["Content-Type"])
                self.assertTrue(response.read())
        with urlopen(f"{self.base_url}/globe") as response:
            page = response.read().decode("utf-8")
            policy = response.headers.get("Content-Security-Policy")
        self.assertIn('id="globe-map"', page)
        self.assertIn("/globe.js", page)
        self.assertIn("/maplibre-gl.js", page)
        self.assertIn("frame-src https://embed.windy.com", policy)
        # MapLibre parses the vector tiles (and so the place names) in a blob
        # worker: without worker-src blob: the policy kills it and the globe
        # keeps only the satellite raster.
        self.assertIn("worker-src 'self' blob:", policy)
        self.assertIn("child-src 'self' blob:", policy)
        # The CSP forbids inline scripts, so the theme boot is a real file
        # loaded before the first paint instead of a <script> block.
        self.assertNotIn("var skins", page)
        self.assertIn('<script src="/theme-boot.js"></script>', page)

    def test_the_hub_opens_the_globe_page_instead_of_its_own_panel(self):
        with urlopen(f"{self.base_url}/hub") as response:
            page = response.read().decode("utf-8")
        self.assertIn('href="/globe"', page)
        self.assertNotIn('id="world-map"', page)
        self.assertNotIn('id="world-layers"', page)
        self.assertNotIn("/maplibre-gl.js", page)
        self.assertNotIn('id="godseye-url"', page)

    def test_the_globe_builds_its_layers_after_the_style_loads(self):
        script = (app.APP_DIR / "web" / "globe.js").read_text(encoding="utf-8")
        self.assertIn('map.on("load"', script)
        self.assertIn("maxZoom: IMAGERY_MAX_ZOOM", script)
        self.assertIn("maxzoom: IMAGERY_MAX_ZOOM", script)
        self.assertNotIn("maxzoom: 6", script)
        self.assertIn("stopSatellites()", script)

    def test_hub_address_accepts_a_bare_ip(self):
        saved = self.request_json(
            "/api/hub", {"gods_eye_url": "192.168.1.50:4173"}
        )
        self.assertEqual(saved["gods_eye_url"], "http://192.168.1.50:4173")
        with urlopen(f"{self.base_url}/api/hub") as response:
            stored = json.loads(response.read())
        self.assertEqual(stored["gods_eye_url"], "http://192.168.1.50:4173")

    def test_saving_the_audio_stream_keeps_the_globe_address(self):
        self.request_json("/api/hub", {"gods_eye_url": "192.168.1.50:4173"})
        self.request_json(
            "/api/hub",
            {
                "stream_url": "https://ice.example/radio.mp3",
                "stream_name": "Radio di casa",
            },
        )
        with urlopen(f"{self.base_url}/api/hub") as response:
            stored = json.loads(response.read())
        self.assertEqual(stored["gods_eye_url"], "http://192.168.1.50:4173")

    def test_hub_address_rejects_a_foreign_scheme(self):
        with self.assertRaises(HTTPError) as raised:
            self.request_json("/api/hub", {"gods_eye_url": "javascript:alert(1)"})
        self.assertEqual(raised.exception.code, 400)
        payload = json.loads(raised.exception.read())
        self.assertIn("God's Eye View", payload["error"])

    def test_reminder_endpoint_saves_the_deadline(self):
        payload = self.request_json(
            "/api/reminders", {"text": "Riunione con cliente domani alle 10"}
        )
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["label"], "domani alle 10:00")
        self.assertEqual(payload["item"]["title"], "Riunione con cliente")
        self.assertTrue(payload["item"]["starts_at"].endswith("10:00"))
        with app.config_lock:
            titles = [item["title"] for item in app.planner["tasks"]]
        self.assertIn("Riunione con cliente", titles)

    def test_reminder_endpoint_needs_a_deadline(self):
        with self.assertRaises(HTTPError) as raised:
            self.request_json("/api/reminders", {"text": "Compito di storia"})
        payload = json.loads(raised.exception.read())
        self.assertEqual(raised.exception.code, 400)
        self.assertIn("Indica quando", payload["error"])

    def test_chat_rejects_an_unknown_mode(self):
        with app.config_lock:
            app.config["api_key"] = "test-key"
        with self.assertRaises(HTTPError) as raised:
            self.request_json(
                "/api/chat",
                {"messages": [{"role": "user", "content": "ciao"}], "mode": "hacker"},
            )
        self.assertEqual(raised.exception.code, 400)

    def test_weather_endpoint_is_disabled_by_default(self):
        with urlopen(f"{self.base_url}/api/weather") as response:
            self.assertEqual(response.status, 200)
            payload = json.loads(response.read())
        self.assertEqual(payload, {"configured": False})

    def test_weather_endpoint_returns_the_city_forecast(self):
        with app.config_lock:
            app.config["weather_enabled"] = True
            app.config["weather_city"] = "Roma"
        fake = {
            "city": "Roma",
            "country": "IT",
            "temperature": 18,
            "minimum": 11,
            "maximum": 20,
            "description": "sereno",
            "updated_at": "2026-11-06T07:00:00+00:00",
        }
        with patch("app.fetch_weather", return_value=fake):
            with urlopen(f"{self.base_url}/api/weather") as response:
                payload = json.loads(response.read())
        self.assertTrue(payload["configured"])
        self.assertEqual(payload["temperature"], 18)
        self.assertEqual(payload["city"], "Roma")

    def test_weather_failure_is_reported_without_crashing(self):
        with app.config_lock:
            app.config["weather_enabled"] = True
            app.config["weather_city"] = "Roma"
        with patch(
            "app.fetch_weather", side_effect=RuntimeError("servizio non raggiungibile")
        ):
            with self.assertRaises(HTTPError) as raised:
                urlopen(f"{self.base_url}/api/weather")
        self.assertEqual(raised.exception.code, 503)

    def test_weather_network_failure_tells_the_sidebar_why(self):
        with app.config_lock:
            app.config["weather_enabled"] = True
            app.config["weather_city"] = "Roma"
        with patch(
            "app.fetch_weather",
            side_effect=RuntimeError("Impossibile raggiungere il servizio meteo."),
        ):
            with self.assertRaises(HTTPError) as raised:
                urlopen(f"{self.base_url}/api/weather")
            payload = json.loads(raised.exception.read())
        self.assertEqual(raised.exception.code, 503)
        self.assertEqual(
            payload["error"], "Impossibile raggiungere il servizio meteo."
        )

    def test_weather_reports_the_service_status(self):
        error = HTTPError(
            "https://example.com", 403, "Forbidden", {}, io.BytesIO(b"")
        )
        with patch("app.urlopen", side_effect=error) as fake:
            with self.assertRaises(RuntimeError) as raised:
                app._weather_json("https://example.com", {"name": "Roma"})
        self.assertEqual(fake.call_count, 1)
        self.assertIn("HTTP 403", str(raised.exception))

    def test_weather_retries_a_busy_service_once(self):
        error = HTTPError(
            "https://example.com", 429, "Too Many Requests", {}, io.BytesIO(b"")
        )
        with patch("app.urlopen", side_effect=error) as fake, patch("app.time.sleep"):
            with self.assertRaises(RuntimeError) as raised:
                app._weather_json("https://example.com", {"name": "Roma"})
        self.assertEqual(fake.call_count, 2)
        self.assertIn("sovraccarico", str(raised.exception))
        self.assertIn("HTTP 429", str(raised.exception))

    def test_weather_reports_an_unknown_city_to_the_sidebar(self):
        with app.config_lock:
            app.config["weather_enabled"] = True
            app.config["weather_city"] = "Roma, Lazio"
        with patch(
            "app.fetch_weather",
            side_effect=RuntimeError("Città non trovata: Roma, Lazio."),
        ):
            with self.assertRaises(HTTPError) as raised:
                urlopen(f"{self.base_url}/api/weather")
            payload = json.loads(raised.exception.read())
        self.assertEqual(raised.exception.code, 503)
        self.assertEqual(payload["error"], "Città non trovata: Roma, Lazio.")

    def test_fetch_weather_uses_the_backup_service_when_open_meteo_refuses(self):
        now = app._local_now(app.WEATHER_TIMEZONE)
        morning = now.replace(hour=10, minute=0, second=0, microsecond=0).isoformat()
        afternoon = now.replace(hour=12, minute=0, second=0, microsecond=0).isoformat()

        def fake(url, parameters):
            if url == app.WEATHER_GEOCODE_URL:
                raise RuntimeError("Il servizio meteo ha rifiutato la richiesta (HTTP 429).")
            if url == app.WEATHER_BACKUP_GEOCODE_URL:
                return [{
                    "lat": "39.23054", "lon": "9.11917",
                    "name": "Cagliari", "country_code": "it",
                }]
            if url == app.WEATHER_FORECAST_URL:
                raise RuntimeError("Il servizio meteo ha rifiutato la richiesta (HTTP 429).")
            if url == app.WEATHER_BACKUP_FORECAST_URL:
                return {"properties": {"timeseries": [
                    {
                        "time": morning,
                        "data": {
                            "instant": {"details": {"air_temperature": 21.4}},
                            "next_1_hours": {"summary": {"symbol_code": "cloudy_day"}},
                        },
                    },
                    {
                        "time": afternoon,
                        "data": {"instant": {"details": {"air_temperature": 26.6}}},
                    },
                ]}}
            raise AssertionError(url)

        with app.weather_cache_lock:
            app.weather_cache.update({"city": None, "fetched_at": 0, "data": None})
        with patch("app._weather_json", side_effect=fake):
            weather = app.fetch_weather("Cagliari")
        self.assertEqual(weather["city"], "Cagliari")
        self.assertEqual(weather["country"], "IT")
        self.assertEqual(weather["temperature"], 21)
        self.assertEqual(weather["minimum"], 21)
        self.assertEqual(weather["maximum"], 27)
        self.assertEqual(weather["description"], "nuvoloso")

    def test_fetch_weather_ignores_the_region_after_the_comma(self):
        def fake_json(url, parameters):
            if "latitude" in parameters:
                return {
                    "current": {"temperature_2m": 18.4, "weather_code": 0},
                    "daily": {"temperature_2m_min": [11], "temperature_2m_max": [20]},
                }
            if parameters["name"] != "Roma":
                return {"results": []}
            return {"results": [{
                "name": "Roma", "country_code": "IT",
                "latitude": 41.9, "longitude": 12.5,
            }]}

        with app.weather_cache_lock:
            app.weather_cache.update({"city": None, "fetched_at": 0, "data": None})
        with patch("app._weather_json", side_effect=fake_json):
            weather = app.fetch_weather("Roma, Lazio")
        self.assertEqual(weather["city"], "Roma")
        self.assertEqual(weather["temperature"], 18)

    def run_chat(
        self, messages, approve=True, expect_failure=False, stream=False,
        extra_payload=None,
    ):
        payload = {"messages": messages}
        if stream:
            payload["stream"] = True
        if extra_payload:
            payload.update(extra_payload)
        response = self.request_json("/api/chat", payload)
        job_id = response["job_id"]
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            with urlopen(f"{self.base_url}/api/jobs/{job_id}") as job_response:
                job = json.loads(job_response.read())
            if job["status"] == "awaiting_approval":
                action = job["action"]
                approval = Request(
                    f"{self.base_url}/api/jobs/{job_id}/approval",
                    data=json.dumps({
                        "action_id": action["id"],
                        "approved": approve,
                    }).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urlopen(approval):
                    pass
            elif job["status"] == "complete":
                return job
            elif job["status"] == "failed":
                if expect_failure:
                    return job
                self.fail(job.get("error", "Attività fallita"))
            time.sleep(0.01)
        self.fail("Timeout in attesa del completamento dell'attività")

    def test_serves_the_kiosk_hub_page(self):
        assets = {}
        for path, content_type in (
            ("/hub", "text/html"),
            ("/hub.js", "text/javascript"),
            ("/hub.css", "text/css"),
        ):
            with self.subTest(path=path), urlopen(f"{self.base_url}{path}") as response:
                self.assertEqual(response.status, 200)
                self.assertIn(content_type, response.headers["Content-Type"])
                assets[path] = response.read().decode("utf-8")
                self.assertTrue(assets[path])
                if path == "/hub":
                    policy = response.headers.get("Content-Security-Policy", "")
                    self.assertIn("media-src 'self' https: http: blob:", policy)
                    self.assertIn("img-src 'self' data: https:", policy)
                    self.assertIn("frame-src https://embed.windy.com", policy)
                    self.assertIn(app.gods_eye_frame_origin(), policy)
        self.assertIn('id="ptt"', assets["/hub"])
        self.assertIn('id="stop-button"', assets["/hub"])
        self.assertIn("function interrupt", assets["/hub.js"])
        self.assertIn("AbortController", assets["/hub.js"])
        self.assertIn(".hub-stop", assets["/hub.css"])
        self.assertIn('id="rail-left"', assets["/hub"])
        self.assertIn('id="rail-right"', assets["/hub"])
        self.assertIn('id="widget-list"', assets["/hub"])
        self.assertIn("/hub.js", assets["/hub"])
        self.assertIn("/hub.css", assets["/hub"])
        self.assertIn("function mountWidget", assets["/hub.js"])
        self.assertIn("function startRecording", assets["/hub.js"])
        self.assertIn("/api/transcribe", assets["/hub.js"])
        self.assertIn("/api/jobs/", assets["/hub.js"])
        self.assertIn("localStorage", assets["/hub.js"])
        self.assertIn("wakeLock", assets["/hub.js"])
        self.assertIn(".ptt", assets["/hub.css"])
        self.assertIn("grid-template-columns", assets["/hub.css"])
        self.assertIn("/style.css", assets["/hub"])
        self.assertIn('id="theme-select"', assets["/hub"])
        self.assertIn('<script src="/theme-boot.js"></script>', assets["/hub"])
        self.assertNotIn("var skins", assets["/hub"])
        self.assertIn('id="world-button"', assets["/hub"])
        self.assertIn('href="/globe"', assets["/hub"])
        self.assertIn("function renderWorldView", assets["/hub.js"])
        self.assertIn("function mountGlobe", assets["/hub.js"])
        self.assertIn("gev:view", assets["/hub.js"])
        self.assertIn(".world-open", assets["/hub.css"])
        self.assertIn(".world-globe-frame", assets["/hub.css"])
        self.assertIn(".world-images", assets["/hub.css"])
        self.assertIn(".world-frame", assets["/hub.css"])
        self.assertIn("function applyTheme", assets["/hub.js"])
        self.assertIn("nokkTheme", assets["/hub.js"])
        self.assertIn("var(--accent)", assets["/hub.css"])
        self.assertIn('id="rotate-button"', assets["/hub"])
        self.assertIn("function applyRotation", assets["/hub.js"])
        self.assertIn("nokk-hub-rotation", assets["/hub.js"])
        self.assertIn("function storedRotation", assets["/hub.js"])
        self.assertIn("function effectiveViewport", assets["/hub.js"])
        self.assertIn("function updateHubLayout", assets["/hub.js"])
        self.assertIn("LAYOUT_COMPACT_MAX_HEIGHT", assets["/hub.js"])
        self.assertIn("dataset.hubLayout", assets["/hub.js"])
        self.assertIn('html[data-hub-layout="compact"] .hub-grid', assets["/hub.css"])
        self.assertIn('html[data-hub-layout="compact"] .ptt', assets["/hub.css"])
        self.assertIn('html[data-rotation="90"] body', assets["/hub.css"])
        self.assertIn("rotate(180deg)", assets["/hub.css"])
        self.assertIn("rotate(-90deg)", assets["/hub.css"])
        self.assertIn(":root[data-theme=\"dark\"]", assets["/hub.css"])
        self.assertNotIn("--page:", assets["/hub.css"])

    def test_serves_page_and_static_assets(self):
        assets = {}
        for path, content_type in (
            ("/", "text/html"),
            ("/app.js", "text/javascript"),
            ("/style.css", "text/css"),
        ):
            with self.subTest(path=path), urlopen(f"{self.base_url}{path}") as response:
                self.assertIn(content_type, response.headers["Content-Type"])
                assets[path] = response.read().decode("utf-8")
                self.assertTrue(assets[path])
        self.assertIn("height: 100dvh", assets["/style.css"])
        self.assertIn("overflow: hidden", assets["/style.css"])
        self.assertIn("overflow-y: auto", assets["/style.css"])
        self.assertIn("conversation.scrollTo", assets["/app.js"])
        self.assertIn("function renderMarkdown", assets["/app.js"])
        self.assertIn("function startRecognition", assets["/app.js"])
        self.assertIn("Math.min(300 * (2 ** wakeRetryCount), 2000)", assets["/app.js"])
        self.assertIn("Riattivo l’ascolto tra", assets["/app.js"])
        self.assertIn("function speakText", assets["/app.js"])
        self.assertIn("createTextNode", assets["/app.js"])
        self.assertIn("function resizeComposer", assets["/app.js"])
        self.assertIn('id="theme-toggle"', assets["/"])
        self.assertIn('id="file-input"', assets["/"])
        self.assertIn('id="attachment-list"', assets["/"])
        self.assertIn('data-theme="dark"', assets["/"])
        self.assertIn('class="settings-tabs"', assets["/"])
        self.assertIn('id="settings-panel-connection"', assets["/"])
        self.assertIn("function activateSettingsTab", assets["/app.js"])
        self.assertIn('id="wake-toggle"', assets["/"])
        self.assertIn('id="mic-toggle"', assets["/"])
        self.assertIn('id="mute-toggle"', assets["/"])
        self.assertIn("function setAiMuted", assets["/app.js"])
        self.assertIn("nokk-ai-muted", assets["/app.js"])
        self.assertIn("aiMuted", assets["/app.js"])
        self.assertIn(".voice-button.voice-muted", assets["/style.css"])
        self.assertIn("function renderWorkflows", assets["/app.js"])
        self.assertIn('id="workflow-panel"', assets["/"])
        self.assertIn('id="launcher-open"', assets["/"])
        self.assertIn('id="launcher-overlay"', assets["/"])
        self.assertIn('data-open-app="calendar"', assets["/"])
        self.assertIn('data-open-app="tasks"', assets["/"])
        self.assertIn("Ctrl K", assets["/"])
        self.assertIn("app-window", assets["/app.js"])
        self.assertIn("function renderFunctionsWindow", assets["/app.js"])
        self.assertIn("function renderCalendarApp", assets["/app.js"])
        self.assertIn("function renderTasksApp", assets["/app.js"])
        self.assertNotIn("input.style.height", assets["/app.js"])

    def test_workflows_can_be_created_edited_deleted_and_reloaded(self):
        created = self.request_json("/api/workflows", {
            "action": "save",
            "name": "Riassunto riunione",
            "prompt": "Riassumi le note e indica le decisioni.",
        })["workflows"]
        self.assertEqual(len(created), 1)
        workflow_id = created[0]["id"]
        self.assertRegex(workflow_id, r"^[a-f0-9]{32}$")
        self.assertEqual(json.loads(app.WORKFLOWS_FILE.read_text(encoding="utf-8")), created)

        updated = self.request_json("/api/workflows", {
            "action": "save",
            "id": workflow_id,
            "name": "Verbale riunione",
            "prompt": "Estrai decisioni e attività.",
        })["workflows"]
        self.assertEqual(updated, [{
            "id": workflow_id,
            "name": "Verbale riunione",
            "prompt": "Estrai decisioni e attività.",
            "schedule_enabled": False,
            "schedule_time": "07:00",
            "schedule_days": [],
            "parameters": [],
            "last_run": None,
            "last_status": None,
            "last_result": None,
        }])
        self.assertEqual(app.load_workflows_file(), updated)

        deleted = self.request_json("/api/workflows", {
            "action": "delete",
            "id": workflow_id,
        })["workflows"]
        self.assertEqual(deleted, [])
        if os.name != "nt":
            self.assertEqual(app.WORKFLOWS_FILE.stat().st_mode & 0o777, 0o600)

    def test_workflow_schedule_is_saved_and_returned(self):
        created = self.request_json("/api/workflows", {
            "action": "save",
            "name": "Controllo mattutino",
            "prompt": "Controlla le attività di oggi.",
            "schedule_enabled": True,
            "schedule_time": "07:30",
            "schedule_days": [0, 2, 4],
        })["workflows"]
        workflow = created[0]
        self.assertTrue(workflow["schedule_enabled"])
        self.assertEqual(workflow["schedule_time"], "07:30")
        self.assertEqual(workflow["schedule_days"], [0, 2, 4])
        with urlopen(f"{self.base_url}/api/workflows") as response:
            listed = json.loads(response.read())["workflows"]
        self.assertEqual(listed, created)

        updated = self.request_json("/api/workflows", {
            "action": "save",
            "id": workflow["id"],
            "name": "Controllo serale",
            "prompt": "Controlla le attività di domani.",
            "schedule_enabled": False,
            "schedule_time": "20:00",
            "schedule_days": [5],
        })["workflows"][0]
        self.assertFalse(updated["schedule_enabled"])
        self.assertEqual(updated["schedule_time"], "20:00")
        self.assertEqual(updated["schedule_days"], [5])

    def test_workflow_validation_rejects_empty_or_oversized_content(self):
        with self.assertRaises(ValueError):
            app.validate_workflows([{
                "id": "a" * 32,
                "name": "Procedura",
                "prompt": " ",
            }])
        with self.assertRaises(ValueError):
            app.validate_workflows([{
                "id": "a" * 32,
                "name": "Procedura",
                "prompt": "x" * (app.MAX_WORKFLOW_PROMPT_LENGTH + 1),
            }])

    def test_ai_app_tools_read_and_manage_local_sections(self):
        task = app.execute_app_tool("manage_planner_item", {
            "section": "tasks",
            "action": "create",
            "title": "Preparare la demo",
            "due_date": "2026-11-03",
        })["item"]
        self.assertEqual(task["title"], "Preparare la demo")
        self.assertFalse(task["completed"])

        updated_task = app.execute_app_tool("manage_planner_item", {
            "section": "tasks",
            "action": "update",
            "id": task["id"],
            "completed": True,
        })["item"]
        self.assertTrue(updated_task["completed"])

        event = app.execute_app_tool("manage_planner_item", {
            "section": "calendar",
            "action": "create",
            "title": "Riunione",
            "starts_at": "2026-11-03T14:30",
        })["item"]
        self.assertEqual(event["description"], "")
        self.assertEqual(
            app.execute_app_tool("get_app_data", {"section": "calendar"})["events"],
            [event],
        )

        workflow = app.execute_app_tool("manage_workflow", {
            "action": "create",
            "name": "Sintesi",
            "prompt": "Riassumi i punti principali.",
        })["workflow"]
        self.assertEqual(
            app.execute_app_tool("get_app_data", {"section": "workflows"})[
                "workflows"
            ],
            [workflow],
        )
        self.assertIn("operating_system", app.execute_app_tool(
            "get_app_data", {"section": "system"},
        ))
        settings = app.execute_app_tool("get_app_data", {"section": "settings"})
        self.assertNotIn("api_key", settings)
        self.assertNotIn("system_prompt", settings)

    def test_planner_mutations_require_an_explicit_request(self):
        self.assertFalse(app.has_explicit_planner_intent("Esegui npm test"))
        self.assertFalse(
            app.has_explicit_planner_intent("Crea un file con i compiti")
        )
        self.assertFalse(app.has_explicit_planner_intent("Che compiti ho?"))
        self.assertTrue(app.has_explicit_planner_intent("Crea una task"))
        self.assertTrue(
            app.has_explicit_planner_intent("Aggiungi una verifica domani")
        )
        self.assertTrue(
            app.has_explicit_planner_intent("Ricordami di comprare il pane")
        )
        self.assertTrue(app.has_app_code_intent(
            "non al calendario, intendo la versione di nokk tui"
        ))
        self.assertTrue(app.has_app_code_intent("controlla tutta la app, ci sono"))
        self.assertFalse(app.has_app_code_intent("Aggiungi una verifica domani"))
        self.assertFalse(app.has_app_code_intent("Esegui npm test nel terminale"))
        self.assertTrue(app.has_ambiguous_topic_intent("autoaggiungiti nuovi temi"))
        self.assertFalse(app.has_ambiguous_topic_intent("Aggiungi una verifica domani"))
        with self.assertRaises(ValueError):
            app.execute_app_tool(
                "manage_planner_item",
                {
                    "section": "calendar",
                    "action": "create",
                    "title": "Evento casuale",
                    "starts_at": "2026-11-20T10:00",
                },
                user_text="Esegui npm test nel terminale",
            )
        with self.assertRaises(ValueError):
            app.execute_app_tool(
                "google_calendar",
                {"action": "delete", "event_id": "evento"},
                user_text="Sistema il bug nel progetto",
            )
        self.assertEqual(app.planner["events"], [])

    def test_chat_does_not_add_calendar_events_during_terminal_tasks(self):
        with app.config_lock:
            app.config.update({
                "provider": "openai",
                "model": "gpt-4o-mini",
                "api_key": "test-key-not-sent",
                "terminal_enabled": False,
                "approval_mode": "manual",
                "workspace": str(Path(app.__file__).resolve().parent),
                "system_prompt": "",
            })
        tool_response = {
            "choices": [{
                "message": {
                    "content": None,
                    "tool_calls": [{
                        "id": "call-random-event",
                        "type": "function",
                        "function": {
                            "name": "manage_planner_item",
                            "arguments": json.dumps({
                                "section": "calendar",
                                "action": "create",
                                "title": "Evento casuale",
                                "starts_at": "2026-11-20T10:00",
                            }),
                        },
                    }],
                },
            }],
        }
        responses = iter([
            FakeResponse(tool_response),
            FakeResponse({
                "choices": [{"message": {"content": "Comando eseguito."}}],
            }),
        ])
        with patch("app.urlopen", side_effect=lambda *_args, **_kwargs: next(responses)):
            job = self.run_chat([
                {"role": "user", "content": "Esegui npm test nel terminale"},
            ])
        self.assertEqual(app.planner["events"], [])
        self.assertEqual(job["tool_events"][0]["executed"], False)
        self.assertIn("manca una richiesta esplicita", job["tool_events"][0]["output"])

    def test_desktop_off_hides_tool_and_blocks_any_action(self):
        with app.config_lock:
            app.config.update({
                "provider": "openai",
                "model": "gpt-4o-mini",
                "api_key": "test-key-not-sent",
                "terminal_enabled": False,
                "approval_mode": "manual",
                "workspace": str(Path(app.__file__).resolve().parent),
                "system_prompt": "",
                "app_tools_enabled": True,
            })
        tool_response = {
            "choices": [{
                "message": {
                    "content": None,
                    "tool_calls": [{
                        "id": "call-desktop-off",
                        "type": "function",
                        "function": {
                            "name": "desktop_control",
                            "arguments": json.dumps({
                                "action": "open_app",
                                "app": "notepad",
                            }),
                        },
                    }],
                },
            }],
        }
        responses = iter([
            FakeResponse(tool_response),
            FakeResponse({
                "choices": [{"message": {
                    "content": "Il controllo del desktop è spento.",
                }}],
            }),
        ])
        payloads = []

        def fake_urlopen(request, *_args, **_kwargs):
            payloads.append(json.loads(request.data.decode("utf-8")))
            return next(responses)

        with patch("app.urlopen", side_effect=fake_urlopen), patch(
            "desktop_control.run_desktop_action"
        ) as runner, patch("app.record_habit"):
            job = self.run_chat(
                [{"role": "user", "content": "Apri Blocco note"}],
                extra_payload={"desktop_mode": "off"},
            )
        runner.assert_not_called()
        names = {
            tool["function"]["name"]
            for tool in payloads[0].get("tools", [])
        }
        self.assertNotIn("desktop_control", names)
        system = payloads[0]["messages"][0]["content"]
        self.assertIn("controllo del desktop è spento", system)
        self.assertEqual(job["status"], "complete")
        event = job["tool_events"][0]
        self.assertEqual(event["tool"], "desktop_control")
        self.assertFalse(event["executed"])
        self.assertIn("spento", event["output"])

    def _wait_desktop_approval(self, job_id, approve):
        deadline = time.monotonic() + 5
        action = None
        while time.monotonic() < deadline:
            with urlopen(f"{self.base_url}/api/jobs/{job_id}") as job_response:
                job = json.loads(job_response.read())
            if job["status"] == "awaiting_approval":
                action = job["action"]
                approval = Request(
                    f"{self.base_url}/api/jobs/{job_id}/approval",
                    data=json.dumps({
                        "action_id": action["id"],
                        "approved": approve,
                    }).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urlopen(approval):
                    pass
            elif job["status"] == "complete":
                return action, job
            elif job["status"] == "failed":
                self.fail(job.get("error", "Attività fallita"))
            time.sleep(0.01)
        self.fail("Timeout in attesa dell'approvazione desktop")

    def _desktop_ask_responses(self):
        tool_response = {
            "choices": [{
                "message": {
                    "content": None,
                    "tool_calls": [{
                        "id": "call-desktop-ask",
                        "type": "function",
                        "function": {
                            "name": "desktop_control",
                            "arguments": json.dumps({
                                "action": "open_app",
                                "app": "notepad",
                            }),
                        },
                    }],
                },
            }],
        }
        return iter([
            FakeResponse(tool_response),
            FakeResponse({
                "choices": [{"message": {"content": "Fatto."}}],
            }),
        ])

    def _configure_desktop_ask(self):
        with app.config_lock:
            app.config.update({
                "provider": "openai",
                "model": "gpt-4o-mini",
                "api_key": "test-key-not-sent",
                "terminal_enabled": False,
                "approval_mode": "manual",
                "workspace": str(Path(app.__file__).resolve().parent),
                "system_prompt": "",
                "app_tools_enabled": True,
            })

    def test_desktop_ask_waits_for_yes_before_running(self):
        self._configure_desktop_ask()
        responses = self._desktop_ask_responses()
        payloads = []

        def fake_urlopen(request, *_args, **_kwargs):
            payloads.append(json.loads(request.data.decode("utf-8")))
            return next(responses)

        with patch("app.urlopen", side_effect=fake_urlopen), patch(
            "desktop_control.run_desktop_action",
            return_value={"ok": True, "message": "Aperto: notepad"},
        ) as runner, patch("app.record_habit"):
            response = self.request_json("/api/chat", {
                "messages": [{"role": "user", "content": "Apri Blocco note"}],
                "desktop_mode": "ask",
            })
            job_id = response["job_id"]
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                with urlopen(f"{self.base_url}/api/jobs/{job_id}") as job_response:
                    job = json.loads(job_response.read())
                if job["status"] == "awaiting_approval":
                    break
                self.assertNotEqual(job["status"], "complete")
                time.sleep(0.01)
            else:
                self.fail("Nessuna richiesta di conferma")
            action = job["action"]
            self.assertEqual(action["kind"], "desktop")
            self.assertIn("Aprire l'app «notepad»", action["summary"])
            runner.assert_not_called()
            approval = Request(
                f"{self.base_url}/api/jobs/{job_id}/approval",
                data=json.dumps({
                    "action_id": action["id"],
                    "approved": True,
                }).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlopen(approval):
                pass
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                with urlopen(f"{self.base_url}/api/jobs/{job_id}") as job_response:
                    job = json.loads(job_response.read())
                if job["status"] == "complete":
                    break
                self.assertNotEqual(job["status"], "failed")
                time.sleep(0.01)
            else:
                self.fail("Timeout in attesa del completamento")
        runner.assert_called_once_with({"action": "open_app", "app": "notepad"})
        self.assertTrue(job["tool_events"][0]["executed"])
        self.assertEqual(job["reply"], "Fatto.")
        names = {
            tool["function"]["name"]
            for tool in payloads[0].get("tools", [])
        }
        self.assertIn("desktop_control", names)
        self.assertIn("consenso", payloads[0]["messages"][0]["content"])

    def test_desktop_ask_refusal_skips_the_action(self):
        self._configure_desktop_ask()
        responses = self._desktop_ask_responses()
        with patch(
            "app.urlopen",
            side_effect=lambda *_args, **_kwargs: next(responses),
        ), patch("desktop_control.run_desktop_action") as runner, patch(
            "app.record_habit"
        ):
            response = self.request_json("/api/chat", {
                "messages": [{"role": "user", "content": "Apri Blocco note"}],
                "desktop_mode": "ask",
            })
            action, job = self._wait_desktop_approval(
                response["job_id"], approve=False,
            )
        self.assertEqual(action["kind"], "desktop")
        runner.assert_not_called()
        self.assertEqual(job["status"], "complete")
        event = job["tool_events"][0]
        self.assertFalse(event["executed"])
        self.assertIn("consenso", event["output"])

    def test_desktop_mode_defaults_to_on_and_rejects_unknown_values(self):
        self._configure_desktop_ask()
        payloads = []

        def fake_urlopen(request, *_args, **_kwargs):
            payloads.append(json.loads(request.data.decode("utf-8")))
            return FakeResponse()

        with patch("app.urlopen", side_effect=fake_urlopen):
            job = self.run_chat([{"role": "user", "content": "Ciao"}])
        self.assertEqual(job["status"], "complete")
        names = {
            tool["function"]["name"]
            for tool in payloads[0].get("tools", [])
        }
        self.assertIn("desktop_control", names)
        self.assertNotIn(
            "controllo del desktop è spento",
            payloads[0]["messages"][0]["content"],
        )
        with self.assertRaises(HTTPError) as raised:
            self.request_json("/api/chat", {
                "messages": [{"role": "user", "content": "Ciao"}],
                "desktop_mode": "boh",
            })
        self.assertEqual(raised.exception.code, 400)

    def test_app_code_chat_hides_planner_tools_even_after_continua(self):
        with app.config_lock:
            app.config.update({
                "provider": "openai",
                "model": "gpt-4o-mini",
                "api_key": "test-key-not-sent",
                "terminal_enabled": False,
                "approval_mode": "manual",
                "workspace": str(Path(app.__file__).resolve().parent),
                "system_prompt": "",
                "app_tools_enabled": True,
            })
        captured = {}

        def fake_urlopen(request, *_args, **_kwargs):
            captured["payload"] = json.loads(request.data.decode("utf-8"))
            return FakeResponse()

        messages = [
            {"role": "user", "content": "nella versione TUI aggiungi nuovi temi"},
            {"role": "assistant", "content": "Quali temi vuoi?"},
            {"role": "user", "content": "continua"},
        ]
        with patch("app.urlopen", side_effect=fake_urlopen):
            job = self.run_chat(messages)
        self.assertEqual(job["status"], "complete")
        payload = captured["payload"]
        names = {
            tool["function"]["name"] for tool in payload.get("tools", [])
        }
        self.assertNotIn("manage_planner_item", names)
        self.assertNotIn("google_calendar", names)
        self.assertNotIn("get_app_data", names)
        self.assertIn("list_repository_files", names)
        self.assertIn("read_repository_file", names)
        system = payload["messages"][0]["content"]
        self.assertIn("software NOKK", system)
        self.assertIn("continua", messages[-1]["content"])

    def test_ambiguous_topics_do_not_expose_planner_tools(self):
        with app.config_lock:
            app.config.update({
                "provider": "openai",
                "model": "gpt-4o-mini",
                "api_key": "test-key-not-sent",
                "terminal_enabled": False,
                "approval_mode": "manual",
                "workspace": str(Path(app.__file__).resolve().parent),
                "system_prompt": "",
                "app_tools_enabled": True,
            })
        captured = {}

        def fake_urlopen(request, *_args, **_kwargs):
            captured["payload"] = json.loads(request.data.decode("utf-8"))
            return FakeResponse()

        with patch("app.urlopen", side_effect=fake_urlopen):
            job = self.run_chat([
                {"role": "user", "content": "autoaggiungiti nuovi temi"},
            ])
        self.assertEqual(job["status"], "complete")
        names = {
            tool["function"]["name"]
            for tool in captured["payload"].get("tools", [])
        }
        self.assertNotIn("manage_planner_item", names)
        self.assertNotIn("google_calendar", names)
        self.assertIn("list_repository_files", names)
        self.assertIn("ambigua", captured["payload"]["messages"][0]["content"])

    def test_chat_can_use_app_tools_without_calling_a_real_provider(self):
        with app.config_lock:
            app.config.update({
                "provider": "openai",
                "model": "gpt-4o-mini",
                "api_key": "test-key-not-sent",
                "terminal_enabled": False,
                "approval_mode": "manual",
                "workspace": str(Path(app.__file__).resolve().parent),
                "system_prompt": "",
            })
        tool_response = {
            "choices": [{
                "message": {
                    "content": None,
                    "tool_calls": [{
                        "id": "call-task",
                        "type": "function",
                        "function": {
                            "name": "manage_planner_item",
                            "arguments": json.dumps({
                                "section": "tasks",
                                "action": "create",
                                "title": "Task da chat",
                            }),
                        },
                    }],
                },
            }],
        }
        responses = iter([
            FakeResponse(tool_response),
            FakeResponse({
                "choices": [{"message": {"content": "Attività creata."}}],
            }),
        ])
        with patch("app.urlopen", side_effect=lambda *_args, **_kwargs: next(responses)):
            job = self.run_chat([{"role": "user", "content": "Crea una task."}])
        self.assertEqual(job["reply"], "Attività creata.")
        self.assertEqual(app.planner["tasks"][0]["title"], "Task da chat")
        self.assertEqual(len(job["tool_events"]), 1)

    def test_chat_job_exposes_the_exported_file(self):
        with app.config_lock:
            app.config.update({
                "provider": "openai",
                "model": "gpt-4o-mini",
                "api_key": "test-key-not-sent",
                "terminal_enabled": False,
                "approval_mode": "manual",
                "workspace": str(Path(app.__file__).resolve().parent),
                "system_prompt": "",
            })
        tool_response = {
            "choices": [{
                "message": {
                    "content": None,
                    "tool_calls": [{
                        "id": "call-export",
                        "type": "function",
                        "function": {
                            "name": "export_file",
                            "arguments": json.dumps({
                                "filename": "piano.md",
                                "content": "# Piano",
                            }),
                        },
                    }],
                },
            }],
        }
        responses = iter([
            FakeResponse(tool_response),
            FakeResponse({"choices": [{"message": {"content": "File pronto."}}]}),
        ])
        with patch(
            "app.urlopen", side_effect=lambda *_args, **_kwargs: next(responses),
        ):
            job = self.run_chat([{"role": "user", "content": "Esporta il piano."}])
        self.assertEqual(job["reply"], "File pronto.")
        self.assertEqual(len(job["artifacts"]), 1)
        self.assertEqual(job["artifacts"][0]["filename"], "piano.md")

    def test_exported_file_is_downloadable_from_the_web_chat(self):
        artifact = app.store_export(
            "riassunto.md", "# Ciao".encode("utf-8"), "text/markdown",
        )
        with urlopen(f"{self.base_url}{artifact['url']}") as response:
            self.assertEqual(response.status, 200)
            self.assertEqual(
                response.headers["Content-Type"],
                "text/markdown; charset=utf-8",
            )
            self.assertIn(
                'filename="riassunto.md"',
                response.headers["Content-Disposition"],
            )
            self.assertEqual(response.read(), "# Ciao".encode("utf-8"))
        with self.assertRaises(HTTPError) as error:
            urlopen(f"{self.base_url}/api/exports/{'0' * 32}")
        self.assertEqual(error.exception.code, 404)

    def test_telegram_token_stays_local_and_pairing_is_private(self):
        token = "123456789:abcdefghijklmnopqrstuvwxyz0123456789"
        with (
            patch("app.telegram_api_call", return_value={
                "id": 123456789, "username": "nokk_test_bot",
            }) as api_call,
            patch("app.start_telegram_polling"),
        ):
            connected = self.request_json("/api/telegram", {
                "action": "connect", "token": token,
            })
        self.assertEqual(connected, {"ok": True, "bot_username": "nokk_test_bot"})
        api_call.assert_called_once_with(token, "getMe", {})

        with urlopen(f"{self.base_url}/api/telegram") as response:
            public_status = json.loads(response.read())
        self.assertEqual(public_status["authorized_chats"], 0)
        self.assertNotIn("token", public_status)

        pair = self.request_json("/api/telegram", {"action": "pair_code"})
        self.assertRegex(pair["code"], r"^[0-9]{6}$")
        update = {
            "update_id": 1,
            "message": {
                "chat": {"id": 42, "type": "private"},
                "from": {"id": 42},
                "text": f"/pair {pair['code']}",
            },
        }
        with patch("app._send_telegram_message") as send_message:
            app._handle_telegram_update(update)
        send_message.assert_called_once()
        self.assertEqual(app.telegram_config["authorized_chats"], ["42"])

        with patch("app._send_telegram_message") as send_message:
            app._handle_telegram_update({
                "message": {
                    "chat": {"id": 99, "type": "group"},
                    "from": {"id": 99},
                    "text": f"/pair {pair['code']}",
                },
            })
        send_message.assert_not_called()
        self.assertEqual(app.telegram_config["authorized_chats"], ["42"])

        self.request_json("/api/telegram", {"action": "disconnect"})
        self.assertIsNone(app.load_telegram_file()["token"])
        self.assertEqual(app.telegram_config["authorized_chats"], [])

    def test_calendar_and_tasks_are_persisted_and_can_be_updated(self):
        created_event = self.request_json("/api/planner", {
            "action": "save",
            "kind": "event",
            "title": "Revisione",
            "starts_at": "2026-11-03T14:30",
            "description": "Portare le note.",
        })
        event = created_event["events"][0]
        self.assertRegex(event["id"], r"^[a-f0-9]{32}$")
        self.assertEqual(event["title"], "Revisione")

        updated_event = self.request_json("/api/planner", {
            "action": "save",
            "kind": "event",
            "id": event["id"],
            "title": "Revisione finale",
            "starts_at": "2026-11-03T15:00",
            "description": "",
        })["events"]
        self.assertEqual(updated_event[0]["title"], "Revisione finale")
        self.assertEqual(updated_event[0]["starts_at"], "2026-11-03T15:00")

        created_task = self.request_json("/api/planner", {
            "action": "save",
            "kind": "task",
            "title": "Inviare il riepilogo",
            "due_date": "2026-11-04",
            "completed": False,
        })
        task = created_task["tasks"][0]
        completed_task = self.request_json("/api/planner", {
            "action": "save",
            "kind": "task",
            "id": task["id"],
            "title": task["title"],
            "due_date": task["due_date"],
            "completed": True,
        })["tasks"]
        self.assertTrue(completed_task[0]["completed"])

        deleted = self.request_json("/api/planner", {
            "action": "delete",
            "kind": "task",
            "id": task["id"],
        })
        self.assertEqual(deleted["tasks"], [])
        self.assertEqual(app.load_planner_file(), {
            "events": updated_event,
            "tasks": [],
        })
        with urlopen(f"{self.base_url}/api/planner") as response:
            self.assertEqual(json.loads(response.read()), {
                "events": updated_event,
                "tasks": [],
            })

    def test_calendar_normalizes_ai_date_formats(self):
        event = self.request_json("/api/planner", {
            "action": "save", "kind": "event", "title": "Riunione",
            "starts_at": "04/11/2026 14:30", "description": "",
        })["events"][0]
        self.assertEqual(event["starts_at"], "2026-11-04T14:30")

        event_with_seconds = self.request_json("/api/planner", {
            "action": "save", "kind": "event", "title": "Call",
            "starts_at": "2026-11-05T09:15:00", "description": "",
        })["events"][1]
        self.assertEqual(event_with_seconds["starts_at"], "2026-11-05T09:15")

        task = self.request_json("/api/planner", {
            "action": "save", "kind": "task", "title": "Scadenza",
            "due_date": "05/11/2026", "completed": False,
        })["tasks"][0]
        self.assertEqual(task["due_date"], "2026-11-05")

    def test_calendar_rejects_invalid_date_and_task_state(self):
        for payload in (
            {
                "action": "save", "kind": "event", "title": "Evento",
                "starts_at": "domani", "description": "",
            },
            {
                "action": "save", "kind": "task", "title": "Attività",
                "due_date": "2026-13-40", "completed": False,
            },
            {
                "action": "save", "kind": "task", "title": "Attività",
                "due_date": None, "completed": "false",
            },
        ):
            request = Request(
                f"{self.base_url}/api/planner",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with self.subTest(payload=payload), self.assertRaises(HTTPError) as error:
                urlopen(request)
            self.assertEqual(error.exception.code, 400)
            error.exception.close()

    def test_calendar_and_data_can_be_exported(self):
        self.request_json("/api/planner", {
            "action": "save", "kind": "event", "title": "Riunione",
            "starts_at": "2026-11-04T14:30", "description": "Note",
        })
        self.request_json("/api/planner", {
            "action": "save", "kind": "task", "title": "Scadenza",
            "due_date": "2026-11-05", "completed": False,
        })
        with urlopen(f"{self.base_url}/api/calendar.ics") as response:
            body = response.read().decode("utf-8")
        self.assertIn("BEGIN:VCALENDAR", body)
        self.assertIn("SUMMARY:Riunione", body)
        self.assertIn("DUE;VALUE=DATE:20261105", body)
        with urlopen(f"{self.base_url}/api/export") as response:
            exported = json.loads(response.read())
        self.assertEqual(exported["app"], "NOKK")
        self.assertNotIn("api_key", exported["config"])
        self.assertEqual(exported["config"]["planner"]["events"][0]["title"], "Riunione")

    def test_fetch_url_rejects_private_and_local_addresses(self):
        for value in (
            "http://localhost/", "http://127.0.0.1/", "file:///etc/passwd",
            "http://10.0.0.1/", "http://[::1]/",
        ):
            with self.subTest(value=value), self.assertRaises(ValueError):
                app._validate_public_url(value)

    def test_machine_status_does_not_expose_host_or_user_details(self):
        with urlopen(f"{self.base_url}/api/system") as response:
            status = json.loads(response.read())
        self.assertIn("operating_system", status)
        self.assertIn("python_version", status)
        self.assertIn("processor_count", status)
        self.assertIn("disk_free", status)
        self.assertNotIn("hostname", status)
        self.assertNotIn("username", status)
        self.assertNotIn("workspace", status)

    def test_head_requests_answer_without_a_body(self):
        for path in ("/", "/style.css", "/api/health"):
            with self.subTest(path=path):
                request = Request(f"{self.base_url}{path}", method="HEAD")
                with urlopen(request) as response:
                    self.assertEqual(response.status, 200)
                    self.assertEqual(response.read(), b"")
        with self.assertRaises(HTTPError) as missing:
            urlopen(Request(f"{self.base_url}/missing-page", method="HEAD"))
        self.assertEqual(missing.exception.code, 404)

    def test_docx_upload_extracts_text_without_saving_the_file(self):
        document_buffer = io.BytesIO()
        document_xml = (
            '<w:document xmlns:w="http://schemas.openxmlformats.org/'
            'wordprocessingml/2006/main"><w:body>'
            '<w:p><w:r><w:t>Verbale della riunione</w:t></w:r></w:p>'
            '<w:p><w:r><w:t>Consegna venerdì.</w:t></w:r></w:p>'
            '</w:body></w:document>'
        )
        with zipfile.ZipFile(document_buffer, "w") as document:
            document.writestr("word/document.xml", document_xml)
        encoded = base64.b64encode(document_buffer.getvalue()).decode("ascii")
        extracted = self.request_json("/api/extract", {
            "name": "verbale.docx",
            "data": encoded,
        })
        self.assertEqual(
            extracted["text"],
            "Verbale della riunione\nConsegna venerdì.",
        )
        self.assertEqual(
            {
                path.name
                for path in Path(self.config_directory.name).iterdir()
                if path.name != "jobs.json"
            },
            set(),
        )

    def test_pdf_upload_extracts_text(self):
        writer = PdfWriter()
        page = writer.add_blank_page(width=200, height=100)
        font = DictionaryObject({
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        })
        font_reference = writer._add_object(font)
        page[NameObject("/Resources")] = DictionaryObject({
            NameObject("/Font"): DictionaryObject({
                NameObject("/F1"): font_reference,
            }),
        })
        content = DecodedStreamObject()
        content.set_data(b"BT /F1 12 Tf 10 50 Td (NOKK PDF text) Tj ET")
        page[NameObject("/Contents")] = writer._add_object(content)
        pdf_buffer = io.BytesIO()
        writer.write(pdf_buffer)
        self.assertEqual(
            app.extract_document_text("report.pdf", pdf_buffer.getvalue()).strip(),
            "NOKK PDF text",
        )

    def test_a_message_can_carry_ten_images(self):
        self.request_json("/api/config", {
            "provider": "openai",
            "model": "gpt-4o-mini",
            "api_key": "test-secret",
        })
        pixel = (
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8"
            "/x8AAwMCAO6RZioAAAAASUVORK5CYII="
        )
        attachments = [
            {
                "kind": "image",
                "name": f"pixel-{index}.png",
                "mime_type": "image/png",
                "data": pixel,
            }
            for index in range(app.MAX_IMAGES_PER_MESSAGE)
        ]
        with patch("app.urlopen", return_value=FakeResponse()):
            job = self.run_chat([{
                "role": "user",
                "content": "Guarda queste immagini.",
                "attachments": attachments,
            }])
        self.assertEqual(job["reply"], "Ciao dal modello.")

    def test_too_many_images_are_refused(self):
        self.request_json("/api/config", {
            "provider": "openai",
            "model": "gpt-4o-mini",
            "api_key": "test-secret",
        })
        pixel = (
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8"
            "/x8AAwMCAO6RZioAAAAASUVORK5CYII="
        )
        attachments = [
            {
                "kind": "image",
                "name": f"pixel-{index}.png",
                "mime_type": "image/png",
                "data": pixel,
            }
            for index in range(app.MAX_IMAGES_PER_MESSAGE + 1)
        ]
        with self.assertRaises(HTTPError) as raised:
            self.request_json("/api/chat", {
                "messages": [{
                    "role": "user",
                    "content": "Guarda queste immagini.",
                    "attachments": attachments,
                }],
            })
        payload = json.loads(raised.exception.read())
        self.assertEqual(raised.exception.code, 400)
        self.assertIn("immagini", payload["error"])

    def test_chat_sends_attachments_to_the_selected_provider(self):
        self.request_json("/api/config", {
            "provider": "openai",
            "model": "gpt-4o-mini",
            "api_key": "test-secret",
        })
        attachments = [
            {"kind": "text", "name": "note.txt", "content": "Consegna venerdì."},
            {
                "kind": "image",
                "name": "diagram.png",
                "mime_type": "image/png",
                "data": (
                    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8"
                    "/x8AAwMCAO6RZioAAAAASUVORK5CYII="
                ),
            },
        ]
        with patch("app.urlopen", return_value=FakeResponse()) as provider_call:
            job = self.run_chat([{
                "role": "user",
                "content": "Riassumi.",
                "attachments": attachments,
            }])
        self.assertEqual(job["reply"], "Ciao dal modello.")
        provider_message = json.loads(provider_call.call_args.args[0].data)["messages"][-1]
        self.assertIn("Consegna venerdì.", provider_message["content"][0]["text"])
        self.assertTrue(
            provider_message["content"][1]["image_url"]["url"].startswith(
                "data:image/png;base64,"
            )
        )

    def test_document_extraction_rejects_unsupported_and_invalid_files(self):
        for payload in (
            {"name": "report.exe", "data": "aW1hZ2U="},
            {"name": "report.pdf", "data": "not-base64!"},
            {"name": "folder\\report.docx", "data": "aW1hZ2U="},
        ):
            with self.subTest(payload=payload):
                request = Request(
                    f"{self.base_url}/api/extract",
                    data=json.dumps(payload).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with self.assertRaises(HTTPError) as response:
                    urlopen(request)
                self.assertEqual(response.exception.code, 400)
                response.exception.close()

    def test_config_and_chat_without_real_provider_call(self):
        self.request_json("/api/config", {
            "provider": "openai",
            "model": "gpt-4o-mini",
            "api_key": "test-secret",
            "system_prompt": "Rispondi in italiano e sii conciso.",
            "wake_phrase": "Nok",
            "transcribe_model": "",
            "wake_window_seconds": 5,
            "tts_auto_play": True,
        })
        with urlopen(f"{self.base_url}/api/config") as response:
            public_config = json.loads(response.read())
        self.assertTrue(public_config["configured"])
        self.assertIsInstance(public_config["search_configured"], bool)
        self.assertNotIn("api_key", public_config)
        self.assertEqual(
            public_config["system_prompt"],
            "Rispondi in italiano e sii conciso.",
        )
        self.assertEqual(public_config["wake_phrase"], "Nok")
        self.assertTrue(public_config["tts_auto_play"])
        saved = json.loads(app.CONFIG_FILE.read_text(encoding="utf-8"))
        self.assertEqual(saved["api_key"], "test-secret")
        self.assertEqual(app.load_config_file(), {
            "provider": "openai",
            "model": "gpt-4o-mini",
            "api_key": "test-secret",
            "api_keys": {"openai": "test-secret"},
            "models": {"openai": "gpt-4o-mini"},
            "base_url": "",
            "terminal_enabled": False,
            "approval_mode": "manual",
            "workspace": str(Path(app.APP_DIR).resolve()),
            "system_prompt": "Rispondi in italiano e sii conciso.",
            "wake_phrase": "Nok",
            "transcribe_model": "",
            "wake_window_seconds": 5,
            "tts_auto_play": True,
            "notifications_enabled": False,
            "weather_enabled": False,
            "weather_city": "",
            "alerts_enabled": False,
            "alerts_disk_percent": 90,
            "alerts_memory_percent": 92,
            "mcp_servers": [],
            "context_token_budget": 16000,
            "daily_token_budget": 0,
            "fallback_provider": "",
            "fallback_model": "",
            "claude_plugins": [],
            "plugin_sources": [],
            "auto_compact": True,
            "auto_compact_threshold": 70,
            "briefing_enabled": False,
            "briefing_time": "07:00",
            "home_assistant_url": "",
            "home_assistant_token": "",
            "cicada_url": "",
            "cicada_token": "",
            "cicada_playlists": [],
            "cicada_playlist_modes": {},
            "cicada_aliases": {},
            "circolari_url": "https://www.pacinotti.edu.it/circolare/",
            "circolari_enabled": True,
            "github_report_enabled": True,
            "github_report_day": 6,
            "github_report_time": "09:00",
            "public_url": "https://nokk.dpdns.org",
            "approval_timeout_seconds": 600,
            "fcm_service_account_json": "",
            "image_base_url": "",
            "image_model": "",
            "image_api_key": "",
        })
        if os.name != "nt":
            self.assertEqual(app.CONFIG_FILE.stat().st_mode & 0o777, 0o600)

        with patch("app.urlopen", return_value=FakeResponse()) as provider_call:
            job = self.run_chat([
                {"role": "user", "content": "Ciao"},
            ])
        self.assertEqual(job["reply"], "Ciao dal modello.")
        provider_payload = json.loads(provider_call.call_args.args[0].data)
        self.assertEqual(provider_payload["messages"][0]["role"], "system")
        self.assertTrue(provider_payload["messages"][0]["content"].startswith(
            f"{app.DEFAULT_SYSTEM_PROMPT}\n\n"
            "Rispondi in italiano e sii conciso."
        ))
        self.assertIn(
            "NOKK section tools",
            provider_payload["messages"][0]["content"],
        )
        self.assertIn(
            "Consapevolezza operativa di NOKK",
            provider_payload["messages"][0]["content"],
        )
        self.assertIn(
            "provider openai",
            provider_payload["messages"][0]["content"],
        )

    def test_config_keeps_api_keys_when_switching_provider(self):
        self.request_json("/api/config", {
            "provider": "openai",
            "model": "gpt-4o-mini",
            "api_key": "openai-secret",
        })
        self.request_json("/api/config", {
            "provider": "anthropic",
            "model": "claude-3-5-haiku-latest",
            "api_key": "anthropic-secret",
        })
        with urlopen(f"{self.base_url}/api/config") as response:
            public_config = json.loads(response.read())
        self.assertEqual(public_config["provider"], "anthropic")
        self.assertEqual(
            public_config["configured_providers"], ["anthropic", "openai"],
        )
        self.assertNotIn("api_keys", public_config)
        self.assertNotIn("api_key", public_config)

        self.request_json("/api/config", {
            "provider": "openai",
            "model": "gpt-4o-mini",
            "api_key": "",
        })
        saved = json.loads(app.CONFIG_FILE.read_text(encoding="utf-8"))
        self.assertEqual(saved["provider"], "openai")
        self.assertEqual(saved["api_key"], "openai-secret")
        self.assertEqual(saved["api_keys"], {
            "openai": "openai-secret",
            "anthropic": "anthropic-secret",
        })

    def test_config_requires_key_for_a_new_provider(self):
        self.request_json("/api/config", {
            "provider": "openai",
            "model": "gpt-4o-mini",
            "api_key": "openai-secret",
        })
        request = Request(
            f"{self.base_url}/api/config",
            data=json.dumps({
                "provider": "google",
                "model": "gemini-2.0-flash",
                "api_key": "",
            }).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(HTTPError) as response:
            urlopen(request)
        self.assertEqual(response.exception.code, 400)
        response.exception.close()
        saved = json.loads(app.CONFIG_FILE.read_text(encoding="utf-8"))
        self.assertEqual(saved["provider"], "openai")
        self.assertEqual(saved["api_keys"], {"openai": "openai-secret"})

    def test_config_saves_custom_provider_base_url(self):
        self.request_json("/api/config", {
            "provider": "custom",
            "model": "my-model",
            "api_key": "custom-secret",
            "base_url": "https://llm.example.com/v1/",
        })
        with urlopen(f"{self.base_url}/api/config") as response:
            public_config = json.loads(response.read())
        self.assertEqual(public_config["provider"], "custom")
        self.assertEqual(public_config["base_url"], "https://llm.example.com/v1")
        self.assertEqual(public_config["configured_providers"], ["custom"])
        self.assertNotIn("api_key", public_config)

    def test_config_rejects_insecure_custom_base_url(self):
        for base_url in (
            "",
            "http://api.example.com/v1",
            "https://llm.example.com/v1?key=1",
        ):
            with self.subTest(base_url=base_url):
                request = Request(
                    f"{self.base_url}/api/config",
                    data=json.dumps({
                        "provider": "custom",
                        "model": "my-model",
                        "api_key": "custom-secret",
                        "base_url": base_url,
                    }).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with self.assertRaises(HTTPError) as response:
                    urlopen(request)
                self.assertEqual(response.exception.code, 400)
                response.exception.close()

    def test_config_remembers_model_per_provider(self):
        self.request_json("/api/config", {
            "provider": "mistral",
            "model": "mistral-large-latest",
            "api_key": "mistral-secret",
        })
        self.request_json("/api/config", {
            "provider": "openai",
            "model": "gpt-4.1-mini",
            "api_key": "openai-secret",
        })
        with urlopen(f"{self.base_url}/api/config") as response:
            public_config = json.loads(response.read())
        self.assertEqual(public_config["model"], "gpt-4.1-mini")
        self.assertEqual(public_config["models"], {
            "mistral": "mistral-large-latest",
            "openai": "gpt-4.1-mini",
        })

    def test_models_endpoint_lists_and_saves_the_chosen_model(self):
        with app.config_lock:
            app.config.update({
                "provider": "custom",
                "model": "gemma4:e2b-8k",
                "api_key": "ollama",
                "api_keys": {"custom": "ollama"},
                "models": {"custom": "gemma4:e2b-8k"},
                "base_url": "http://localhost:11434/v1",
            })
        catalog = {"models": ["gemma4:e2b-8k", "qwen3.5:2b-8k"], "source": "ollama"}
        with patch.object(app.hardware, "available_models", return_value=catalog), \
                patch.object(app, "prepare_local_model"):
            with urlopen(f"{self.base_url}/api/models") as response:
                listed = json.loads(response.read())
            self.assertEqual(listed["current"], "gemma4:e2b-8k")
            self.assertEqual(listed["models"], catalog["models"])
            self.assertEqual(listed["source"], "ollama")
            self.assertIn("cambiarlo", listed["tip"])
            saved = self.request_json("/api/models", {"model": "qwen3.5:2b-8k"})
        self.assertTrue(saved["ok"])
        self.assertEqual(saved["model"], "qwen3.5:2b-8k")
        self.assertEqual(saved["current"], "qwen3.5:2b-8k")
        with app.config_lock:
            self.assertEqual(app.config["model"], "qwen3.5:2b-8k")
            self.assertEqual(app.config["models"]["custom"], "qwen3.5:2b-8k")
        stored = json.loads(app.CONFIG_FILE.read_text(encoding="utf-8"))
        self.assertEqual(stored["model"], "qwen3.5:2b-8k")
        with urlopen(f"{self.base_url}/api/config") as response:
            public_config = json.loads(response.read())
        self.assertEqual(public_config["model"], "qwen3.5:2b-8k")

    def test_models_endpoint_rejects_a_missing_model_and_keeps_the_old_one(self):
        with app.config_lock:
            app.config.update({
                "provider": "custom",
                "model": "gemma4:e2b-8k",
                "api_key": "ollama",
                "api_keys": {"custom": "ollama"},
                "models": {"custom": "gemma4:e2b-8k"},
                "base_url": "http://localhost:11434/v1",
            })
            app.save_config_file(dict(app.config))
        catalog = {"models": ["gemma4:e2b-8k"], "source": "ollama"}
        with patch.object(app.hardware, "available_models", return_value=catalog), \
                patch.object(app, "prepare_local_model"):
            with self.assertRaises(HTTPError) as raised:
                self.request_json("/api/models", {"model": "modello-che-non-esiste"})
            payload = json.loads(raised.exception.read())
            self.assertEqual(raised.exception.code, 400)
            self.assertIn("non è disponibile sul server NOKK", payload["error"])
            self.assertIn("resta attivo", payload["error"])
            self.assertIn("gemma4:e2b-8k", payload["error"])
        with app.config_lock:
            self.assertEqual(app.config["model"], "gemma4:e2b-8k")
        stored = json.loads(app.CONFIG_FILE.read_text(encoding="utf-8"))
        self.assertEqual(stored["model"], "gemma4:e2b-8k")

    def test_models_endpoint_reports_offline_server_and_keeps_the_old_model(self):
        with app.config_lock:
            app.config.update({
                "provider": "custom",
                "model": "gemma4:e2b-8k",
                "api_key": "ollama",
                "api_keys": {"custom": "ollama"},
                "models": {"custom": "gemma4:e2b-8k"},
                "base_url": "http://localhost:11434/v1",
            })
        catalog = {"models": [], "source": "none"}
        with patch.object(app.hardware, "available_models", return_value=catalog):
            with self.assertRaises(HTTPError) as raised:
                self.request_json("/api/models", {"model": "gemma4:e2b-8k"})
            payload = json.loads(raised.exception.read())
            self.assertEqual(raised.exception.code, 400)
            self.assertIn("resta attivo", payload["error"])
        with app.config_lock:
            self.assertEqual(app.config["model"], "gemma4:e2b-8k")

    def test_legacy_config_file_keeps_its_api_key(self):
        app.CONFIG_FILE.write_text(json.dumps({
            "provider": "google",
            "model": "gemini-2.0-flash",
            "api_key": "legacy-secret",
            "terminal_enabled": False,
            "approval_mode": "manual",
            "workspace": str(Path(app.APP_DIR).resolve()),
            "system_prompt": "",
            "wake_phrase": "Nok",
            "tts_auto_play": False,
        }), encoding="utf-8")
        loaded = app.load_config_file()
        self.assertEqual(loaded["api_key"], "legacy-secret")
        self.assertEqual(loaded["api_keys"], {"google": "legacy-secret"})
        self.assertEqual(loaded["models"], {"google": "gemini-2.0-flash"})

    def test_public_config_reports_search_configuration(self):
        with patch.multiple(
            app, EXA_API_KEY="", TAVILY_API_KEY="", SERPER_API_KEY="",
        ):
            with urlopen(f"{self.base_url}/api/config") as response:
                public_config = json.loads(response.read())
        self.assertTrue(public_config["search_configured"])
        self.assertIn("duckduckgo", public_config["search_providers"])

    def test_config_rejects_system_prompt_over_limit(self):
        request = Request(
            f"{self.base_url}/api/config",
            data=json.dumps({
                "provider": "openai",
                "model": "gpt-4o-mini",
                "api_key": "test-secret",
                "system_prompt": "x" * (app.MAX_SYSTEM_PROMPT_LENGTH + 1),
            }).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(HTTPError) as response:
            urlopen(request)
        response.exception.close()
        self.assertEqual(response.exception.code, 400)

    def test_config_rejects_invalid_voice_preferences(self):
        for voice_options in (
            {"wake_phrase": " "},
            {"wake_phrase": "x" * (app.MAX_WAKE_PHRASE_LENGTH + 1)},
            {"tts_auto_play": "yes"},
        ):
            with self.subTest(voice_options=voice_options):
                request = Request(
                    f"{self.base_url}/api/config",
                    data=json.dumps({
                        "provider": "openai",
                        "model": "gpt-4o-mini",
                        "api_key": "test-secret",
                        **voice_options,
                    }).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with self.assertRaises(HTTPError) as response:
                    urlopen(request)
                response.exception.close()
                self.assertEqual(response.exception.code, 400)

    def test_provider_404_includes_model_hint_and_provider_details(self):
        self.request_json("/api/config", {
            "provider": "openai",
            "model": "invalid-model",
            "api_key": "test-secret",
        })
        provider_response = b'{"error":{"message":"The model was not found."}}'
        provider_error = HTTPError(
            "https://api.openai.com/v1/chat/completions",
            404,
            "Not Found",
            {},
            io.BytesIO(provider_response),
        )
        with patch("app.urlopen", side_effect=provider_error):
            job = self.run_chat(
                [{"role": "user", "content": "Ciao"}],
                expect_failure=True,
            )
        self.assertIn("HTTP 404", job["error"])
        self.assertIn("nome del modello", job["hint"])
        self.assertEqual(job["details"], provider_response.decode())

    def test_openrouter_rejects_non_free_models(self):
        request = Request(
            f"{self.base_url}/api/config",
            data=json.dumps({
                "provider": "openrouter",
                "model": "openai/gpt-4o",
                "api_key": "test-secret",
            }).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(HTTPError) as response:
            urlopen(request)
        with response.exception:
            payload = json.loads(response.exception.read())
        self.assertEqual(response.exception.code, 400)
        self.assertIn("router gratuito automatico", payload["error"])

    def test_openrouter_chat_uses_free_router(self):
        self.request_json("/api/config", {
            "provider": "openrouter",
            "model": "openrouter/free",
            "api_key": "test-secret",
        })
        with patch("app.urlopen", return_value=FakeResponse()) as provider_call:
            job = self.run_chat([
                {"role": "user", "content": "Ciao"},
            ])
        self.assertEqual(job["reply"], "Ciao dal modello.")
        request = provider_call.call_args.args[0]
        self.assertEqual(
            request.full_url,
            "https://openrouter.ai/api/v1/chat/completions",
        )
        self.assertEqual(json.loads(request.data)["model"], "openrouter/free")

    def test_api_v1_can_approve_a_terminal_command(self):
        record, secret = app._make_api_key_record("CLI test")
        with app.api_lock:
            app.api_config["enabled"] = True
            app.api_config["keys"].append(record)
        self.request_json("/api/config", {
            "provider": "openai",
            "model": "gpt-4o-mini",
            "api_key": "test-secret",
            "terminal_enabled": True,
            "approval_mode": "manual",
            "workspace": str(Path(app.APP_DIR).resolve()),
        })
        tool_response = FakeResponse({
            "choices": [{
                "message": {
                    "role": "assistant",
                    "content": None,
                    "tool_calls": [{
                        "id": "call-api-1",
                        "type": "function",
                        "function": {
                            "name": "run_terminal_command",
                            "arguments": '{"command":"pwd"}',
                        },
                    }],
                },
            }],
        })
        final_response = FakeResponse({
            "choices": [{
                "message": {"role": "assistant", "content": "Fatto."},
            }],
        })

        def api(path, payload=None):
            data = None if payload is None else json.dumps(payload).encode("utf-8")
            request = Request(
                f"{self.base_url}{path}",
                data=data,
                headers={
                    "Content-Type": "application/json",
                    "X-API-Key": secret,
                },
                method="GET" if payload is None else "POST",
            )
            with urlopen(request) as response:
                return json.loads(response.read())

        with (
            patch("app.urlopen", side_effect=[tool_response, final_response]),
            patch(
                "app.execute_terminal_command",
                return_value={"exit_code": 0, "output": "cartella progetto"},
            ),
        ):
            start = api("/api/v1/chat", {
                "messages": [{"role": "user", "content": "dove sono?"}],
            })
            job_id = start["job_id"]
            deadline = time.monotonic() + 5
            approved = False
            while time.monotonic() < deadline:
                job = api(f"/api/v1/jobs/{job_id}")
                if job["status"] == "awaiting_approval":
                    api(f"/api/v1/jobs/{job_id}/approval", {
                        "action_id": job["action"]["id"],
                        "approved": True,
                    })
                    approved = True
                elif job["status"] == "complete":
                    break
                elif job["status"] == "failed":
                    self.fail(job.get("error", "Attività fallita"))
                time.sleep(0.01)
            else:
                self.fail("Timeout in attesa del completamento via API v1")
        self.assertTrue(approved)
        self.assertEqual(job["reply"], "Fatto.")
        self.assertEqual(job["tool_events"][0]["command"], "pwd")

    def test_local_client_disables_the_server_terminal(self):
        self.request_json("/api/config", {
            "provider": "openai",
            "model": "gpt-4o-mini",
            "api_key": "test-secret",
            "terminal_enabled": True,
            "approval_mode": "manual",
            "workspace": str(Path(app.APP_DIR).resolve()),
        })
        with patch("app.urlopen", return_value=FakeResponse()) as provider_call:
            job = self.run_chat(
                [{"role": "user", "content": "sistema il test"}],
                extra_payload={"terminal_enabled": False, "local_terminal": True},
            )
        self.assertEqual(job["reply"], "Ciao dal modello.")
        payload = json.loads(provider_call.call_args.args[0].data)
        self.assertIn("computer locale", payload["messages"][0]["content"])
        tool_names = {
            tool["function"]["name"] for tool in payload.get("tools", [])
        }
        self.assertNotIn("run_terminal_command", tool_names)

    def test_chat_uses_a_configured_mcp_tool(self):
        script = (
            Path(tempfile.gettempdir())
            / f"nokk_fake_mcp_{os.getpid()}_{time.time_ns()}.py"
        )
        self.addCleanup(lambda: script.unlink(missing_ok=True))
        script.write_text(
            "import json, sys\n"
            "for line in sys.stdin:\n"
            "    line = line.strip()\n"
            "    if not line: continue\n"
            "    message = json.loads(line)\n"
            "    method = message.get('method')\n"
            "    if method == 'initialize':\n"
            "        result = {'protocolVersion': '2024-11-05', 'capabilities': {'tools': {}}}\n"
            "    elif method == 'notifications/initialized': continue\n"
            "    elif method == 'tools/list':\n"
            "        result = {'tools': [{'name': 'echo', 'description': 'Echo',"
            " 'inputSchema': {'type': 'object', 'properties': {'text': {'type': 'string'}}}}]}\n"
            "    elif method == 'tools/call':\n"
            "        result = {'content': [{'type': 'text', 'text':"
            " message.get('params', {}).get('arguments', {}).get('text', '')}]}\n"
            "    else: result = {}\n"
            "    if message.get('id') is not None:\n"
            "        print(json.dumps({'jsonrpc': '2.0', 'id': message['id'], 'result': result}))\n"
            "        sys.stdout.flush()\n",
            encoding="utf-8",
        )
        self.request_json("/api/config", {
            "provider": "openai",
            "model": "gpt-4o-mini",
            "api_key": "test-secret",
            "terminal_enabled": False,
            "approval_mode": "manual",
            "workspace": str(Path(app.APP_DIR).resolve()),
            "mcp_servers": [{
                "name": "fake",
                "command": sys.executable,
                "args": [str(script)],
            }],
        })
        tool_response = FakeResponse({"choices": [{
            "message": {
                "role": "assistant",
                "content": None,
                "tool_calls": [{
                    "id": "call-mcp",
                    "type": "function",
                    "function": {
                        "name": "mcp_fake_echo",
                        "arguments": '{"text":"ciao"}',
                    },
                }],
            },
        }]})
        final_response = FakeResponse({"choices": [{
            "message": {"role": "assistant", "content": "Fatto."},
        }]})
        with patch("app.urlopen", side_effect=[tool_response, final_response]) as provider_call:
            job = self.run_chat([
                {"role": "user", "content": "Usa il tool MCP"},
            ])
        self.assertEqual(job["reply"], "Fatto.")
        self.assertEqual(job["tool_events"][0]["output"], "ciao")
        tools = json.loads(provider_call.call_args_list[0].args[0].data)["tools"]
        self.assertIn("mcp_fake_echo", {tool["function"]["name"] for tool in tools})

    def test_chat_stream_falls_back_to_json(self):
        self.request_json("/api/config", {
            "provider": "openai",
            "model": "gpt-4o-mini",
            "api_key": "test-secret",
            "terminal_enabled": False,
            "approval_mode": "manual",
            "workspace": str(Path(app.APP_DIR).resolve()),
        })
        payload = {
            "choices": [{
                "message": {"role": "assistant", "content": "Risposta JSON."},
            }],
        }
        responses = [
            FakeResponse(payload),
            FakeStreamResponse([json.dumps(payload).encode("utf-8")]),
        ]
        for response in responses:
            with self.subTest(response=type(response).__name__):
                with patch("app.urlopen", return_value=response):
                    job = self.run_chat(
                        [{"role": "user", "content": "Saluta"}], stream=True,
                    )
                self.assertEqual(job["reply"], "Risposta JSON.")

    def test_chat_streams_partial_text(self):
        self.request_json("/api/config", {
            "provider": "openai",
            "model": "gpt-4o-mini",
            "api_key": "test-secret",
            "terminal_enabled": False,
            "approval_mode": "manual",
            "workspace": str(Path(app.APP_DIR).resolve()),
        })
        lines = [
            b'data: {"choices":[{"delta":{"content":"Ciao "}}]}\n',
            b'data: {"choices":[{"delta":{"content":"mondo"}}]}\n',
            b'data: [DONE]\n',
        ]
        with patch("app.urlopen", return_value=FakeStreamResponse(lines)):
            job = self.run_chat(
                [{"role": "user", "content": "Saluta"}], stream=True,
            )
        self.assertEqual(job["reply"], "Ciao mondo")
        self.assertEqual(job["partial_reply"], "Ciao mondo")

    def test_terminal_command_waits_for_explicit_approval(self):
        self.request_json("/api/config", {
            "provider": "openai",
            "model": "gpt-4o-mini",
            "api_key": "test-secret",
            "terminal_enabled": True,
            "approval_mode": "manual",
            "workspace": str(Path(app.APP_DIR).resolve()),
        })
        tool_response = FakeResponse({
            "choices": [{
                "message": {
                    "role": "assistant",
                    "content": None,
                    "tool_calls": [{
                        "id": "call-1",
                        "type": "function",
                        "function": {
                            "name": "run_terminal_command",
                            "arguments": '{"command":"pwd"}',
                        },
                    }],
                },
            }],
        })
        final_response = FakeResponse({
            "choices": [{
                "message": {"role": "assistant", "content": "Ecco la cartella."},
            }],
        })
        with (
            patch("app.urlopen", side_effect=[tool_response, final_response]) as provider_call,
            patch(
                "app.execute_terminal_command",
                return_value={"exit_code": 0, "output": "cartella progetto"},
            ) as command_call,
        ):
            job = self.run_chat([{"role": "user", "content": "Mostra la cartella"}])

        self.assertEqual(job["reply"], "Ecco la cartella.")
        self.assertEqual(command_call.call_args.args[0], "pwd")
        self.assertEqual(len(job["tool_events"]), 1)
        first_request = json.loads(provider_call.call_args_list[0].args[0].data)
        self.assertEqual(first_request["tools"][0]["function"]["name"], "run_terminal_command")
        second_request = json.loads(provider_call.call_args_list[1].args[0].data)
        self.assertEqual(second_request["messages"][-1]["role"], "tool")
        self.assertIn("cartella progetto", second_request["messages"][-1]["content"])

    def test_auto_read_command_runs_without_prompt(self):
        self.request_json("/api/config", {
            "provider": "openai",
            "model": "gpt-4o-mini",
            "api_key": "test-secret",
            "terminal_enabled": True,
            "approval_mode": "auto_readonly",
            "workspace": str(Path(app.APP_DIR).resolve()),
        })
        tool_response = FakeResponse({
            "choices": [{
                "message": {
                    "role": "assistant",
                    "content": None,
                    "tool_calls": [{
                        "id": "call-auto",
                        "type": "function",
                        "function": {
                            "name": "run_terminal_command",
                            "arguments": '{"command":"pwd"}',
                        },
                    }],
                },
            }],
        })
        final_response = FakeResponse({
            "choices": [{
                "message": {"role": "assistant", "content": "Cartella letta."},
            }],
        })
        with (
            patch("app.urlopen", side_effect=[tool_response, final_response]),
            patch(
                "app.execute_terminal_command",
                wraps=app.execute_terminal_command,
            ) as command_call,
        ):
            job = self.run_chat([{"role": "user", "content": "Mostra la cartella"}])

        self.assertEqual(job["reply"], "Cartella letta.")
        command_call.assert_called_once()
        self.assertTrue(command_call.call_args.kwargs["automatic"])
        self.assertTrue(job["tool_events"][0]["automatic"])
        self.assertTrue(job["tool_events"][0]["executed"])

    def test_rejected_terminal_command_is_not_executed(self):
        self.request_json("/api/config", {
            "provider": "openai",
            "model": "gpt-4o-mini",
            "api_key": "test-secret",
            "terminal_enabled": True,
            "approval_mode": "manual",
            "workspace": str(Path(app.APP_DIR).resolve()),
        })
        tool_response = FakeResponse({
            "choices": [{
                "message": {
                    "content": None,
                    "tool_calls": [{
                        "id": "call-rejected",
                        "type": "function",
                        "function": {
                            "name": "run_terminal_command",
                            "arguments": '{"command":"rm -rf build"}',
                        },
                    }],
                },
            }],
        })
        final_response = FakeResponse({
            "choices": [{
                "message": {"content": "Non ho eseguito il comando."},
            }],
        })
        with (
            patch("app.urlopen", side_effect=[tool_response, final_response]),
            patch("app.execute_terminal_command") as command_call,
        ):
            job = self.run_chat(
                [{"role": "user", "content": "Pulisci i file"}],
                approve=False,
            )

        command_call.assert_not_called()
        self.assertFalse(job["tool_events"][0]["executed"])
        self.assertIn("non è stato eseguito", job["tool_events"][0]["output"])


class RepositoryToolTests(unittest.TestCase):
    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_directory.cleanup)
        self.root = Path(self.temp_directory.name)
        (self.root / "web").mkdir()
        (self.root / "app.py").write_text("print('ok')\n", encoding="utf-8")
        (self.root / "web" / "app.js").write_text(
            "const x = 1;\n", encoding="utf-8",
        )
        (self.root / "config.json").write_text(
            '{"api_key": "secret"}', encoding="utf-8",
        )
        (self.root / ".env").write_text("API_KEY=secret\n", encoding="utf-8")
        (self.root / ".git").mkdir()
        (self.root / ".git" / "config").write_text("[core]\n", encoding="utf-8")
        for name, value in (
            ("APP_DIR", self.root),
            ("CONFIG_FILE", self.root / "config.json"),
            ("WORKFLOWS_FILE", self.root / "workflows.json"),
            ("PLANNER_FILE", self.root / "planner.json"),
            ("TELEGRAM_FILE", self.root / "telegram.json"),
        ):
            patcher = patch.object(app, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_lists_repository_files_without_private_state(self):
        listing = app.execute_app_tool("list_repository_files", {})
        self.assertIn("app.py", listing["files"])
        self.assertIn("web", listing["directories"])
        self.assertNotIn("config.json", listing["files"])
        self.assertNotIn(".env", listing["files"])
        self.assertNotIn(".git", listing["directories"])

    def test_reads_repository_file(self):
        result = app.execute_app_tool(
            "read_repository_file", {"path": "web/app.js"},
        )
        self.assertEqual(result["path"], "web/app.js")
        self.assertEqual(result["content"], "const x = 1;\n")

    def test_reads_a_large_file_in_blocks(self):
        lines = [f"riga {number}\n" for number in range(1, 3001)]
        (self.root / "big.py").write_text("".join(lines), encoding="utf-8")
        first = app.execute_app_tool(
            "read_repository_file", {"path": "big.py", "max_lines": 1200},
        )
        self.assertEqual(first["total_lines"], 3000)
        self.assertEqual(first["start_line"], 1)
        self.assertEqual(first["end_line"], 1200)
        self.assertTrue(first["truncated"])
        self.assertEqual(first["next_start_line"], 1201)
        second = app.execute_app_tool(
            "read_repository_file", {
                "path": "big.py",
                "start_line": first["next_start_line"],
                "max_lines": 1200,
            },
        )
        third = app.execute_app_tool(
            "read_repository_file", {
                "path": "big.py",
                "start_line": second["next_start_line"],
                "max_lines": 1200,
            },
        )
        self.assertFalse(third["truncated"])
        self.assertEqual(
            first["content"] + second["content"] + third["content"],
            "".join(lines),
        )

    def test_reads_a_file_larger_than_the_size_limit(self):
        line = "x" * 80 + "\n"
        lines = [line for _ in range(3000)]
        (self.root / "huge.py").write_text("".join(lines), encoding="utf-8")
        chunks = []
        start_line = 1
        for _ in range(10):
            block = app.execute_app_tool(
                "read_repository_file",
                {"path": "huge.py", "start_line": start_line},
            )
            self.assertLessEqual(
                len(block["content"].encode("utf-8")),
                app.MAX_REPOSITORY_READ_BYTES,
            )
            chunks.append(block["content"])
            if not block["truncated"]:
                break
            start_line = block["next_start_line"]
        self.assertEqual("".join(chunks), "".join(lines))

    def test_rejects_a_start_line_beyond_the_end(self):
        with self.assertRaises(ValueError):
            app.execute_app_tool(
                "read_repository_file", {"path": "app.py", "start_line": 500},
            )
        with self.assertRaises(ValueError):
            app.execute_app_tool(
                "read_repository_file", {"path": "app.py", "start_line": "poco"},
            )

    def test_rejects_private_or_outside_paths(self):
        for path in (
            "../outside.txt", "/etc/passwd", ".env", ".git/config",
            "config.json",
        ):
            with self.subTest(path=path):
                with self.assertRaises(ValueError):
                    app.execute_app_tool(
                        "read_repository_file", {"path": path},
                    )


class SelfUpdatePullRequestTests(unittest.TestCase):
    @staticmethod
    def github_responses():
        return [
            FakeResponse({"object": {"sha": "a" * 40}}),
            FakeResponse({"tree": {"sha": "b" * 40}}),
            FakeResponse({"sha": "c" * 40}),
            FakeResponse({"sha": "d" * 40}),
            FakeResponse({"sha": "e" * 40}),
            FakeResponse({"ref": "refs/heads/nokk/auto-test"}),
            FakeResponse({
                "number": 7,
                "html_url": "https://github.com/acme/repo/pull/7",
            }),
        ]

    def test_opens_pull_request_with_one_commit(self):
        with (
            patch.object(app, "GITHUB_TOKEN", "test-token"),
            patch.object(app, "GITHUB_REPOSITORY", "acme/repo"),
            patch.object(app, "GITHUB_BASE_BRANCH", "main"),
            patch("app.urlopen", side_effect=self.github_responses()) as github,
        ):
            result = app.execute_app_tool("create_pull_request", {
                "title": "Migliora il messaggio di benvenuto",
                "body": "Aggiorna il testo.",
                "changes": [{
                    "path": "web/app.js",
                    "content": "const greeting = 'ciao';\n",
                }],
            })
        self.assertEqual(result["url"], "https://github.com/acme/repo/pull/7")
        self.assertEqual(result["number"], 7)
        self.assertTrue(result["branch"].startswith("nokk/auto-"))
        self.assertEqual(result["files"], ["web/app.js"])
        requests = [call.args[0] for call in github.call_args_list]
        self.assertEqual(requests[0].get_method(), "GET")
        self.assertIn("/repos/acme/repo/git/ref/heads/main", requests[0].full_url)
        self.assertEqual(
            requests[0].get_header("Authorization"), "Bearer test-token",
        )
        blob = requests[2]
        self.assertEqual(blob.get_method(), "POST")
        self.assertTrue(blob.full_url.endswith("/git/blobs"))
        self.assertEqual(json.loads(blob.data), {
            "content": "const greeting = 'ciao';\n",
            "encoding": "utf-8",
        })

    def test_requires_github_token(self):
        with patch.object(app, "GITHUB_TOKEN", ""):
            with self.assertRaises(RuntimeError) as raised:
                app.execute_app_tool("create_pull_request", {
                    "title": "Aggiorna il codice",
                    "changes": [{"path": "app.py", "content": "# x\n"}],
                })
        self.assertIn("GITHUB_TOKEN", str(raised.exception))

    def test_rejects_private_paths_in_pull_requests(self):
        with (
            patch.object(app, "GITHUB_TOKEN", "test-token"),
            patch.object(app, "GITHUB_REPOSITORY", "acme/repo"),
        ):
            for path in ("config.json", "../outside.py", ".env", ""):
                with self.subTest(path=path):
                    with self.assertRaises(ValueError):
                        app.execute_app_tool("create_pull_request", {
                            "title": "Aggiorna il codice",
                            "changes": [{"path": path, "content": "x"}],
                        })



class TelegramFormattingTests(unittest.TestCase):
    def test_markdown_is_converted_to_telegram_html(self):
        converted = app.markdown_to_telegram_html(
            "# Titolo\n\n"
            "**grassetto** e *corsivo* con `codice`.\n\n"
            "- uno\n- due\n\n"
            "```python\nif a < b and c > d:\n    print('x')\n```\n\n"
            "[Sito](https://example.com/a?b=1&c=2)\n\n"
            "| Nome | Valore |\n| --- | --- |\n| A | 1 |"
        )
        self.assertIn("<b>Titolo</b>", converted)
        self.assertIn("<b>grassetto</b>", converted)
        self.assertIn("<i>corsivo</i>", converted)
        self.assertIn("<code>codice</code>", converted)
        self.assertIn("• uno", converted)
        self.assertIn("<pre>if a &lt; b and c &gt; d:", converted)
        self.assertIn(
            '<a href="https://example.com/a?b=1&amp;c=2">Sito</a>', converted,
        )
        self.assertIn("Nome · Valore", converted)
        self.assertNotIn("**", converted)
        self.assertNotIn("| --- |", converted)

    def test_telegram_message_uses_html_parse_mode(self):
        with patch("app.telegram_api_call") as api_call:
            app._send_telegram_message("token", 42, "**ciao** a tutti")
        api_call.assert_called_once()
        method = api_call.call_args.args[1]
        payload = api_call.call_args.args[2]
        self.assertEqual(method, "sendMessage")
        self.assertEqual(payload["parse_mode"], "HTML")
        self.assertEqual(payload["text"], "<b>ciao</b> a tutti")

    def test_telegram_message_falls_back_to_plain_text(self):
        with patch(
            "app.telegram_api_call",
            side_effect=[RuntimeError("Telegram ha rifiutato la richiesta API."), None],
        ) as api_call:
            app._send_telegram_message("token", 42, "**ciao**")
        self.assertEqual(api_call.call_count, 2)
        self.assertEqual(api_call.call_args.args[2]["text"], "**ciao**")
        self.assertNotIn("parse_mode", api_call.call_args.args[2])

    def test_telegram_commands_are_published_for_the_slash_menu(self):
        with patch("app.telegram_api_call") as api_call:
            published = app.publish_telegram_commands("token")
        self.assertTrue(published)
        api_call.assert_called_once()
        method = api_call.call_args.args[1]
        payload = api_call.call_args.args[2]
        self.assertEqual(method, "setMyCommands")
        names = [item["command"] for item in payload["commands"]]
        self.assertEqual(
            names,
            [
                "briefing", "oggi", "orario", "data", "compiti", "nuova",
                "pipeline", "scegli", "nota", "focus", "digest",
                "musica", "circolari", "github",
            ],
        )
        for item in payload["commands"]:
            self.assertRegex(item["command"], r"^[a-z0-9_]{1,32}$")
            self.assertLessEqual(len(item["description"]), 256)
            self.assertTrue(item["description"])

    def test_telegram_commands_publication_failure_is_not_fatal(self):
        with patch(
            "app.telegram_api_call",
            side_effect=RuntimeError("Telegram ha rifiutato la richiesta API."),
        ):
            self.assertFalse(app.publish_telegram_commands("token"))
        self.assertFalse(app.publish_telegram_commands(""))

    def test_telegram_message_splits_long_replies(self):
        with patch("app.telegram_api_call") as api_call:
            app._send_telegram_message("token", 42, "riga di prova\n" * 1500)
        self.assertGreater(api_call.call_count, 1)
        for call in api_call.call_args_list:
            self.assertLessEqual(
                len(call.args[2]["text"]), app.MAX_TELEGRAM_REPLY_LENGTH,
            )


class ExportFileToolTests(unittest.TestCase):
    def setUp(self):
        self.saved_config = app.telegram_config.copy()
        with app.telegram_lock:
            app.telegram_config.clear()
            app.telegram_config.update({
                "token": "123456789:abcdefghijklmnopqrstuvwxyz0123456789",
                "bot_username": "nokk_test_bot",
                "authorized_chats": ["42"],
                "offset": 0,
            })

    def tearDown(self):
        with app.telegram_lock:
            app.telegram_config.clear()
            app.telegram_config.update(self.saved_config)

    def test_tool_is_offered_to_the_assistant(self):
        self.assertIn(
            "export_file", {tool["name"] for tool in app.APP_TOOLS},
        )

    def test_export_sends_a_document_to_every_authorized_chat(self):
        with app.telegram_lock:
            app.telegram_config["authorized_chats"] = ["42", "-100"]
        with patch("app._telegram_send_document") as send_document:
            result = app.execute_app_tool("export_file", {
                "filename": "../../Compiti di oggi.md",
                "content": "# Compiti\n\n- matematica",
                "caption": "Ecco il file",
            })
        self.assertEqual(result["filename"], "Compiti-di-oggi.md")
        self.assertEqual(result["delivered_to"], 2)
        self.assertEqual(
            result["bytes"], len("# Compiti\n\n- matematica".encode("utf-8")),
        )
        self.assertEqual(send_document.call_count, 2)
        first = send_document.call_args_list[0]
        self.assertEqual(first.args[1], 42)
        self.assertEqual(first.args[2], "Compiti-di-oggi.md")
        self.assertEqual(first.args[3], b"# Compiti\n\n- matematica")
        self.assertEqual(first.args[4], "text/markdown")
        self.assertEqual(first.args[5], "Ecco il file")

    def test_export_requires_a_connected_telegram_chat(self):
        with app.telegram_lock:
            app.telegram_config["authorized_chats"] = []
        with self.assertRaises(ValueError) as error:
            app.execute_app_tool(
                "export_file", {"filename": "a.txt", "content": "ciao"},
            )
        self.assertIn("Telegram", str(error.exception))

    def test_export_rejects_empty_and_oversized_content(self):
        with self.assertRaises(ValueError):
            app.execute_app_tool(
                "export_file", {"filename": "a.txt", "content": "   "},
            )
        with patch("app.MAX_EXPORT_CHARS", 10):
            with self.assertRaises(ValueError):
                app.execute_app_tool(
                    "export_file", {"filename": "a.txt", "content": "x" * 11},
                )

    def test_export_keeps_a_safe_filename_and_default_extension(self):
        self.assertEqual(app.export_filename("../../x/passw d.MD"), "passw-d.md")
        self.assertEqual(app.export_filename(""), "nokk-export.txt")
        self.assertEqual(app.export_filename("report.pdf"), "report.pdf.txt")

    def test_document_upload_uses_multipart(self):
        response = FakeResponse({"ok": True, "result": {}})
        with patch("app.urlopen", return_value=response) as urlopen_call:
            app._telegram_send_document(
                "token", 42, "riassunto.md", b"# Ciao", "text/markdown", "Ecco",
            )
        request = urlopen_call.call_args.args[0]
        self.assertIn("sendDocument", request.full_url)
        content_type = request.get_header("Content-type")
        self.assertTrue(content_type.startswith("multipart/form-data; boundary="))
        self.assertIn(b'name="document"; filename="riassunto.md"', request.data)
        self.assertIn(b"# Ciao", request.data)
        self.assertIn(b'name="caption"', request.data)
        self.assertIn(b'name="chat_id"', request.data)


class ExportFileToolTests(unittest.TestCase):
    def setUp(self):
        self.saved_config = app.telegram_config.copy()
        with app.telegram_lock:
            app.telegram_config.clear()
            app.telegram_config.update({
                "token": "123456789:abcdefghijklmnopqrstuvwxyz0123456789",
                "bot_username": "nokk_test_bot",
                "authorized_chats": ["42"],
                "offset": 0,
            })

    def tearDown(self):
        with app.telegram_lock:
            app.telegram_config.clear()
            app.telegram_config.update(self.saved_config)

    def test_tool_is_offered_to_the_assistant(self):
        self.assertIn(
            "export_file", {tool["name"] for tool in app.APP_TOOLS},
        )

    def test_export_sends_a_document_to_every_authorized_chat(self):
        with app.telegram_lock:
            app.telegram_config["authorized_chats"] = ["42", "-100"]
        with patch("app._telegram_send_document") as send_document:
            result = app.execute_app_tool("export_file", {
                "filename": "../../Compiti di oggi.md",
                "content": "# Compiti\n\n- matematica",
                "caption": "Ecco il file",
            })
        self.assertEqual(result["filename"], "Compiti-di-oggi.md")
        self.assertEqual(result["telegram"], "sent")
        self.assertRegex(result["download_url"], r"^/api/exports/[a-f0-9]{32}$")
        self.assertEqual(result["artifact"]["url"], result["download_url"])
        self.assertEqual(
            result["bytes"], len("# Compiti\n\n- matematica".encode("utf-8")),
        )
        self.assertEqual(send_document.call_count, 2)
        first = send_document.call_args_list[0]
        self.assertEqual(first.args[1], 42)
        self.assertEqual(first.args[2], "Compiti-di-oggi.md")
        self.assertEqual(first.args[3], b"# Compiti\n\n- matematica")
        self.assertEqual(first.args[4], "text/markdown")
        self.assertEqual(first.args[5], "Ecco il file")

    def test_export_reaches_the_web_chat_without_telegram(self):
        with app.telegram_lock:
            app.telegram_config["authorized_chats"] = []
        result = app.execute_app_tool(
            "export_file", {"filename": "compiti.md", "content": "# Compiti"},
        )
        self.assertTrue(result["ok"])
        self.assertEqual(result["telegram"], "not_connected")
        export_id = result["download_url"].rsplit("/", 1)[-1]
        artifact = app.read_export(export_id)
        self.assertEqual(artifact["content"], "# Compiti".encode("utf-8"))
        self.assertEqual(artifact["filename"], "compiti.md")

    def test_export_rejects_empty_and_oversized_content(self):
        with self.assertRaises(ValueError):
            app.execute_app_tool(
                "export_file", {"filename": "a.txt", "content": "   "},
            )
        with patch("app.MAX_EXPORT_CHARS", 10):
            with self.assertRaises(ValueError):
                app.execute_app_tool(
                    "export_file", {"filename": "a.txt", "content": "x" * 11},
                )

    def test_export_keeps_a_safe_filename_and_default_extension(self):
        self.assertEqual(app.export_filename("../../x/passw d.MD"), "passw-d.md")
        self.assertEqual(app.export_filename(""), "nokk-export.txt")
        self.assertEqual(app.export_filename("report.pdf"), "report.pdf.txt")

    def test_document_upload_uses_multipart(self):
        response = FakeResponse({"ok": True, "result": {}})
        with patch("app.urlopen", return_value=response) as urlopen_call:
            app._telegram_send_document(
                "token", 42, "riassunto.md", b"# Ciao", "text/markdown", "Ecco",
            )
        request = urlopen_call.call_args.args[0]
        self.assertIn("sendDocument", request.full_url)
        content_type = request.get_header("Content-type")
        self.assertTrue(content_type.startswith("multipart/form-data; boundary="))
        self.assertIn(b'name="document"; filename="riassunto.md"', request.data)
        self.assertIn(b"# Ciao", request.data)
        self.assertIn(b'name="caption"', request.data)
        self.assertIn(b'name="chat_id"', request.data)


class TelegramCommandTests(unittest.TestCase):
    def setUp(self):
        self.saved_config = app.telegram_config.copy()
        self.saved_conversations = dict(app.telegram_conversations)
        self.saved_tasks = [item.copy() for item in app.planner["tasks"]]
        app.telegram_config.clear()
        app.telegram_config.update({
            "token": "123456789:abcdefghijklmnopqrstuvwxyz0123456789",
            "bot_username": "nokk_test_bot",
            "authorized_chats": ["42"],
            "offset": 0,
        })
        app.telegram_conversations.clear()

    def tearDown(self):
        app.telegram_config.clear()
        app.telegram_config.update(self.saved_config)
        app.telegram_conversations.clear()
        app.telegram_conversations.update(self.saved_conversations)
        app.planner["tasks"][:] = self.saved_tasks

    def _send(self, text):
        update = {
            "update_id": 7,
            "message": {
                "chat": {"id": 42, "type": "private"},
                "from": {"id": 42},
                "text": text,
            },
        }
        with patch("app._send_telegram_message") as send_message:
            app._handle_telegram_update(update)
        send_message.assert_called_once()
        return send_message.call_args.args[2]

    def test_nuova_command_clears_the_telegram_chat(self):
        app.telegram_conversations["42"] = [
            {"role": "user", "content": "ciao"},
            {"role": "assistant", "content": "ciao a te"},
        ]
        reply = self._send("/nuova")
        self.assertIn("Chat azzerata", reply)
        self.assertEqual(app.telegram_conversations.get("42", []), [])

    def test_compiti_lists_only_open_assignments_in_date_order(self):
        today = app._local_now().date()
        soon = today + datetime.timedelta(days=2)
        later = today + datetime.timedelta(days=20)
        app.planner["tasks"][:] = [
            {
                "id": "a" * 32,
                "title": "Verifica di matematica",
                "due_date": later.isoformat(),
                "completed": False,
            },
            {
                "id": "b" * 32,
                "title": "Interrogazione di storia",
                "due_date": soon.isoformat(),
                "completed": False,
            },
            {
                "id": "c" * 32,
                "title": "Compito di latino",
                "due_date": None,
                "completed": False,
            },
            {
                "id": "d" * 32,
                "title": "Relazione consegnata",
                "due_date": today.isoformat(),
                "completed": True,
            },
        ]
        reply = self._send("/compiti")
        lines = reply.splitlines()
        soon_label = app.TELEGRAM_WEEKDAYS[soon.weekday()]
        later_label = f"{later.day} {app.TELEGRAM_MONTHS[later.month - 1]}"
        first = lines.index(f"• Interrogazione di storia — {soon_label}")
        second = lines.index(f"• Verifica di matematica — {later_label}")
        self.assertLess(first, second)
        self.assertIn("Senza scadenza:", lines)
        self.assertIn("• Compito di latino", lines)
        self.assertNotIn("Relazione consegnata", reply)

    def test_compiti_labels_today_and_tomorrow(self):
        today = app._local_now().date().isoformat()
        tomorrow = (app._local_now().date() + datetime.timedelta(days=1)).isoformat()
        app.planner["tasks"][:] = [
            {
                "id": "a" * 32,
                "title": "Esercizi di fisica",
                "due_date": today,
                "completed": False,
            },
            {
                "id": "b" * 32,
                "title": "Parafrasi",
                "due_date": tomorrow,
                "completed": False,
            },
        ]
        reply = self._send("/compiti")
        self.assertIn("• Esercizi di fisica — oggi", reply)
        self.assertIn("• Parafrasi — domani", reply)

    def test_compiti_is_empty_when_nothing_is_open(self):
        app.planner["tasks"][:] = []
        reply = self._send("/compiti")
        self.assertIn("Nessun compito o verifica aperta", reply)

    def test_settimana_alias_is_gone(self):
        names = [item["command"] for item in app.TELEGRAM_BOT_COMMANDS]
        self.assertNotIn("settimana", names)


class WeatherConfigTests(unittest.TestCase):
    def test_weather_settings_are_validated(self):
        with self.assertRaises(ValueError):
            app.validate_config(
                "openai", "gpt-4o-mini", "key",
                weather_enabled=True, weather_city="  ",
            )
        with self.assertRaises(ValueError):
            app.validate_config(
                "openai", "gpt-4o-mini", "key", alerts_disk_percent=99.5,
            )
        saved = app.validate_config(
            "openai", "gpt-4o-mini", "key",
            weather_enabled=True,
            weather_city="  Milano  ",
            alerts_enabled=True,
            alerts_disk_percent=85,
            alerts_memory_percent=90,
        )
        self.assertEqual(saved["weather_city"], "Milano")
        self.assertTrue(saved["weather_enabled"])
        self.assertTrue(saved["alerts_enabled"])
        self.assertEqual(saved["alerts_disk_percent"], 85)


class GoogleCalendarToolTests(unittest.TestCase):
    CLIENT_ID = "123456-nokk.apps.googleusercontent.com"
    CLIENT_SECRET = "segreto-client"

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.addCleanup(self._restore)
        app.GOOGLE_CALENDAR_FILE = Path(self.directory.name) / "google_calendar.json"
        self._restore()
        app.GOOGLE_CALENDAR_FILE.unlink(missing_ok=True)
        with app.google_calendar_lock:
            app.google_calendar_config.clear()
            app.google_calendar_config.update(app.default_google_calendar())
            app.google_oauth_states.clear()
            app.google_access_token_cache["token"] = None
            app.google_access_token_cache["expires_at"] = 0.0

    def _restore(self):
        with app.google_calendar_lock:
            app.google_calendar_config.clear()
            app.google_calendar_config.update(app.default_google_calendar())
            app.google_oauth_states.clear()
            app.google_access_token_cache["token"] = None
            app.google_access_token_cache["expires_at"] = 0.0

    def save_credentials(self):
        app.update_google_calendar_settings({
            "client_id": self.CLIENT_ID,
            "client_secret": self.CLIENT_SECRET,
            "calendar_id": "primary",
        })

    def start_flow(self):
        url = app.google_oauth_start("http://127.0.0.1:8000/oauth/google/callback")
        query = dict(parse_qsl(urlsplit(url).query))
        return url, query

    def test_status_does_not_expose_the_secret(self):
        self.save_credentials()
        status = app.google_calendar_status("http://localhost/callback")
        self.assertTrue(status["configured"])
        self.assertFalse(status["connected"])
        self.assertNotIn("client_secret", status)
        self.assertNotIn("refresh_token", status)
        self.assertEqual(status["client_id"], self.CLIENT_ID)
        self.assertEqual(status["redirect_uri"], "http://localhost/callback")

    def test_oauth_start_builds_a_google_consent_url(self):
        self.save_credentials()
        url, query = self.start_flow()
        self.assertTrue(url.startswith(app.GOOGLE_OAUTH_AUTH_URL))
        self.assertEqual(query["client_id"], self.CLIENT_ID)
        self.assertEqual(query["scope"], app.GOOGLE_CALENDAR_SCOPE)
        self.assertEqual(query["access_type"], "offline")
        self.assertEqual(query["response_type"], "code")
        self.assertEqual(
            query["redirect_uri"],
            "http://127.0.0.1:8000/oauth/google/callback",
        )
        self.assertIn(query["state"], app.google_oauth_states)

    def test_oauth_start_requires_credentials(self):
        with self.assertRaises(ValueError):
            app.google_oauth_start("http://127.0.0.1:8000/oauth/google/callback")

    def test_callback_stores_the_refresh_token_once(self):
        self.save_credentials()
        _, query = self.start_flow()
        payload = {
            "access_token": "access",
            "refresh_token": "refresh",
            "expires_in": 3600,
        }
        with patch("app.urlopen", return_value=FakeResponse(payload)) as call:
            status = app.google_oauth_complete(
                "codice", query["state"],
                "http://127.0.0.1:8000/oauth/google/callback",
            )
        self.assertTrue(status["connected"])
        body = call.call_args.args[0].data.decode("utf-8")
        self.assertIn("grant_type=authorization_code", body)
        self.assertIn("code=codice", body)
        saved = json.loads(app.GOOGLE_CALENDAR_FILE.read_text(encoding="utf-8"))
        self.assertEqual(saved["refresh_token"], "refresh")
        with self.assertRaises(ValueError):
            app.google_oauth_complete(
                "codice", query["state"],
                "http://127.0.0.1:8000/oauth/google/callback",
            )

    def test_changing_the_client_credentials_disconnects(self):
        self.save_credentials()
        with app.google_calendar_lock:
            app.google_calendar_config["refresh_token"] = "refresh"
        app.update_google_calendar_settings({"client_secret": "nuovo-segreto"})
        status = app.google_calendar_status("http://localhost/callback")
        self.assertFalse(status["connected"])

    def test_list_events_uses_the_calendar_api(self):
        with app.google_calendar_lock:
            app.google_calendar_config.update({
                "client_id": self.CLIENT_ID,
                "client_secret": self.CLIENT_SECRET,
                "refresh_token": "refresh",
            })
        token_payload = {"access_token": "access", "expires_in": 3600}
        events_payload = {"items": [{
            "id": "abc_123",
            "summary": "Dentista",
            "start": {"dateTime": "2026-11-06T09:00:00+01:00"},
            "end": {"dateTime": "2026-11-06T10:00:00+01:00"},
            "location": "Studio",
            "htmlLink": "https://calendar.google.com/event?eid=abc",
        }]}
        with patch(
            "app.urlopen",
            side_effect=[FakeResponse(token_payload), FakeResponse(events_payload)],
        ) as call:
            result = app.execute_app_tool("google_calendar", {
                "action": "list",
                "time_min": "2026-11-06T00:00",
                "time_max": "2026-11-07T00:00",
                "max_results": 5,
            })
        self.assertTrue(result["ok"])
        self.assertEqual(result["calendar"], "primary")
        self.assertEqual(result["events"], [{
            "id": "abc_123",
            "title": "Dentista",
            "start": "2026-11-06T09:00:00+01:00",
            "end": "2026-11-06T10:00:00+01:00",
            "all_day": False,
            "location": "Studio",
            "description": "",
            "html_link": "https://calendar.google.com/event?eid=abc",
            "calendar": "primary",
        }])
        api_request = call.call_args_list[1].args[0]
        self.assertIn("/calendars/primary/events", api_request.full_url)
        self.assertIn("singleEvents=true", api_request.full_url)
        self.assertIn("timeMin=2026-11-06T00", api_request.full_url)
        headers = {key.lower(): value for key, value in api_request.header_items()}
        self.assertEqual(headers["authorization"], "Bearer access")

    def test_create_event_defaults_to_one_hour(self):
        with app.google_calendar_lock:
            app.google_calendar_config.update({
                "client_id": self.CLIENT_ID,
                "client_secret": self.CLIENT_SECRET,
                "refresh_token": "refresh",
            })
        token_payload = {"access_token": "access", "expires_in": 3600}
        created = {
            "id": "nuovo_1",
            "summary": "Riunione",
            "start": {"dateTime": "2026-11-06T15:00:00+01:00"},
            "end": {"dateTime": "2026-11-06T16:00:00+01:00"},
        }
        with patch(
            "app.urlopen",
            side_effect=[FakeResponse(token_payload), FakeResponse(created)],
        ) as call:
            result = app.execute_app_tool("google_calendar", {
                "action": "create",
                "title": "Riunione",
                "start": "2026-11-06T15:00",
                "description": "Sala 2",
            })
        self.assertEqual(result["event"]["title"], "Riunione")
        body = json.loads(call.call_args_list[1].args[0].data.decode("utf-8"))
        self.assertEqual(body["summary"], "Riunione")
        self.assertEqual(body["description"], "Sala 2")
        self.assertTrue(body["start"]["dateTime"].startswith("2026-11-06T15:00"))
        self.assertTrue(body["end"]["dateTime"].startswith("2026-11-06T16:00"))

    def test_delete_event_validates_the_identifier(self):
        with self.assertRaises(ValueError):
            app.google_calendar_delete("../../altro")
        with app.google_calendar_lock:
            app.google_calendar_config.update({
                "client_id": self.CLIENT_ID,
                "client_secret": self.CLIENT_SECRET,
                "refresh_token": "refresh",
            })
        token_payload = {"access_token": "access", "expires_in": 3600}
        with patch(
            "app.urlopen",
            side_effect=[FakeResponse(token_payload), FakeResponse({})],
        ) as call:
            result = app.google_calendar_delete("abc_123")
        self.assertEqual(result, {"ok": True, "id": "abc_123"})
        self.assertEqual(call.call_args_list[1].args[0].get_method(), "DELETE")

    def test_tool_reports_when_calendar_is_not_connected(self):
        with self.assertRaises(RuntimeError) as raised:
            app.execute_app_tool("google_calendar", {"action": "list"})
        self.assertIn("non è collegato", str(raised.exception))

    def test_authorization_rejection_is_explained(self):
        with app.google_calendar_lock:
            app.google_calendar_config.update({
                "client_id": self.CLIENT_ID,
                "client_secret": self.CLIENT_SECRET,
                "refresh_token": "refresh",
            })
        error = HTTPError(
            "https://oauth2.googleapis.com/token", 400, "Bad Request", {},
            io.BytesIO(json.dumps({
                "error": "invalid_grant",
                "error_description": "Token has been expired or revoked.",
            }).encode("utf-8")),
        )
        with patch("app.urlopen", side_effect=error):
            with self.assertRaises(RuntimeError) as raised:
                app.google_calendar_access_token()
        self.assertIn("revocato", str(raised.exception))


class WebSearchToolTests(unittest.TestCase):
    def setUp(self):
        app.SEARCH_CACHE.clear()

    def test_search_falls_back_to_bing_when_duckduckgo_is_blocked(self):
        challenge = FakeStatusHtmlResponse(
            "<html><body>Please complete the following challenge</body></html>",
            status=202,
        )
        target = base64.urlsafe_b64encode(
            b"https://example.com/roma"
        ).decode("utf-8")
        bing_page = f"""
        <ol id="b_results">
          <li class="b_algo" data-id iid=SERP.1>
            <h2><a target="_blank" href="https://www.bing.com/ck/a?!&amp;&amp;p=abc&amp;u=a1{target}&amp;ntb=1">
              Meteo <strong>Roma</strong>
            </a></h2>
            <div class="b_caption"><p>Sole e 24 gradi.</p></div>
          </li>
          <li class="b_algo" data-id iid=SERP.2>
            <h2><a href="https://www.example.org/altro">Altro risultato</a></h2>
            <p>Secondo estratto.</p>
          </li>
        </ol>
        """
        with (
            patch.multiple(
                app, EXA_API_KEY="", TAVILY_API_KEY="", SERPER_API_KEY="",
            ),
            patch(
                "app.urlopen",
                side_effect=[
                    challenge, FakeHtmlResponse("<html></html>"),
                    FakeHtmlResponse(bing_page),
                ],
            ) as search_call,
        ):
            result = app.execute_app_tool("web_search", {
                "query": " meteo Roma ",
                "num_results": 3,
            })
        self.assertEqual(result["provider"], "bing")
        self.assertEqual(result["results"], [
            {
                "title": "Meteo Roma",
                "url": "https://example.com/roma",
                "snippet": "Sole e 24 gradi.",
            },
            {
                "title": "Altro risultato",
                "url": "https://www.example.org/altro",
                "snippet": "Secondo estratto.",
            },
        ])
        bing_request = search_call.call_args_list[2].args[0]
        self.assertTrue(bing_request.full_url.startswith(app.BING_SEARCH_URL))
        self.assertIn("q=meteo+Roma", bing_request.full_url)

    def test_search_reports_antibot_challenge_when_nothing_answers(self):
        challenge = FakeStatusHtmlResponse("<html>challenge</html>", status=202)
        with (
            patch.multiple(
                app, EXA_API_KEY="", TAVILY_API_KEY="", SERPER_API_KEY="",
            ),
            patch(
                "app.urlopen",
                side_effect=[challenge] + [FakeHtmlResponse("<html></html>")] * 4,
            ),
            patch("app.time.sleep"),
        ):
            with self.assertRaises(RuntimeError) as raised:
                app.execute_app_tool("web_search", {"query": "meteo Roma"})
        self.assertIn("anti-bot", str(raised.exception))
        self.assertIn("Bing", str(raised.exception))

    def test_bing_retries_another_variant_when_first_answer_is_empty(self):
        challenge = FakeStatusHtmlResponse("<html>challenge</html>", status=202)
        empty_page = FakeHtmlResponse("<html>Non sono disponibili risultati</html>")
        result_page = FakeHtmlResponse("""
        <ol id="b_results">
          <li class="b_algo">
            <h2><a href="https://example.com/roma">Meteo Roma</a></h2>
            <p>Sole e 24 gradi.</p>
          </li>
        </ol>
        """)
        with (
            patch.multiple(
                app, EXA_API_KEY="", TAVILY_API_KEY="", SERPER_API_KEY="",
            ),
            patch(
                "app.urlopen",
                side_effect=[
                    challenge, empty_page, empty_page, result_page,
                ],
            ) as search_call,
            patch("app.time.sleep") as sleep,
        ):
            result = app.execute_app_tool("web_search", {"query": "meteo Roma"})
        self.assertEqual(result["provider"], "bing")
        self.assertEqual(result["results"][0]["url"], "https://example.com/roma")
        self.assertEqual(search_call.call_count, 4)
        second_bing = search_call.call_args_list[3].args[0].full_url
        self.assertIn("cc=IT", second_bing)
        sleep.assert_called_once()

    def test_bing_uses_rss_endpoint_when_html_stays_empty(self):
        challenge = FakeStatusHtmlResponse("<html>challenge</html>", status=202)
        empty_page = FakeHtmlResponse("<html>Non sono disponibili risultati</html>")
        rss = FakeHtmlResponse(
            '<?xml version="1.0" encoding="utf-8" ?>'
            '<rss version="2.0"><channel><title>Bing: meteo Roma</title>'
            '<item><title>Meteo Roma</title><link>https://example.com/roma</link>'
            '<description>Sole &amp; 24 gradi.</description></item>'
            '</channel></rss>'
        )
        with (
            patch.multiple(
                app, EXA_API_KEY="", TAVILY_API_KEY="", SERPER_API_KEY="",
            ),
            patch(
                "app.urlopen",
                side_effect=[challenge, empty_page, empty_page, empty_page, rss],
            ) as search_call,
            patch("app.time.sleep"),
        ):
            result = app.execute_app_tool("web_search", {"query": "meteo Roma"})
        self.assertEqual(result["provider"], "bing")
        self.assertEqual(result["results"], [{
            "title": "Meteo Roma",
            "url": "https://example.com/roma",
            "snippet": "Sole & 24 gradi.",
        }])
        self.assertIn("format=rss", search_call.call_args_list[4].args[0].full_url)

    def test_search_falls_back_to_wikipedia_when_every_engine_is_blocked(self):
        challenge = FakeStatusHtmlResponse("<html>challenge</html>", status=202)
        empty_page = FakeHtmlResponse("<html>Non sono disponibili risultati</html>")
        payload = {
            "query": {"search": [{
                "title": "Roma",
                "snippet": '<span class="searchmatch">Roma</span> è la capitale.',
            }]},
        }
        with (
            patch.multiple(
                app, EXA_API_KEY="", TAVILY_API_KEY="", SERPER_API_KEY="",
            ),
            patch(
                "app.urlopen",
                side_effect=[
                    challenge, empty_page, empty_page, empty_page,
                    empty_page, FakeResponse(payload),
                ],
            ) as search_call,
            patch("app.time.sleep"),
        ):
            result = app.execute_app_tool("web_search", {"query": "meteo Roma"})
        self.assertEqual(result["provider"], "wikipedia")
        self.assertEqual(result["results"], [{
            "title": "Roma",
            "url": "https://it.wikipedia.org/wiki/Roma",
            "snippet": "Roma è la capitale.",
        }])
        self.assertIn("notizie aggiornate", result["note"])
        self.assertIn(
            "it.wikipedia.org", search_call.call_args_list[5].args[0].full_url,
        )

    def test_unexpected_provider_error_does_not_stop_the_chain(self):
        page = FakeHtmlResponse("""
        <ol id="b_results">
          <li class="b_algo">
            <h2><a href="https://example.com/roma">Meteo Roma</a></h2>
            <p>Sole e 24 gradi.</p>
          </li>
        </ol>
        """)
        with (
            patch.multiple(
                app, EXA_API_KEY="test-exa", TAVILY_API_KEY="", SERPER_API_KEY="",
            ),
            patch("app._exa_search", side_effect=KeyError("results")),
            patch(
                "app.urlopen",
                side_effect=[
                    FakeHtmlResponse("<html></html>"),
                    FakeHtmlResponse("<html></html>"),
                    page,
                ],
            ),
            patch("app.time.sleep"),
        ):
            result = app.execute_app_tool("web_search", {"query": "meteo Roma"})
        self.assertEqual(result["provider"], "bing")
        self.assertEqual(result["results"][0]["url"], "https://example.com/roma")

    def test_search_works_without_any_api_key(self):
        page = """
        <div class="result">
          <a class="result__a"
             href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.com%2Froma">
            Meteo Roma
          </a>
          <a class="result__snippet">Sole e 24 gradi.</a>
        </div>
        """
        with (
            patch.multiple(
                app, EXA_API_KEY="", TAVILY_API_KEY="", SERPER_API_KEY="",
            ),
            patch("app.urlopen", return_value=FakeHtmlResponse(page)) as search_call,
        ):
            result = app.execute_app_tool("web_search", {
                "query": " meteo Roma ",
                "num_results": 3,
            })
        self.assertEqual(result["provider"], "duckduckgo")
        self.assertEqual(result["results"], [{
            "title": "Meteo Roma",
            "url": "https://example.com/roma",
            "snippet": "Sole e 24 gradi.",
        }])
        request = search_call.call_args.args[0]
        self.assertEqual(request.full_url, app.DUCKDUCKGO_SEARCH_URL)
        self.assertIn(b"q=meteo+Roma", request.data)

    def test_repeated_query_is_served_from_the_cache(self):
        page = """
        <div class="result">
          <a class="result__a"
             href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.com%2Ftorino">
            Meteo Torino
          </a>
          <a class="result__snippet">Sole e 22 gradi.</a>
        </div>
        """
        with (
            patch.multiple(
                app, EXA_API_KEY="", TAVILY_API_KEY="", SERPER_API_KEY="",
            ),
            patch("app.urlopen", return_value=FakeHtmlResponse(page)) as search_call,
        ):
            first = app.execute_app_tool("web_search", {"query": "meteo Torino"})
            second = app.execute_app_tool("web_search", {"query": "  meteo   Torino "})
        self.assertEqual(search_call.call_count, 1)
        self.assertEqual(first["results"], second["results"])
        self.assertIn("non ripetuta", second["note"].lower())

    def test_search_uses_exa_when_key_is_configured(self):
        payload = {
            "results": [{
                "title": "Meteo Roma",
                "url": "https://example.com/roma",
                "text": "Sole e 24 gradi.",
            }],
        }
        with (
            patch.multiple(
                app, EXA_API_KEY="test-exa", TAVILY_API_KEY="", SERPER_API_KEY="",
            ),
            patch("app.urlopen", return_value=FakeResponse(payload)) as search_call,
        ):
            result = app.execute_app_tool("web_search", {
                "query": " meteo Roma ",
                "num_results": 3,
            })
        self.assertEqual(result["provider"], "exa")
        self.assertEqual(result["results"][0]["url"], "https://example.com/roma")
        request = search_call.call_args.args[0]
        self.assertEqual(request.full_url, app.EXA_SEARCH_URL)
        headers = {key.lower(): value for key, value in request.header_items()}
        self.assertEqual(headers["x-api-key"], "test-exa")
        self.assertEqual(json.loads(request.data)["query"], "meteo Roma")

    def test_search_falls_back_to_yahoo_when_other_engines_are_blocked(self):
        challenge = FakeStatusHtmlResponse("<html>challenge</html>", status=202)
        yahoo_page = """
        <ol>
          <li><div class="dd algo algo-sr relsrch richAlgo">
            <div class="compTitle">
              <a href="https://r.search.yahoo.com/_ylt=abc/RV=2/RE=1/RO=10/RU=https%3a%2f%2fexample.com%2froma/RK=2/RS=x">
                <h3 class="title"><span>Meteo Roma</span></h3>
              </a>
            </div>
            <div class="compText aAbs">
              <p><span>Oggi</span> Sole e 24 gradi.</p>
            </div>
          </div></li>
        </ol>
        """
        with (
            patch.multiple(
                app, EXA_API_KEY="", TAVILY_API_KEY="", SERPER_API_KEY="",
            ),
            patch(
                "app.urlopen",
                side_effect=[challenge, FakeHtmlResponse(yahoo_page)],
            ) as search_call,
        ):
            result = app.execute_app_tool("web_search", {"query": "meteo Roma"})
        self.assertEqual(result["provider"], "yahoo")
        self.assertEqual(result["results"], [{
            "title": "Meteo Roma",
            "url": "https://example.com/roma",
            "snippet": "Oggi Sole e 24 gradi.",
        }])
        self.assertTrue(
            search_call.call_args_list[1].args[0].full_url.startswith(
                app.YAHOO_SEARCH_URL
            )
        )

    def test_bing_results_for_another_query_are_rejected(self):
        challenge = FakeStatusHtmlResponse("<html>challenge</html>", status=202)
        empty_page = FakeHtmlResponse("<html></html>")
        unrelated_page = FakeHtmlResponse("""
        <ol id="b_results">
          <li class="b_algo">
            <h2><a href="https://www.toyota.it/">Toyota Motor Italia</a></h2>
            <p>Gamma Toyota e promozioni.</p>
          </li>
        </ol>
        """)
        empty_rss = FakeHtmlResponse(
            '<?xml version="1.0" encoding="utf-8" ?>'
            "<rss version=\"2.0\"><channel><title>Bing</title></channel></rss>"
        )
        wiki = FakeResponse({"query": {"search": [{
            "title": "Roma",
            "snippet": "Roma è la capitale d'Italia.",
        }]}})
        with (
            patch.multiple(
                app, EXA_API_KEY="", TAVILY_API_KEY="", SERPER_API_KEY="",
            ),
            patch(
                "app.urlopen",
                side_effect=[
                    challenge, empty_page, unrelated_page, unrelated_page,
                    empty_rss, wiki,
                ],
            ),
            patch("app.time.sleep"),
        ):
            result = app.execute_app_tool("web_search", {"query": "meteo Roma"})
        self.assertEqual(result["provider"], "wikipedia")
        self.assertEqual(result["results"][0]["url"], "https://it.wikipedia.org/wiki/Roma")

    def test_search_validates_query_and_result_count(self):
        for arguments in (
            {"query": ""},
            {"query": "x" * (app.MAX_SEARCH_QUERY_LENGTH + 1)},
            {"query": "ok", "num_results": 0},
            {"query": "ok", "num_results": app.MAX_SEARCH_RESULTS + 1},
        ):
            with self.subTest(arguments=arguments):
                with self.assertRaises(ValueError):
                    app.execute_app_tool("web_search", arguments)


class WorldViewTests(unittest.TestCase):
    def setUp(self):
        app.world_cache.clear()

    def test_world_tool_is_offered_to_the_assistant(self):
        tool = next(
            item for item in app.APP_TOOLS if item["name"] == "world_view"
        )
        action = tool["parameters"]["properties"]["action"]
        self.assertNotIn("enum", action)
        for name in ("images", "planes", "webcams"):
            self.assertIn(name, action["description"])

    def test_images_use_commons_thumbnails(self):
        payload = {"query": {"pages": {
            "2": {"index": 2, "title": "File:Skyline.png", "imageinfo": [
                {"url": "https://upload.example/skyline.png"},
            ]},
            "1": {"index": 1, "title": "File:Duomo_di_Milano.jpg", "imageinfo": [
                {"thumburl": "https://thumb.example/duomo.jpg",
                 "descriptionurl": "https://commons.example/duomo"},
            ]},
        }}}
        with patch("app._world_json", return_value=payload):
            result = app.world_view({"action": "images", "query": "duomo milano"})
        items = result["view"]["items"]
        self.assertEqual([item["caption"] for item in items],
                         ["Duomo di Milano", "Skyline"])
        self.assertEqual(items[0]["link"], "https://commons.example/duomo")
        self.assertIn("2 immagini", result["reply"])

    def test_planes_are_sorted_by_distance(self):
        payload = {"ac": [
            {"hex": "aaa111", "flight": "FAR1", "lat": 45.9, "lon": 9.4,
             "alt_baro": 30000, "gs": 700, "t": "A320"},
            {"hex": "bbb222", "flight": "NEAR1", "lat": 45.47, "lon": 9.19,
             "alt_baro": 12000, "gs": 400, "t": "B738"},
            {"hex": "ccc333", "flight": "GROUND", "lat": 45.46,
             "lon": 9.19, "alt_baro": "ground"},
        ]}
        place = {"name": "Milano", "country": "IT", "latitude": 45.4642,
                 "longitude": 9.19}
        with patch("app.world_city", return_value=place), patch(
            "app._world_json", return_value=payload
        ):
            result = app.world_view({"action": "planes", "city": "Milano"})
        items = result["view"]["items"]
        callsigns = [item["callsign"] for item in items]
        self.assertLess(callsigns.index("NEAR1"), callsigns.index("FAR1"))
        self.assertEqual(result["view"]["count"], 3)
        near = next(item for item in items if item["callsign"] == "NEAR1")
        self.assertEqual(near["altitude_ft"], 12000)  # readsb already sends feet
        ground = next(item for item in items if item["callsign"] == "GROUND")
        self.assertIsNone(ground["altitude_ft"])
        self.assertIn("3 aerei", result["reply"])

    def test_planes_fall_back_to_opensky(self):
        opensky = {"states": [[
            "abc123", "TEST1 ", "Italy", 0, 0, 9.19, 45.47, 9000.0, False,
            200.0, 90.0, None, None, 9100.0, "1000", False, 0,
        ]]}
        requested = []

        def fake_json(url, parameters=None, headers=None, timeout=15):
            requested.append(url)
            if "opensky" in url:
                return opensky
            raise RuntimeError("rete assente")

        place = {"name": "Milano", "country": "IT", "latitude": 45.4642,
                 "longitude": 9.19}
        with patch("app.world_city", return_value=place), patch(
            "app._world_json", side_effect=fake_json
        ):
            result = app.world_view({"action": "planes"})
        self.assertEqual(result["view"]["count"], 1)
        self.assertEqual(result["view"]["items"][0]["callsign"], "TEST1")
        self.assertTrue(any("opensky" in url for url in requested))

    def test_webcams_embed_the_live_map(self):
        place = {"name": "Roma", "country": "IT", "latitude": 41.9,
                 "longitude": 12.5}
        with patch("app.world_city", return_value=place), patch.dict(
            os.environ, {"WINDY_WEBCAMS_KEY": ""}
        ):
            result = app.world_view({"action": "webcams", "city": "Roma"})
        view = result["view"]
        self.assertTrue(view["embed"].startswith("https://embed.windy.com"))
        self.assertIn("lat=41.9000", view["embed"])
        self.assertIn("webcams", view["link"])
        self.assertEqual(view["items"], [])

    def test_world_view_rejects_an_unknown_action(self):
        with self.assertRaises(ValueError):
            app.world_view({"action": "tutto"})

    def test_a_city_is_required(self):
        with patch.dict(app.config, {"weather_city": ""}):
            with self.assertRaises(ValueError):
                app.world_city("")


class GodsEyeTests(unittest.TestCase):
    def setUp(self):
        app.godseye_cache.update({"at": 0.0, "tools": None})

    def test_action_maps_to_a_gods_eye_view_tool(self):
        place = {"name": "Milano", "country": "IT", "latitude": 45.46,
                 "longitude": 9.19}
        calls = []

        def fake_rpc(method, params, timeout=30):
            calls.append((method, params))
            return {
                "structuredContent": {
                    "summary": "3 aerei sopra Milano",
                    "url": "http://localhost:4173/?view=milano",
                },
                "content": [{"type": "text", "text": "3 aerei sopra Milano"}],
            }

        with patch("app.world_city", return_value=place), patch(
            "app._godseye_rpc", side_effect=fake_rpc
        ):
            result = app.godseye_request({"action": "planes", "city": "Milano"})
        self.assertEqual(result["tool"], "aircraft_in_area")
        self.assertEqual(calls[-1][0], "tools/call")
        self.assertEqual(
            calls[-1][1]["arguments"],
            {
                "area": {
                    "lat": 45.46,
                    "lon": 9.19,
                    "radius_km": app.WORLD_PLANE_RADIUS_KM,
                },
            },
        )
        self.assertEqual(result["view"]["kind"], "godseye")
        self.assertEqual(result["view"]["place"], "Milano")
        self.assertIn("3 aerei", result["reply"])

    def test_point_actions_send_a_location_instead_of_an_area(self):
        place = {"name": "Milano", "country": "IT", "latitude": 45.46,
                 "longitude": 9.19}
        calls = []

        def fake_rpc(method, params, timeout=30):
            calls.append((method, params))
            return {"structuredContent": {"summary": "12 satelliti"}}

        with patch("app.world_city", return_value=place), patch(
            "app._godseye_rpc", side_effect=fake_rpc
        ):
            result = app.godseye_request({"action": "satellites", "city": "Milano"})
        self.assertEqual(result["tool"], "satellites_overhead")
        self.assertEqual(
            calls[-1][1]["arguments"], {"location": {"lat": 45.46, "lon": 9.19}}
        )

    def test_earthquakes_need_no_city(self):
        with patch("app.world_city") as place, patch(
            "app._godseye_rpc",
            return_value={"structuredContent": {"summary": "2 terremoti"}},
        ):
            result = app.godseye_request({"action": "earthquakes"})
        place.assert_not_called()
        self.assertEqual(result["tool"], "get_earthquakes")
        self.assertEqual(result["view"]["url"], "")

    def test_the_summary_is_read_from_the_text_payload(self):
        result = {
            "content": [{"type": "text", "text": json.dumps({
                "summary": "1 satellite",
                "data": {"url": "http://localhost:4173/sat"},
            })}],
        }
        summary, data = app._godseye_payload(result)
        self.assertEqual(summary, "1 satellite")
        self.assertEqual(data["url"], "http://localhost:4173/sat")

    def test_unknown_action_is_rejected(self):
        with self.assertRaises(ValueError):
            app.godseye_request({"action": "tutto"})

    def test_the_panel_only_tool_is_not_forwarded(self):
        with self.assertRaises(ValueError):
            app.godseye_call("panel_request", {})

    def test_a_stopped_globe_says_how_to_start_it(self):
        with patch("app.urlopen", side_effect=OSError("connessione rifiutata")):
            with self.assertRaises(RuntimeError) as raised:
                app.godseye_call("aircraft_in_area", {"area": {"place": "Milano"}})
        self.assertIn("npm run dev", str(raised.exception))


class ToolLimitTests(unittest.TestCase):
    CONFIG = {"provider": "openai", "model": "gpt-test", "api_key": "chiave"}

    def test_final_answer_is_requested_without_tools(self):
        payload = {"choices": [{"message": {"content": "Ecco cosa ho trovato."}}]}
        with patch("app.urlopen", return_value=FakeResponse(payload)) as request_call:
            reply = app._final_answer_without_tools(self.CONFIG, [], None)
        self.assertEqual(reply, "Ecco cosa ho trovato.")
        body = json.loads(request_call.call_args.args[0].data)
        self.assertFalse(body.get("tools"))

    def test_final_answer_falls_back_when_the_provider_fails(self):
        with patch("app.urlopen", side_effect=OSError("rete assente")):
            reply = app._final_answer_without_tools(self.CONFIG, [], None)
        self.assertEqual(reply, app.TOOL_LIMIT_REPLY)


if __name__ == "__main__":
    unittest.main()
