
from dataclasses import dataclass, field

from .formula import Not, atoms, variables
from .grounding import ground_defaults, ground_world
from .reasoner import entails, is_consistent
from .theory import TheoryError, parse_fact, show

LEVEL_TEXT = {
    1: "niveau 1 : formule certaine (déjà dans Th(W))",
    2: "niveau 2 : dans toutes les extensions (sans être certaine)",
    3: "niveau 3 : dans certaines extensions seulement",
    4: "niveau 4 : dans aucune extension",
}


# structures
@dataclass
class Step:
    number: int
    default: object
    others: dict = field(default_factory=dict)


@dataclass
class Extension:
    index: int
    base: tuple
    applied: tuple
    steps: list
    remaining: dict
    atoms: tuple
    consistent: bool

    @property
    def name(self):
        return f"E{self.index}"

    def contains(self, phi):
        return entails(self.base, phi)

    def describe(self):
        return "Th({" + ", ".join(show(f) for f in self.base) + "})"

    def literals(self):
        if not self.consistent:
            return []
        out = []
        for a in self.atoms:
            if entails(self.base, a):
                out.append(str(a))
            elif entails(self.base, Not(a)):
                out.append("~" + str(a))
        return out


@dataclass
class QueryAnswer:
    formula: object
    n_extensions: int
    containing: list
    missing: list
    sceptical: bool
    credulous: bool
    level: int

    def explain(self):
        f = show(self.formula)
        if self.n_extensions == 0:
            return (f"La théorie n'a aucune extension.\n"
                    f"« {f} » : sceptique = OUI (trivialement, aucune extension "
                    f"ne la contredit), crédule = NON.")
        lines = [
            f"« {f} » conséquence sceptique : {'OUI' if self.sceptical else 'NON'}",
            f"« {f} » conséquence crédule   : {'OUI' if self.credulous else 'NON'}",
            f"Contenue dans : {', '.join(self.containing) or 'aucune extension'}",
            f"Absente de    : {', '.join(self.missing) or 'aucune extension'}",
            LEVEL_TEXT[self.level],
        ]
        return "\n".join(lines)


@dataclass
class ExtensionResult:
    world: list
    defaults: list
    extensions: list

    def query(self, text):
        phi = parse_fact(text)
        if variables(phi):
            raise TheoryError("La formule à tester doit être fermée "
                              "(sans variable x, y, z).")
        containing = [e.name for e in self.extensions if e.contains(phi)]
        missing = [e.name for e in self.extensions if e.name not in containing]
        n = len(self.extensions)
        sceptical = len(missing) == 0
        credulous = len(containing) > 0
        if n == 0:
            level = None
        elif entails(self.world, phi):
            level = 1
        elif sceptical:
            level = 2
        elif credulous:
            level = 3
        else:
            level = 4
        return QueryAnswer(phi, n, containing, missing, sceptical, credulous, level)


# moteur
class _Engine:
    def __init__(self):
        self._cache = {}

    def entails(self, base, phi):
        key = (frozenset(base), phi)
        if key not in self._cache:
            self._cache[key] = entails(base, phi)
        return self._cache[key]

    def status(self, base, d):
        if d.prerequisite is not None and not self.entails(base, d.prerequisite):
            return f"prérequis « {show(d.prerequisite)} » non dérivable"
        for j in d.justifications:
            if self.entails(base, Not(j)):
                return (f"bloqué : la justification « {show(j)} » est contredite "
                        f"(« {show(Not(j))} » est dérivable)")
        return None

    def equivalent(self, b1, b2):
        return (all(self.entails(b1, f) for f in b2)
                and all(self.entails(b2, f) for f in b1))


def compute_extensions(theory):
    world = ground_world(theory)
    defaults = ground_defaults(theory)

    all_atoms = set()
    for f in world:
        all_atoms |= atoms(f)
    for d in defaults:
        for p in ([d.prerequisite] if d.prerequisite is not None else []) \
                + list(d.justifications) + [d.consequent]:
            all_atoms |= atoms(p)
    all_atoms = tuple(sorted(all_atoms, key=str))

    eng = _Engine()
    visited = set()
    found = []

    def close(applied, steps, base, statuses):
        for i in applied:
            for j in defaults[i].justifications:
                if eng.entails(base, Not(j)):
                    return
        for e in found:
            if eng.equivalent(base, e.base):
                return
        found.append(Extension(
            index=len(found) + 1,
            base=tuple(base),
            applied=tuple(defaults[i] for i in applied),
            steps=steps,
            remaining={defaults[j].label: s for j, s in statuses.items()},
            atoms=all_atoms,
            consistent=is_consistent(base)))

    def explore(applied, steps):
        key = frozenset(applied)
        if key in visited:
            return
        visited.add(key)
        base = list(world) + [defaults[i].consequent for i in applied]
        statuses = {i: eng.status(base, defaults[i])
                    for i in range(len(defaults)) if i not in applied}
        candidates = [i for i, s in statuses.items() if s is None]
        if not candidates:
            close(applied, steps, base, statuses)
            return
        for i in candidates:
            others = {defaults[j].label: (s or "aussi applicable à ce stade")
                      for j, s in statuses.items() if j != i}
            step = Step(len(steps) + 1, defaults[i], others)
            explore(applied + [i], steps + [step])

    explore([], [])
    return ExtensionResult(world, defaults, found)


# trace
def format_trace(ext):
    lines = [f"Construction de {ext.name} :", "  Départ : E = Th(W)"]
    for s in ext.steps:
        lines.append(f"  Étape {s.number} : on applique {s.default.label}  "
                     f"({s.default})")
        lines.append(f"      -> on ajoute {show(s.default.consequent)}")
        for label, status in s.others.items():
            lines.append(f"      . {label} : {status}")
    lines.append("  Clôture : plus aucun défaut n'est applicable.")
    for label, status in ext.remaining.items():
        lines.append(f"      . {label} : {status}")
    if ext.applied:
        lines.append("  Vérification finale : aucune justification des défauts "
                     "appliqués n'est contredite par E.  OK")
    return "\n".join(lines)
