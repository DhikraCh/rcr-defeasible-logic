
import re
from dataclasses import dataclass


class FormulaError(Exception):
    pass


VARIABLES = {"x", "y", "z"}


# Noeuds
@dataclass(frozen=True)
class Atom:
    name: str
    args: tuple = ()

    def __str__(self):
        if not self.args:
            return self.name
        return f"{self.name}({','.join(self.args)})"


@dataclass(frozen=True)
class Not:
    sub: object

    def __str__(self):
        return f"~{self.sub}"


@dataclass(frozen=True)
class And:
    left: object
    right: object

    def __str__(self):
        return f"({self.left} & {self.right})"


@dataclass(frozen=True)
class Or:
    left: object
    right: object

    def __str__(self):
        return f"({self.left} | {self.right})"


@dataclass(frozen=True)
class Implies:
    left: object
    right: object

    def __str__(self):
        return f"({self.left} -> {self.right})"


@dataclass(frozen=True)
class Iff:
    left: object
    right: object

    def __str__(self):
        return f"({self.left} <-> {self.right})"


# Tokenizer
_UNICODE = {
    "¬": "~",
    "∧": "&",
    "∨": "|",
    "→": "->",
    "⊃": "->",
    "↔": "<->"
}

_IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")

_TOKEN = re.compile(
    r"<->|->|~|&|\||\(|\)|,|[A-Za-z_][A-Za-z0-9_]*"
)


def _tokenize(text):
    """'p -> ~v' -> ['p', '->', '~', 'v']"""
    for symbol, ascii_symbol in _UNICODE.items():
        text = text.replace(symbol, ascii_symbol)

    tokens, pos = [], 0

    while pos < len(text):
        if text[pos].isspace():
            pos += 1
            continue

        match = _TOKEN.match(text, pos)

        if not match:
            raise FormulaError(
                f"Caractère inattendu '{text[pos]}' à la position {pos + 1}"
            )

        tokens.append(match.group())
        pos = match.end()

    return tokens


# Parser
class _Parser:

    def __init__(self, tokens):
        self.tokens = tokens
        self.i = 0

    def peek(self):
        return self.tokens[self.i] if self.i < len(self.tokens) else None

    def eat(self, expected=None):
        tok = self.peek()

        if tok is None:
            raise FormulaError("Formule incomplète : fin de texte inattendue")

        if expected is not None and tok != expected:
            raise FormulaError(f"'{expected}' attendu mais '{tok}' trouvé")

        self.i += 1
        return tok

    def parse_iff(self):
        left = self.parse_implies()

        while self.peek() == "<->":
            self.eat()
            left = Iff(left, self.parse_implies())

        return left

    def parse_implies(self):
        left = self.parse_or()

        if self.peek() == "->":
            self.eat()
            return Implies(left, self.parse_implies())

        return left

    def parse_or(self):
        left = self.parse_and()

        while self.peek() == "|":
            self.eat()
            left = Or(left, self.parse_and())

        return left

    def parse_and(self):
        left = self.parse_not()

        while self.peek() == "&":
            self.eat()
            left = And(left, self.parse_not())

        return left

    def parse_not(self):
        if self.peek() == "~":
            self.eat()
            return Not(self.parse_not())

        return self.parse_primary()

    def parse_primary(self):
        tok = self.peek()

        if tok == "(":
            self.eat()
            inner = self.parse_iff()
            self.eat(")")
            return inner

        if tok is not None and _IDENT.fullmatch(tok):
            self.eat()

            if self.peek() == "(":
                self.eat()
                args = [self._identifier()]

                while self.peek() == ",":
                    self.eat()
                    args.append(self._identifier())

                self.eat(")")
                return Atom(tok, tuple(args))

            return Atom(tok)

        if tok is None:
            raise FormulaError("Formule incomplète : fin de texte inattendue")

        raise FormulaError(f"Symbole inattendu '{tok}'")

    def _identifier(self):
        tok = self.eat()

        if not _IDENT.fullmatch(tok):
            raise FormulaError(f"Argument invalide '{tok}'")

        return tok


def parse(text):
    if text is None or not text.strip():
        raise FormulaError("Formule vide")

    parser = _Parser(_tokenize(text))
    formula = parser.parse_iff()

    if parser.peek() is not None:
        raise FormulaError(f"Symbole inattendu '{parser.peek()}'")

    return formula


# Utilitaires
def atoms(f):
    if isinstance(f, Atom):
        return {f}

    if isinstance(f, Not):
        return atoms(f.sub)

    return atoms(f.left) | atoms(f.right)


def variables(f):
    return {a for at in atoms(f) for a in at.args if a in VARIABLES}


def constants(f):
    return {a for at in atoms(f) for a in at.args if a not in VARIABLES}


def substitute(f, mapping):
    if isinstance(f, Atom):
        return Atom(f.name, tuple(mapping.get(a, a) for a in f.args))

    if isinstance(f, Not):
        return Not(substitute(f.sub, mapping))

    return type(f)(
        substitute(f.left, mapping),
        substitute(f.right, mapping)
    )


def evaluate(f, valuation):
    if isinstance(f, Atom):
        return valuation[f]

    if isinstance(f, Not):
        return not evaluate(f.sub, valuation)

    if isinstance(f, And):
        return evaluate(f.left, valuation) and evaluate(f.right, valuation)

    if isinstance(f, Or):
        return evaluate(f.left, valuation) or evaluate(f.right, valuation)

    if isinstance(f, Implies):
        return (not evaluate(f.left, valuation)) or evaluate(f.right, valuation)

    if isinstance(f, Iff):
        return evaluate(f.left, valuation) == evaluate(f.right, valuation)

    raise TypeError(f"Noeud inconnu : {f!r}")
