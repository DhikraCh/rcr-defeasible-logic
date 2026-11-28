import unittest

from core.theory import Theory, TheoryError, parse_default
from core.grounding import ground_defaults, ground_world, world_is_consistent


class TestParseDefault(unittest.TestCase):
    def test_normal(self):
        d, warnings = parse_default("Bird(x) : Flies(x) / Flies(x)")
        self.assertEqual(str(d), "Bird(x) : Flies(x) / Flies(x)")
        self.assertEqual(warnings, [])

    def test_commas_inside_predicates(self):
        d, _ = parse_default("a : P(x,y), Q / r")
        self.assertEqual(len(d.justifications), 2)

    def test_empty_prerequisite(self):
        d, _ = parse_default(": A / ~A")
        self.assertIsNone(d.prerequisite)

    def test_missing_separators(self):
        for bad in ["a b / c", "a : b c", "a / b : c", "a : b / c / d"]:
            with self.assertRaises(TheoryError, msg=bad):
                parse_default(bad)

    def test_bad_formula_in_part(self):
        for bad in ["a & : b / c", "a : b & / c", "a : b / "]:
            with self.assertRaises(TheoryError, msg=bad):
                parse_default(bad)

    def test_inconsistent_justification_warns(self):
        _, warnings = parse_default("a : x & ~x / b")
        self.assertEqual(len(warnings), 1)


class TestGrounding(unittest.TestCase):
    def test_open_default_instances(self):
        t = Theory()
        t.add_fact("Bird(tweety)")
        t.add_fact("Bird(polly)")
        t.add_default("Bird(x) : Flies(x) / Flies(x)")
        labels = {d.label for d in ground_defaults(t)}
        self.assertEqual(labels, {"d1[x=tweety]", "d1[x=polly]"})

    def test_closed_default_unchanged(self):
        t = Theory()
        t.add_fact("a")
        t.add_default("a : b / c")
        self.assertEqual([d.label for d in ground_defaults(t)], ["d1"])

    def test_open_formula_in_world(self):
        t = Theory()
        t.add_fact("Penguin(tweety)")
        t.add_fact("Bird(polly)")
        t.add_fact("Penguin(x) -> ~Flies(x)")
        self.assertEqual(len(ground_world(t)), 4)  

    def test_world_consistency(self):
        t = Theory()
        t.add_fact("p")
        self.assertTrue(world_is_consistent(t))
        t.add_fact("~p")
        self.assertFalse(world_is_consistent(t))

    def test_duplicates_rejected(self):
        t = Theory()
        t.add_fact("p")
        with self.assertRaises(TheoryError):
            t.add_fact("p")


if __name__ == "__main__":
    unittest.main()