import unittest

from core.formula import parse, FormulaError
from core.reasoner import entails, is_consistent


class TestFormula(unittest.TestCase):
    def test_print(self):
        self.assertEqual(str(parse("p -> o")), "(p -> o)")

    def test_precedence(self):         
        self.assertEqual(str(parse("a | b & c")), "(a | (b & c))")

    def test_predicate(self):
        self.assertEqual(str(parse("Bird(tweety) & ~Flies(tweety)")),
                         "(Bird(tweety) & ~Flies(tweety))")

    def test_unicode(self):
        self.assertEqual(str(parse("p ⊃ ¬q")), "(p -> ~q)")

    def test_errors(self):
        for bad in ["p &", "(p", "p q", "", "-> p", "P(x"]:
            with self.assertRaises(FormulaError, msg=bad):
                parse(bad)


class TestReasoner(unittest.TestCase):
    def test_modus_ponens(self):
        W = [parse("p"), parse("p -> q")]
        self.assertTrue(entails(W, parse("q")))

    def test_not_entailed(self):
        self.assertFalse(entails([parse("p")], parse("q")))

    def test_inconsistent(self):
        self.assertFalse(is_consistent([parse("x & ~x")]))

    def test_consistent(self):
        self.assertTrue(is_consistent([parse("p"), parse("q -> ~p")]))

    def test_slide_example(self):     
        W = [parse("Bird(tweety)"), parse("Penguin(tweety)"),
             parse("Penguin(tweety) -> ~Flies(tweety)")]
        self.assertTrue(entails(W, parse("~Flies(tweety)")))


if __name__ == "__main__":
    unittest.main()