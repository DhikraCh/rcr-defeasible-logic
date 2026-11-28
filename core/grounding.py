from dataclasses import replace
from itertools import product

from .formula import constants, variables, substitute
from .reasoner import is_consistent


def _parts(d):
   
    parts = [] if d.prerequisite is None else [d.prerequisite]
    return parts + list(d.justifications) + [d.consequent]


def theory_constants(theory):
    found = set()
    for f in theory.world:
        found |= constants(f)
    for d in theory.defaults:
        for p in _parts(d):
            found |= constants(p)
    return sorted(found)


def _bindings(vars_, consts):
    vars_ = sorted(vars_)
    if not vars_:
        yield {}
        return
    for values in product(consts, repeat=len(vars_)):
        yield dict(zip(vars_, values))


def ground_world(theory):
    consts = theory_constants(theory)
    result = []
    for f in theory.world:
        for binding in _bindings(variables(f), consts):
            g = substitute(f, binding)
            if g not in result:
                result.append(g)
    return result


def ground_defaults(theory):
    consts = theory_constants(theory)
    result = []
    for i, d in enumerate(theory.defaults, start=1):
        all_vars = set()
        for p in _parts(d):
            all_vars |= variables(p)
        for binding in _bindings(all_vars, consts):
            suffix = ""
            if binding:
                suffix = "[" + ", ".join(f"{v}={c}" for v, c in binding.items()) + "]"
            result.append(replace(
                d,
                prerequisite=None if d.prerequisite is None
                else substitute(d.prerequisite, binding),
                justifications=tuple(substitute(j, binding) for j in d.justifications),
                consequent=substitute(d.consequent, binding),
                label=f"d{i}{suffix}"))
    return result


def world_is_consistent(theory):
    return is_consistent(ground_world(theory))