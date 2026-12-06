import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from no0bz_production_studio import prompt_assistant as pa  # noqa: E402
from no0bz_production_studio.errors import StudioError  # noqa: E402
from no0bz_production_studio.settings_store import SettingsStore  # noqa: E402
from no0bz_production_studio.translate import ollama_chat  # noqa: E402


class AssistTests(unittest.TestCase):
    def test_protocol_note_only_when_text_unchanged(self):
        applied = {"text": "a red cup", "kind": "assist", "original": "eine rote Tasse", "provider": "llm", "translator": "opus-mt",
                   "llm_model": "qwen3:8b", "version": pa.ASSIST_VERSION, "evil": {"x": 1}}
        note = pa.protocol_note(applied, " a red cup ")
        self.assertEqual(note["llm_model"], "qwen3:8b")
        self.assertEqual(note["original"], "eine rote Tasse")
        self.assertNotIn("evil", note)
        self.assertIsNone(pa.protocol_note(applied, "a red cup, edited"))   # Text danach geaendert -> kein Vermerk
        self.assertIsNone(pa.protocol_note(None, "a red cup"))
        self.assertEqual(pa.assist("a cup", "qwen", [], False)["version"], pa.ASSIST_VERSION)

    def test_german_detection_and_label_normalising(self):
        self.assertTrue(pa.looks_german("Die Puppe steht in der Küche"))
        self.assertFalse(pa.looks_german("The person stands in a kitchen"))
        self.assertEqual(pa.normalize_labels("Bild 1 und picture 2", "h3image"), "Picture 1 und Picture 2")
        self.assertEqual(pa.normalize_labels("Picture 1 plays", "qwen"), "image 1 plays")

    def test_translation_fixups(self):
        self.assertEqual(pa.fix_translation("Die Puppe", "The doll plays"), "The puppet plays")
        self.assertEqual(pa.fix_translation("Schlagzeug", "a drum in the corner"), "a drum kit in the corner")

    def test_rules_filter_words_and_notes(self):
        r = pa.assist("A cinematic, dramatic close-up of image 1 playing the bass next to image 2", "qwen",
                      [{"role": "character"}, {"role": "character"}], False)
        self.assertNotIn("cinematic", r["improved"].lower())
        self.assertTrue(any("Filter-Woerter" in c for c in r["changes"]))
        self.assertTrue(any("Kamera-LoRA" in n for n in r["notes"]))
        self.assertTrue(any("ausdruecklich zu" in n for n in r["notes"]))

    def test_translate_and_llm_hooks(self):
        r = pa.assist("Die Puppe aus Bild 1 steht in der Küche.", "h3image", [{"role": "character"}], False,
                      translate=lambda t: "The doll from picture 1 stands in the kitchen.",
                      llm=lambda s, u: "The puppet from Picture 1 stands in a plain kitchen, flat daylight.")
        self.assertEqual(r["provider"], "llm")
        self.assertIn("Picture 1", r["improved"])
        self.assertIn("puppet", r["translated"])

    def test_llm_failure_falls_back(self):
        def boom(s, u):
            raise RuntimeError("aus")
        r = pa.assist("A kitchen", "qwen", [], False, llm=boom)
        self.assertEqual((r["provider"], r["improved"]), ("rules", "A kitchen"))
        self.assertTrue(any("Sprachmodell nicht verfuegbar" in n for n in r["notes"]))


class SettingsLlmTests(unittest.TestCase):
    def test_ollama_only_local(self):
        st = SettingsStore(Path(tempfile.mkdtemp()) / "s.json")
        with self.assertRaises(StudioError):
            st.update({"ollama_url": "http://example.com:11434"})
        with self.assertRaises(StudioError):
            st.update({"llm_provider": "openai"})
        r = st.update({"llm_provider": "ollama", "ollama_url": "http://127.0.0.1:11434/", "ollama_model": "qwen2.5:3b"})
        self.assertEqual((r["llm_provider"], r["ollama_url"]), ("ollama", "http://127.0.0.1:11434"))
        with self.assertRaises(StudioError):
            ollama_chat("http://evil.example", "m", "s", "u")


if __name__ == "__main__":
    unittest.main()
