
from itertools import product

from .formula import Not, atoms, evaluate

MAX_ATOMS = 20


class ReasonerError(Exception):
    pass


def satisfiable(formulas):
    formulas = list(formulas)

    all_atoms = sorted(
        set().union(*(atoms(f) for f in formulas)),
        key=str
    )

    if len(all_atoms) > MAX_ATOMS:
        raise ReasonerError(
            f"{len(all_atoms)} atomes : trop pour la table de vérité "
            f"(maximum {MAX_ATOMS})."
        )

    for values in product([False, True], repeat=len(all_atoms)):
        valuation = dict(zip(all_atoms, values))

        if all(evaluate(f, valuation) for f in formulas):
            return True

    return False


def is_consistent(formulas):
    return satisfiable(formulas)


def entails(formulas, phi):
    return not satisfiable(list(formulas) + [Not(phi)])
