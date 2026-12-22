import re
import unittest

import user_memory


class FakeApp:
    def run_chat_job(self, *_args, **_kwargs):
        raise AssertionError("chat job should not run in this test")


class FakeHandler:
    _user_memory_installed = False

    def do_GET(self):
        raise AssertionError("GET should not run in this test")

    def do_POST(self):
        raise AssertionError("POST should not run in this test")

    def _require_authentication(self):
        return True

    def _read_json(self):
        return {"action": "save", "memories": ["Preferisco risposte brevi."]}

    def _send_json(self, status, payload):
        self.status = status
        self.payload = payload


class UserMemoryErrorTests(unittest.TestCase):
    def test_save_failure_returns_a_reference_code(self):
        def save_memories(_memories):
            raise RuntimeError("database unavailable")

        user_memory.install(FakeApp(), FakeHandler, lambda: [], save_memories)
        handler = FakeHandler()
        handler.path = "/api/memory"

        handler.do_POST()

        self.assertEqual(handler.status, 500)
        self.assertIn("Impossibile salvare la memoria", handler.payload["error"])
        self.assertRegex(handler.payload["error_id"], re.compile(r"^[a-f0-9]{8}$"))

class MemoryRelevanceTests(unittest.TestCase):
    def test_a_short_memory_is_returned_unchanged(self):
        facts = ["Mangio vegetariano.", "Studio fisica."]
        selected = user_memory.select_relevant_memories(
            facts, [{"role": "user", "content": "Come procede fisica?"}]
        )
        self.assertEqual(selected, facts)

    def test_a_long_memory_keeps_the_facts_closest_to_the_request(self):
        facts = [f"Cosa numero {index} su argomento {index}." for index in range(30)]
        facts.append("Il mio progetto si chiama NOKK.")
        selected = user_memory.select_relevant_memories(
            facts, [{"role": "user", "content": "Come procede il progetto NOKK?"}]
        )
        self.assertLessEqual(len(selected), user_memory.MEMORY_RELEVANCE_LIMIT)
        self.assertIn("Il mio progetto si chiama NOKK.", selected)

    def test_the_latest_user_message_drives_the_selection(self):
        facts = [f"Fatto {index} sul tema {index}." for index in range(25)]
        facts.append("Uso Debian sul portatile.")
        facts.append("Il gatto si chiama Nocciola.")
        selected = user_memory.select_relevant_memories(
            facts,
            [
                {"role": "user", "content": "Parliamo del gatto"},
                {"role": "assistant", "content": "Certo."},
                {"role": "user", "content": "Che sistema uso sul portatile?"},
            ],
        )
        self.assertIn("Uso Debian sul portatile.", selected)
        self.assertNotIn("Il gatto si chiama Nocciola.", selected)


