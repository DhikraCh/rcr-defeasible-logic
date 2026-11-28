
from dataclasses import dataclass

from .formula import FormulaError, And, Or, Implies, Iff, parse
from .reasoner import is_consistent


class TheoryError(Exception):
    """Erreur de saisie ."""


def show(f):
    
    s = str(f)
    return s[1:-1] if isinstance(f, (And, Or, Implies, Iff)) else s


@dataclass(frozen=True)
class Default:
    prerequisite: object      
    justifications: tuple     
    consequent: object        
    label: str = ""           
    def __str__(self):
        pre = "" if self.prerequisite is None else show(self.prerequisite)
        juss = ", ".join(show(j) for j in self.justifications)
        return f"{pre} : {juss} / {show(self.consequent)}".strip()


def _split_top_level(text):
    parts, depth, current = [], 0, ""
    for ch in text:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            parts.append(current)
            current = ""
        else:
            current += ch
    parts.append(current)
    return parts


def parse_default(text):
    
    if text.count(":") != 1:
        raise TheoryError("Le défaut doit contenir exactement un ':' "
                          "(forme : prérequis : just1, just2 / conséquent).")
    if text.count("/") != 1:
        raise TheoryError("Le défaut doit contenir exactement un '/' "
                          "(forme : prérequis : just1, just2 / conséquent).")
    colon, slash = text.index(":"), text.index("/")
    if slash < colon:
        raise TheoryError("Le '/' doit venir après le ':'.")

    pre_text = text[:colon].strip()
    just_text = text[colon + 1:slash]
    cons_text = text[slash + 1:].strip()

    try:
        prerequisite = parse(pre_text) if pre_text else None   # vide = autorise
    except FormulaError as e:
        raise TheoryError(f"Prérequis invalide : {e}")

    justifications = []
    for piece in _split_top_level(just_text):
        try:
            justifications.append(parse(piece))
        except FormulaError as e:
            raise TheoryError(f"Justification invalide « {piece.strip()} » : {e}")

    try:
        consequent = parse(cons_text)
    except FormulaError as e:
        raise TheoryError(f"Conséquent invalide : {e}")

    warnings = []
    for j in justifications:
        if not is_consistent([j]):
            warnings.append(f"Attention : la justification « {show(j)} » est "
                            f"incohérente, ce défaut ne sera jamais applicable.")
    return Default(prerequisite, tuple(justifications), consequent), warnings


class Theory:
    """Une théorie des défauts (W, D)."""

    def __init__(self):
        self.world = []       # liste de formules (W)
        self.defaults = []    # liste de Default (D)

    def add_fact(self, text):
        f = parse_fact(text)
        if f in self.world:
            raise TheoryError("Cette formule est déjà dans W.")
        self.world.append(f)
        return f

    def add_default(self, text):
        d, warnings = parse_default(text)
        if d in self.defaults:
            raise TheoryError("Ce défaut est déjà dans D.")
        self.defaults.append(d)
        return d, warnings

    def remove_fact(self, index):
        del self.world[index]

    def remove_default(self, index):
        del self.defaults[index]

    def clear(self):
        self.world.clear()
        self.defaults.clear()


def parse_fact(text):
    """Une formule du monde W, et error handling."""
    try:
        return parse(text)
    except FormulaError as e:
        raise TheoryError(f"Formule invalide : {e}")