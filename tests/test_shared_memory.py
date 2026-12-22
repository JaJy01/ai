import unittest

import shared_memory


def make_store():
    records = []

    def loader():
        return list(records)

    def saver(values):
        records[:] = values

    return records, loader, saver


class SharedMemoryCrudTests(unittest.TestCase):
    def test_a_memory_has_id_text_and_date(self):
        records, loader, saver = make_store()
        result = shared_memory.add_memory(loader, saver, "  Preferisco risposte brevi. ")
        memory = result["memory"]
        self.assertRegex(memory["id"], r"^[a-f0-9]{32}$")
        self.assertEqual(memory["text"], "Preferisco risposte brevi.")
        self.assertIsInstance(memory["created_at"], float)
        self.assertEqual(records, [memory])

    def test_a_duplicate_is_not_saved_twice(self):
        _records, loader, saver = make_store()
        shared_memory.add_memory(loader, saver, "Il mio progetto si chiama NOKK.")
        duplicate = shared_memory.add_memory(
            loader, saver, "il mio progetto si chiama nokk."
        )
        self.assertTrue(duplicate["already_saved"])
        self.assertEqual(len(duplicate["memories"]), 1)

    def test_update_keeps_id_and_creation_date(self):
        _records, loader, saver = make_store()
        created = shared_memory.add_memory(loader, saver, "Franz usa Windows.")[
            "memory"
        ]
        updated = shared_memory.update_memory(
            loader, saver, created["id"], "Franz usa Debian e Windows.",
            now=created["created_at"] + 100,
        )["memory"]
        self.assertEqual(updated["id"], created["id"])
        self.assertEqual(updated["created_at"], created["created_at"])
        self.assertGreater(updated["updated_at"], created["updated_at"])
        self.assertEqual(len(shared_memory.validate_records(loader())), 1)

    def test_update_cannot_create_a_duplicate(self):
        _records, loader, saver = make_store()
        first = shared_memory.add_memory(loader, saver, "Primo ricordo.")["memory"]
        shared_memory.add_memory(loader, saver, "Secondo ricordo.")
        with self.assertRaises(ValueError):
            shared_memory.update_memory(loader, saver, first["id"], "Secondo ricordo.")

    def test_forget_by_id_and_by_text(self):
        _records, loader, saver = make_store()
        first = shared_memory.add_memory(loader, saver, "Primo ricordo.")["memory"]
        shared_memory.add_memory(loader, saver, "Secondo ricordo.")
        shared_memory.forget_memory(loader, saver, memory_id=first["id"])
        self.assertEqual(
            [item["text"] for item in loader()], ["Secondo ricordo."]
        )
        shared_memory.forget_memory(loader, saver, text="secondo ricordo.")
        self.assertEqual(loader(), [])
        with self.assertRaises(ValueError):
            shared_memory.forget_memory(loader, saver, "Non esiste.")


class SharedMemorySecretTests(unittest.TestCase):
    def test_secrets_are_refused(self):
        _records, loader, saver = make_store()
        for text in (
            "La mia password: ciao1234",
            "api_key=sk-abcdefghijklmnopqrstuvwxyz",
            "Token: ghp_abcdefghijklmnopqrstuvwxyz012345",
            "-----BEGIN RSA PRIVATE KEY-----",
        ):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    shared_memory.add_memory(loader, saver, text)
        self.assertEqual(loader(), [])

    def test_normal_preferences_are_not_mistaken_for_secrets(self):
        self.assertFalse(
            shared_memory.looks_like_secret("Preferisco risposte brevi in italiano.")
        )
        self.assertFalse(
            shared_memory.looks_like_secret("Uso un gestore di password.")
        )


