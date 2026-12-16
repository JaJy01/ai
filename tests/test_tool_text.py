import tempfile
import unittest
from pathlib import Path

import app
import local_apps_service
import tool_registry
import tool_text
from tests.test_local_apps import make_runtime


class ToolTextTests(unittest.TestCase):
    def test_wrapped_values_are_cleaned(self):
        self.assertEqual(
            tool_text.strip_tags("<value#26558398>install\n</value#26558398>"),
            "install",
        )
        self.assertEqual(
            tool_text.strip_tags("</value#x>\n  ls -la\n"), "ls -la"
        )
        self.assertEqual(tool_text.strip_tags("ls -la > out.txt"), "ls -la > out.txt")
        self.assertEqual(
            tool_text.strip_tags("echo ok <value#a177552c\nls"),
            "echo ok \nls",
        )
        self.assertEqual(tool_text.strip_tags("ls</value#a177552c"), "ls")
        self.assertEqual(
            app.execute_terminal_command(
                "echo ok <value#a177552c", Path(tempfile.gettempdir())
            )["output"].strip(),
            "ok",
        )
        cleaned = tool_text.clean_args({
            "action": "<value#a>install</value#a>",
            "source": " <value#b>owner/repo\n</value#b>",
            "args": ["<value#c>--stdio</value#c>", 3],
        })
        self.assertEqual(cleaned["action"], "install")
        self.assertEqual(cleaned["source"], "owner/repo")
        self.assertEqual(cleaned["args"], ["--stdio", 3])

    def test_terminal_runs_command_without_protocol_tags(self):
        with tempfile.TemporaryDirectory() as directory:
            result = app.execute_terminal_command(
                "<value#abc>echo ciao\n</value#abc>", Path(directory)
            )
        self.assertEqual(result["exit_code"], 0)
        self.assertEqual(result["output"].strip(), "ciao")

    def test_local_apps_arguments_lose_protocol_tags(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            runtime, _saved = make_runtime(root / "nokk")
            result = local_apps_service.run_action(
                runtime, {
                    "action": "<value#a>register</value#a>",
                    "port": "<value#b>8767</value#b>",
                    "name": "<value#c>vikunja\n</value#c>",
                },
            )
        self.assertEqual(result["name"], "vikunja")
        self.assertEqual(result["port"], 8767)

    def test_choice_values_with_tags_are_normalized(self):
        self.assertEqual(
            tool_text.normalize_choice(
                "<value#a>PLANES\n</value#a>", ("images", "planes")
            ),
            "planes",
        )
        self.assertIsNone(
            tool_text.normalize_choice("<value#a>boh</value#a>", ("list",))
        )
        normalized = tool_registry._normalize_arguments(
            "control_machine", {
                "action": "<value#a>volume_up</value#a>",
                "operation": "<value#b>PLAY-PAUSE\n</value#b>",
            },
        )
        self.assertEqual(normalized["action"], "volume_up")
        self.assertEqual(normalized["operation"], "play-pause")
        planner = tool_registry._normalize_arguments(
            "manage_planner_item", {
                "section": "<value#a>TASKS</value#a>",
                "action": "create",
                "recurrence": {
                    "frequency": "<value#b>WEEKLY\n</value#b>",
                },
            },
        )
        self.assertEqual(planner["section"], "tasks")
        self.assertEqual(planner["recurrence"]["frequency"], "weekly")
        image = tool_registry._normalize_arguments(
            "generate_image", {"size": "<value#a>1024x1536</value#a>"}
        )
        self.assertEqual(image["size"], "1024x1536")
        self.assertEqual(
            [
                item for item in app.APP_TOOLS
                if "enum" in str(item["parameters"])
            ],
            [],
        )

    def test_tool_registry_cleans_arguments_for_all_tools(self):
        with tempfile.TemporaryDirectory() as directory:
            runtime, _saved = make_runtime(Path(directory) / "nokk")
            result = app.execute_app_tool(
                "local_apps",
                {
                    "action": "<value#a>register</value#a>",
                    "port": "<value#b>8768</value#b>",
                    "name": "<value#c>vikunja\n</value#c>",
                },
            )
        self.assertEqual(result["name"], "vikunja")
        self.assertEqual(result["port"], 8768)


if __name__ == "__main__":
    unittest.main()
