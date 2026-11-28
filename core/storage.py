
import json

from .theory import Theory, TheoryError, show

FORMAT_VERSION = 1


def theory_to_dict(theory, result=None):
    data = {
        "version": FORMAT_VERSION,
        "world": [show(f) for f in theory.world],
        "defaults": [str(d) for d in theory.defaults],
    }
    if result is not None:                     # instantané des extensions
        data["extensions"] = [
            {"name": e.name,
             "theory": e.describe(),
             "literals": e.literals(),
             "applied": [d.label for d in e.applied]}
            for e in result.extensions]
    return data


def dict_to_theory(data):
    if (not isinstance(data, dict)
            or not isinstance(data.get("world"), list)
            or not isinstance(data.get("defaults"), list)):
        raise TheoryError("Format de fichier invalide : clés « world » et "
                          "« defaults » (listes) attendues.")
    theory, warnings = Theory(), []
    for text in data["world"]:
        try:
            theory.add_fact(str(text))
        except TheoryError as e:
            raise TheoryError(f"Formule « {text} » : {e}")
    for text in data["defaults"]:
        try:
            _, w = theory.add_default(str(text))
            warnings += w
        except TheoryError as e:
            raise TheoryError(f"Défaut « {text} » : {e}")
    return theory, warnings


def save_json(theory, path, result=None):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(theory_to_dict(theory, result), f, ensure_ascii=False, indent=2)


def load_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        raise TheoryError(f"Fichier illisible : {e}")
    return dict_to_theory(data)


def load_text(path):
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except OSError as e:
        raise TheoryError(f"Fichier illisible : {e}")
    theory, warnings = Theory(), []
    for number, raw in enumerate(lines, start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        try:
            if ":" in line:
                _, w = theory.add_default(line)
                warnings += w
            else:
                theory.add_fact(line)
        except TheoryError as e:
            raise TheoryError(f"Ligne {number} : {e}")
    return theory, warnings