class MemoryEditTests(unittest.TestCase):
    def test_add_replace_and_remove_a_habit(self):
        updated, fact = user_memory.edit_memory_facts(
            [], "add", "  Preferisce   messaggi brevi. "
        )
        self.assertEqual(updated, ["Preferisce messaggi brevi."])
        self.assertEqual(fact, "Preferisce messaggi brevi.")
        same, _ = user_memory.edit_memory_facts(
            updated, "add", "preferisce messaggi brevi."
        )
        self.assertEqual(same, updated)
        replaced, _ = user_memory.edit_memory_facts(
            updated,
            "replace",
            "Preferisce messaggi brevi e informali.",
            "Preferisce messaggi brevi.",
        )
        self.assertEqual(replaced, ["Preferisce messaggi brevi e informali."])
        removed, gone = user_memory.edit_memory_facts(
            replaced, "remove", "messaggi brevi e informali"
        )
        self.assertEqual(removed, [])
        self.assertEqual(gone, "Preferisce messaggi brevi e informali.")

    def test_explicit_commands_replace_or_remove_and_auto_learn_adds_new_habits(self):
        updated, note = user_memory.apply_user_message_to_memory(
            [],
            "hey nock, ricordati che di solito la sera guardo anime con Vivaldi in fullscreen",
        )
        self.assertEqual(
            updated,
            ["di solito la sera guardo anime con Vivaldi in fullscreen"],
        )
        self.assertIn("salvata", note)
        # Una frase detta naturalmente non sostituisce un fatto esistente.
        updated, note = user_memory.apply_user_message_to_memory(
            updated, "hey nock, la sera di solito guardo anime con Vivaldi in fullscreen"
        )
        self.assertIn("già nella memoria", note)
        self.assertEqual(
            updated,
            ["di solito la sera guardo anime con Vivaldi in fullscreen"],
        )
        # Un comando esplicito può aggiornarlo.
        updated, note = user_memory.apply_user_message_to_memory(
            updated, "hey nock, impara che la sera di solito guardo anime con Crunchyroll"
        )
        self.assertEqual(
            updated,
            ["la sera di solito guardo anime con Crunchyroll"],
        )
        self.assertIn("salvata", note)
        # Abitudine nuova detta naturalmente: viene aggiunta.
        updated, note = user_memory.apply_user_message_to_memory(
            updated, "hey nock, la mattina di solito bevo caffè amaro"
        )
        self.assertIn("la mattina di solito bevo caffè amaro", updated)
        self.assertIn("Abitudine salvata", note)
        self.assertEqual(len(updated), 2)
        updated, note = user_memory.apply_user_message_to_memory(
            updated, "hey nock, impara che preferisco messaggi brevi e con lo slang"
        )
        self.assertIn("preferisco messaggi brevi e con lo slang", updated)
        updated, note = user_memory.apply_user_message_to_memory(
            updated, "hey nock, dimentica che preferisco messaggi brevi e con lo slang"
        )
        self.assertNotIn("preferisco messaggi brevi e con lo slang", updated)
        self.assertIn("eliminata", note)

    def test_only_clear_habits_are_saved_automatically(self):
        for text, expected in (
            (
                "hey nock, la mattina di solito bevo caffè amaro",
                "la mattina di solito bevo caffè amaro",
            ),
            (
                "hey nock, ogni giorno apro Spotify alle sette",
                "ogni giorno apro Spotify alle sette",
            ),
            (
                "hey nock, sai che di solito scrivo sempre a Franz la sera?",
                "di solito scrivo sempre a Franz la sera",
            ),
            (
                "hey nock, preferisco messaggi brevi e con lo slang",
                "preferisco messaggi brevi e con lo slang",
            ),
            (
                "hey nock, non mi piace il caffè amaro",
                "non mi piace il caffè amaro",
            ),
        ):
            with self.subTest(text=text):
                updated, note = user_memory.apply_user_message_to_memory([], text)
                self.assertEqual(updated, [expected])
                self.assertIn("salvata", note)

    def test_vague_or_impersonal_sentences_are_not_saved(self):
        for text in (
            "hey nock, spesso guardo anime con Vivaldi",
            "hey nock, di solito piove d'inverno",
            "hey nock, ogni giorno il treno è in ritardo",
            "hey nock, la sera guardo anime con Vivaldi",
            "hey nock, ieri sera ho guardato un film",
            "hey nock, non è vero",
        ):
            with self.subTest(text=text):
                self.assertIsNone(user_memory.extract_habit_fact(text))
        updated, note = user_memory.apply_user_message_to_memory(
            [], "hey nock, spesso guardo anime con Vivaldi"
        )
        self.assertEqual(updated, [])
        self.assertIn("non è stata salvata", note)

    def test_a_wrong_habit_can_be_corrected(self):
        memories = [
            "di solito la sera guardo anime con Vivaldi in fullscreen",
            "la mattina di solito bevo caffè amaro",
        ]
        updated, note = user_memory.apply_user_message_to_memory(
            memories, "hey nock, non è vero che la sera guardo anime"
        )
        self.assertEqual(updated, ["la mattina di solito bevo caffè amaro"])
        self.assertIn("correzione", note.lower())
        updated, note = user_memory.apply_user_message_to_memory(
            updated,
            "hey nock, non è vero che la mattina bevo caffè amaro, bevo tè verde",
        )
        self.assertEqual(updated, ["bevo tè verde"])
        self.assertIn("sostituita", note)
        unchanged, note = user_memory.apply_user_message_to_memory(
            updated, "non è vero che gioco a tennis ogni giorno"
        )
        self.assertEqual(unchanged, updated)
        self.assertIn("nessuna abitudine", note)
        self.assertIsNone(
            user_memory.apply_user_message_to_memory(
                [], "non è vero che gioco a tennis ogni giorno"
            )
        )
        many = [
            "ogni giorno guardo anime la sera",
            "ogni giorno guardo anime la mattina",
        ]
        updated, note = user_memory.apply_user_message_to_memory(
            many, "non è vero che ogni giorno guardo anime"
        )
        self.assertEqual(updated, many)
        self.assertIn("Più informazioni", note)

    def test_ordinary_messages_are_not_saved_as_habits(self):
        for text in (
            "hey nock, ricordati di chiamare Marco domani",
            "hey nock, cosa sai delle mie abitudini?",
            "hey nock, a chi scrivo più spesso?",
            "hey nock, che ore sono?",
            "hey nock, scrivi a Franz che stasera non posso venire",
        ):
            with self.subTest(text=text):
                self.assertIsNone(
                    user_memory.apply_user_message_to_memory([], text)
                )
        self.assertIsNone(
            user_memory.extract_habit_fact("come stai oggi?")
        )

    def test_limits_and_missing_facts_are_reported(self):
        with self.assertRaises(ValueError):
            user_memory.edit_memory_facts([], "add", "x" * 501)
        with self.assertRaises(ValueError):
            user_memory.edit_memory_facts(["Uno"], "remove", "assente")
        full = [
            f"Fatto {index}" for index in range(user_memory.MAX_MEMORY_FACTS)
        ]
        with self.assertRaises(ValueError):
            user_memory.edit_memory_facts(full, "add", "Nuovo fatto")


class ChatJobModeTests(unittest.TestCase):
    def test_the_memory_wrapper_forwards_the_chat_mode(self):
        calls = []

        class Recorder:
            def run_chat_job(self, *args, **kwargs):
                calls.append((args, kwargs))
                return "ok"

        class Handler(FakeHandler):
            _user_memory_installed = False

        recorder = Recorder()
        user_memory.install(
            recorder,
            Handler,
            lambda: ["Preferisco risposte brevi."],
            lambda _memories: None,
        )
        config = {
            "provider": "openai",
            "model": "gpt-4o-mini",
            "api_key": "chiave-di-prova",
            "base_url": "",
            "system_prompt": "",
        }
        result = recorder.run_chat_job(
            "job-id",
            [{"role": "user", "content": "Scrivi una funzione."}],
            config,
            "code",
        )
        self.assertEqual(result, "ok")
        args, kwargs = calls[0]
        forwarded = kwargs.get("mode", args[3] if len(args) > 3 else None)
        self.assertEqual(forwarded, "code")


if __name__ == "__main__":
    unittest.main()
