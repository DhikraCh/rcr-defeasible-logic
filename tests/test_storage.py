import tempfile
import unittest
from pathlib import Path

from core import storage
from core.extensions import compute_extensions
from core.theory import Theory, TheoryError

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"
EXPECTED = {"mockup": 1, "tweety": 1, "tweety_penguin": 1, "tweety_seminormal": 1,
            "two_extensions": 2, "nixon": 2, "no_extension": 0, "final_check": 1}


class TestStorage(unittest.TestCase):
    def test_roundtrip(self):
        t = Theory()
        t.add_fact("Quaker(nixon)")
        t.add_fact("Republican(nixon)")
        t.add_default("Quaker(x) : Pacifist(x) / Pacifist(x)")
        t.add_default("Republican(x) : ~Pacifist(x) / ~Pacifist(x)")
        r = compute_extensions(t)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "t.json"
            storage.save_json(t, path, r)
            t2, _ = storage.load_json(path)
        self.assertEqual([str(f) for f in t.world], [str(f) for f in t2.world])
        self.assertEqual([str(x) for x in t.defaults], [str(x) for x in t2.defaults])
        self.assertEqual(len(compute_extensions(t2).extensions), 2)

    def test_empty_prerequisite_roundtrip(self):
        t = Theory()
        t.add_default(": A / ~A")
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "t.json"
            storage.save_json(t, path)
            t2, _ = storage.load_json(path)
        self.assertEqual(len(t2.defaults), 1)

    def test_bad_json(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "bad.json"
            path.write_text("{ pas du json", encoding="utf-8")
            with self.assertRaises(TheoryError):
                storage.load_json(path)

    def test_text_import(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "t.txt"
            path.write_text("# monde\no\np -> o\n\no : v / v\n", encoding="utf-8")
            t, _ = storage.load_text(path)
        self.assertEqual((len(t.world), len(t.defaults)), (2, 1))

    def test_text_import_error_has_line_number(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "t.txt"
            path.write_text("o\np &\n", encoding="utf-8")
            with self.assertRaises(TheoryError) as ctx:
                storage.load_text(path)
        self.assertIn("Ligne 2", str(ctx.exception))

    def test_all_examples(self):
        for name, count in EXPECTED.items():
            t, _ = storage.load_json(EXAMPLES / f"{name}.json")
            self.assertEqual(len(compute_extensions(t).extensions), count, name)


if __name__ == "__main__":
    unittest.main()