class SharedMemoryContextTests(unittest.TestCase):
    def setUp(self):
        self._records, self.loader, self.saver = make_store()

    def test_an_empty_memory_adds_no_context(self):
        self.assertEqual(shared_memory.build_memory_context([], 16000), "")

    def test_context_stays_inside_the_budget(self):
        for index in range(80):
            shared_memory.add_memory(
                self.loader, self.saver,
                f"Ricordo numero {index} con un testo lungo per occupare spazio.",
            )
        context = shared_memory.build_memory_context(
            self.loader(), context_token_budget=2000
        )
        self.assertIn("Memoria a lungo termine", context)
        budget = shared_memory.memory_context_budget(2000)
        self.assertLessEqual(len(context) // 4, budget + 50)

    def test_the_newest_memories_win_when_space_runs_out(self):
        for index in range(60):
            shared_memory.add_memory(
                self.loader, self.saver,
                f"Ricordo {index} " + "x" * 300,
            )
        chosen = shared_memory.select_memories_for_context(self.loader(), 4000)
        self.assertTrue(chosen)
        self.assertLess(len(chosen), 60)
        self.assertIn("Ricordo 59", " ".join(item["text"] for item in chosen))

    def test_records_are_validated_and_deduplicated(self):
        clean = shared_memory.validate_records([
            {"id": "a" * 32, "text": "Uno.", "created_at": 10, "updated_at": 10},
            {"id": "b" * 32, "text": "uno.", "created_at": 20, "updated_at": 20},
            {"id": "bad", "text": "Non valido."},
            "testo",
        ])
        self.assertEqual(len(clean), 1)
        self.assertEqual(clean[0]["text"], "Uno.")


class FakeApp:
    def run_chat_job(self, *_args, **_kwargs):
        raise AssertionError("chat job should not run in this test")


class FakeHandler:
    _shared_memory_installed = False

    def __init__(self):
        self.status = None
        self.payload = None
        self.body = {}

    def do_GET(self):
        raise AssertionError("GET should not run in this test")

    def do_POST(self):
        raise AssertionError("POST should not run in this test")

    def _require_permission(self, _permission):
        return True

    def _read_json(self):
        return self.body

    def _send_json(self, status, payload):
        self.status = status
        self.payload = payload


class SharedMemoryApiTests(unittest.TestCase):
    def setUp(self):
        FakeHandler._shared_memory_installed = False
        self.records, self.loader, self.saver = make_store()
        self.app = FakeApp()
        shared_memory.install(self.app, FakeHandler, self.loader, self.saver)

    def handler(self, path, body=None):
        handler = FakeHandler()
        handler.path = path
        handler.body = body or {}
        return handler

    def test_post_save_then_get_lists_the_memory(self):
        post = self.handler("/api/memories", {
            "action": "save", "text": "Franz sviluppa NOKK.",
        })
        post.do_POST()
        self.assertEqual(post.status, 200)
        memory = post.payload["memory"]
        self.assertRegex(memory["id"], r"^[a-f0-9]{32}$")
        get = self.handler("/api/memories")
        get.do_GET()
        self.assertEqual(get.status, 200)
        self.assertEqual(get.payload["memories"][0]["text"], "Franz sviluppa NOKK.")

    def test_put_updates_and_delete_removes(self):
        created = shared_memory.add_memory(
            self.loader, self.saver, "Testo vecchio."
        )["memory"]
        put = self.handler("/api/memories", {
            "id": created["id"], "text": "Testo nuovo.",
        })
        put.do_PUT()
        self.assertEqual(put.status, 200)
        self.assertEqual(self.records[0]["text"], "Testo nuovo.")
        delete = self.handler(f"/api/memories?id={created['id']}")
        delete.do_DELETE()
        self.assertEqual(delete.status, 200)
        self.assertEqual(self.records, [])

    def test_a_secret_returns_400(self):
        post = self.handler("/api/memories", {
            "action": "save", "text": "La mia password: segreta123",
        })
        post.do_POST()
        self.assertEqual(post.status, 400)
        self.assertIn("segreti", post.payload["error"])

    def test_a_missing_memory_returns_400(self):
        put = self.handler("/api/memories", {"id": "a" * 32, "text": "Nuovo."})
        put.do_PUT()
        self.assertEqual(put.status, 400)


class ChatInjectionTests(unittest.TestCase):
    def setUp(self):
        FakeHandler._shared_memory_installed = False

    def test_memories_are_added_to_the_system_prompt(self):
        records = []

        class Recorder:
            def run_chat_job(self, job_id, messages, active_config, mode=None):
                return active_config

        app = Recorder()

        def saver(values):
            records[:] = values

        shared_memory.install(app, FakeHandler, lambda: list(records), saver)
        created = shared_memory.add_memory(
            lambda: list(records), saver,
            "Il progetto principale di Franz è NOKK.",
        )["memory"]
        self.assertEqual(created["text"], "Il progetto principale di Franz è NOKK.")
        config = {"system_prompt": "Istruzioni.", "context_token_budget": 8000}
        result = app.run_chat_job("job", [{"role": "user", "content": "Ciao"}], config)
        self.assertIn("Istruzioni.", result["system_prompt"])
        self.assertIn("NOKK", result["system_prompt"])
        self.assertIn("Memoria a lungo termine", result["system_prompt"])

    def test_secrets_are_never_saved(self):
        with self.assertRaises(ValueError):
            shared_memory.add_memory(
                lambda: [], lambda _values: None, "password=abc12345",
            )


if __name__ == "__main__":
    unittest.main()
