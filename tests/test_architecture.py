"""Guardrail strutturali: impediscono al monolite di ricrescere."""

import ast
import json
import unittest
from pathlib import Path

import app
import tool_registry


ROOT = Path(__file__).resolve().parent.parent
# Ratchet: abbassare quando app.py si riduce, mai alzare senza una ragione.
MAX_APP_LINES = 7_200
MAX_FUNCTION_LINES = 350
LEAF_MODULES = (
    "attachments.py",
    "bot_pipelines.py",
    "bot_routes.py",
    "nokk_workspace.py",
    "bots.py",
    "env_service.py",
    "home_assistant_service.py",
    "cicada_service.py",
    "image_service.py",
    "camera_service.py",
    "chat_context.py",
    "config_service.py",
    "globe_service.py",
    "google_calendar.py",
    "http_get.py",
    "http_post.py",
    "machine.py",
    "planner_model.py",
    "provider_service.py",
    "search_service.py",
    "telegram_service.py",
    "tool_registry.py",
    "weather_service.py",
    "web_static.py",
)


class ArchitectureTests(unittest.TestCase):
    def test_app_py_stays_small(self):
        lines = (ROOT / "app.py").read_text(encoding="utf-8").splitlines()
        self.assertLessEqual(
            len(lines), MAX_APP_LINES,
            f"app.py è cresciuto a {len(lines)} righe: estrai in un modulo.",
        )

    def test_leaf_modules_do_not_import_app(self):
        for name in LEAF_MODULES:
            source = (ROOT / name).read_text(encoding="utf-8")
            tree = ast.parse(source)
            imports = [
                node for node in ast.walk(tree)
                if isinstance(node, (ast.Import, ast.ImportFrom))
                and (
                    (isinstance(node, ast.Import)
                     and any(alias.name == "app" for alias in node.names))
                    or (isinstance(node, ast.ImportFrom)
                        and node.module == "app")
                )
            ]
            self.assertEqual(imports, [], f"{name} importa app: usa il runtime iniettato.")

    def test_no_function_is_a_new_monolith(self):
        tree = ast.parse((ROOT / "app.py").read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                size = node.end_lineno - node.lineno + 1
                self.assertLessEqual(
                    size, MAX_FUNCTION_LINES,
                    f"{node.name} ha {size} righe: spezzala in fasi.",
                )

    def test_tool_registry_exposes_the_expected_tools(self):
        expected = {
            "claude_plugin", "control_machine", "world_view", "godseye", "cicada",
            "save_timetable", "get_app_data", "manage_planner_item",
            "list_repository_files", "read_repository_file",
            "create_pull_request", "web_search", "google_search",
            "google_calendar", "home_assistant", "generate_image",
            "fetch_url", "manage_workflow", "export_file",
            "remember_fact", "forget_fact", "ask_bot", "local_apps",
            "manage_user_memory", "desktop_control",
            "save_memory", "update_memory", "forget_memory", "list_memories",
        }
        self.assertEqual(set(tool_registry.TOOL_HANDLERS), expected)

    def test_public_functions_still_live_on_app(self):
        for name in (
            "run_chat_job", "execute_app_tool", "build_provider_request",
            "validate_config", "compact_chat_messages", "control_machine",
            "globe_data", "camera_probe", "fetch_weather", "web_search",
        ):
            self.assertTrue(callable(getattr(app, name)), name)


class MobileAppTests(unittest.TestCase):
    """L'app installabile sul telefono ha ciò che serve a un'app vera."""

    def manifest(self):
        path = ROOT / "web" / "manifest.webmanifest"
        return json.loads(path.read_text(encoding="utf-8"))

    def test_manifest_installs_standalone_with_shortcuts(self):
        manifest = self.manifest()
        self.assertEqual(manifest["display"], "standalone")
        self.assertEqual(manifest["start_url"], "/")
        self.assertEqual(manifest["scope"], "/")
        self.assertIn("standalone", manifest["display_override"])
        shortcuts = {item["url"] for item in manifest["shortcuts"]}
        self.assertIn("/?new=1", shortcuts)
        self.assertIn("/?view=bots", shortcuts)
        for icon in manifest["icons"]:
            self.assertTrue((ROOT / "web" / icon["src"].lstrip("/")).is_file())

    def test_manifest_accepts_shares_from_other_phone_apps(self):
        share = self.manifest()["share_target"]
        self.assertEqual(share["action"], "/?share=1")
        self.assertEqual(share["method"], "GET")
        self.assertEqual(
            share["params"],
            {"title": "title", "text": "text", "url": "url"},
        )

    def test_index_declares_the_phone_app(self):
        html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        self.assertIn("viewport-fit=cover", html)
        self.assertIn('name="apple-mobile-web-app-capable"', html)
        self.assertIn('name="apple-mobile-web-app-title"', html)
        self.assertIn('href="/manifest.webmanifest"', html)

    def test_styles_respect_the_phone_safe_areas(self):
        css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
        self.assertIn("env(safe-area-inset-top)", css)
        self.assertIn("env(safe-area-inset-bottom)", css)

    def test_shared_text_prefills_the_chat(self):
        source = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
        self.assertIn("function applyIncomingLink()", source)
        self.assertIn('params.get("text")', source)
        self.assertIn('params.get("url")', source)
        self.assertIn('params.get("view")', source)
        self.assertNotIn("applyAskLink", source)
