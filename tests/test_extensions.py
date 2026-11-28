import unittest

from core.theory import Theory, TheoryError
from core.extensions import compute_extensions, format_trace


def make(world, defaults):
    t = Theory()
    for w in world:
        t.add_fact(w)
    for d in defaults:
        t.add_default(d)
    return t


class TestExtensions(unittest.TestCase):
    def test_no_default(self):
        r = compute_extensions(make(["p"], []))
        self.assertEqual(len(r.extensions), 1)

    def test_tweety_flies(self):                      # exemple 1
        r = compute_extensions(make(["Bird(tweety)"],
                                    ["Bird(x) : Flies(x) / Flies(x)"]))
        self.assertEqual(len(r.extensions), 1)
        self.assertTrue(r.query("Flies(tweety)").sceptical)

    def test_tweety_penguin(self):                    # exemple 2
        r = compute_extensions(make(
            ["Bird(tweety)", "Penguin(tweety)", "Penguin(x) -> ~Flies(x)"],
            ["Bird(x) : Flies(x) / Flies(x)"]))
        self.assertEqual(len(r.extensions), 1)
        self.assertFalse(r.query("Flies(tweety)").credulous)
        self.assertTrue(r.query("~Flies(tweety)").sceptical)

    def test_two_extensions(self):                    # exemple 3
        r = compute_extensions(make(["A"], ["A : B / C", "A : ~C / ~B"]))
        self.assertEqual(len(r.extensions), 2)
        q = r.query("C")
        self.assertFalse(q.sceptical)
        self.assertTrue(q.credulous)
        self.assertTrue(r.query("C | ~B").sceptical)
        self.assertEqual(r.query("B").level, 4)
        self.assertEqual(r.query("A").level, 1)

    def test_nixon(self):                             # exemple 4
        r = compute_extensions(make(
            ["Quaker(nixon)", "Republican(nixon)"],
            ["Quaker(x) : Pacifist(x) / Pacifist(x)",
             "Republican(x) : ~Pacifist(x) / ~Pacifist(x)"]))
        self.assertEqual(len(r.extensions), 2)
        q = r.query("Pacifist(nixon)")
        self.assertFalse(q.sceptical)
        self.assertTrue(q.credulous)
        self.assertEqual(len(q.containing), 1)

    def test_no_extension(self):                      # diapo 20
        r = compute_extensions(make([], [": A / ~A"]))
        self.assertEqual(len(r.extensions), 0)
        q = r.query("A")
        self.assertTrue(q.sceptical)                  # trivialement
        self.assertFalse(q.credulous)

    def test_final_check(self):                       # diapo 21
        r = compute_extensions(make([], [": A / B", ": C / ~A"]))
        self.assertEqual(len(r.extensions), 1)
        self.assertTrue(r.query("~A").sceptical)
        self.assertFalse(r.query("B").credulous)

    def test_inconsistent_world(self):
        r = compute_extensions(make(["p", "~p"], ["p : q / q"]))
        self.assertEqual(len(r.extensions), 1)
        self.assertFalse(r.extensions[0].consistent)

    def test_query_must_be_closed(self):
        r = compute_extensions(make(["Bird(tweety)"], []))
        with self.assertRaises(TheoryError):
            r.query("Bird(x)")

    def test_trace_mentions_blocked_default(self):
        r = compute_extensions(make(
            ["Quaker(nixon)", "Republican(nixon)"],
            ["Quaker(x) : Pacifist(x) / Pacifist(x)",
             "Republican(x) : ~Pacifist(x) / ~Pacifist(x)"]))
        text = format_trace(r.extensions[0])
        self.assertIn("bloqué", text)


if __name__ == "__main__":
    unittest.main()