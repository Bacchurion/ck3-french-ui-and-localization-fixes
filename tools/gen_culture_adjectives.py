#!/usr/bin/env python3
"""Régénère common/customizable_localization/zz_fr_cultures.txt.

Principe de CultureAdjectiveMasculine :
  * cas général : le fallback applique la règle `fr_culture_masculin`
    (common/morpheme_strip_rules/zz_fr_morpheme_strip_rules.txt) au nom
    féminin de la culture (égyptienne -> égyptien) ;
  * exceptions : chaque clé `<culture>_male_noun` du yml
    custom_new_loc_culture_l_french.yml devient une entrée dédiée.

Pour ajouter une exception : ajouter `<culture>_male_noun` dans le yml, puis
relancer le script. Le script liste aussi le masculin que la règle produit
pour chaque autre culture : à relire après un patch/DLC ou une modification
de la règle.

    python3 tools/gen_culture_adjectives.py [chemin/vers/game]
"""
import re
import sys
from pathlib import Path

MOD = Path(__file__).resolve().parent.parent
VANILLA = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / (
    ".local/share/Steam/steamapps/common/Crusader Kings III/game")
YML = MOD / "localization/french/replace/custom_new_loc_culture_l_french.yml"
RULES = MOD / "common/morpheme_strip_rules/zz_fr_morpheme_strip_rules.txt"
OUT = MOD / "common/customizable_localization/zz_fr_cultures.txt"
RULE_NAME = "fr_culture_masculin"
SUFFIX = "_male_noun"
FALLBACK_KEY = "culture_adjective_masculine_fallback"
LOC_LINE = re.compile(r'^ ([\w.\-]+):\d*\s*"(.*)"\s*$', re.M)


def defined_cultures():
    cultures = set()
    for root in (VANILLA, MOD):
        for f in sorted((root / "common/culture/cultures").glob("*.txt")):
            cultures.update(re.findall(r"^(\w+)\s*=\s*\{", f.read_text(encoding="utf-8-sig"), re.M))
    return cultures


def french_loc():
    """Loc française effective : vanilla, puis le mod (qui surcharge)."""
    loc = {}
    for root in (VANILLA, MOD):
        for f in sorted((root / "localization/french").rglob("*.yml")):
            loc.update(LOC_LINE.findall(f.read_text(encoding="utf-8-sig")))
    return loc


def load_rules():
    """Liste de (blocs match depuis la fin, strip) de la règle fr_culture_masculin."""
    text = re.sub(r"#.*", "", RULES.read_text(encoding="utf-8-sig"))
    body = text[text.index(RULE_NAME):]
    rules = []
    for block in re.findall(r"rule\s*=\s*\{((?:[^{}]|\{[^{}]*\})*)\}", body):
        matches = [re.findall(r'"([^"]*)"', m) for m in re.findall(r"match\s*=\s*\{([^{}]*)\}", block)]
        rules.append((matches, int(re.search(r"strip\s*=\s*(\d+)", block).group(1))))
    return rules


def masculine(name, rules):
    low = name.lower()
    for matches, strip in rules:
        if len(low) >= len(matches) and all(low[-1 - i] in chars for i, chars in enumerate(matches)):
            return name[:-strip]
    return name


def main():
    cultures = defined_cultures()
    if not cultures:
        sys.exit(f"Aucune culture trouvée sous {VANILLA}")
    rules = load_rules()
    if not rules:
        sys.exit(f"Règle {RULE_NAME} introuvable dans {RULES}")
    loc = french_loc()
    keys = list(dict.fromkeys(re.findall(rf"^ (\w+){SUFFIX}:", YML.read_text(encoding="utf-8-sig"), re.M)))

    exceptions = [k for k in keys if k in cultures]
    orphans = [k for k in keys if k not in cultures]
    redundant = [k for k in exceptions if masculine(loc.get(k, ""), rules) == loc[k + SUFFIX]]
    by_rule = sorted(cultures - set(exceptions))

    lines = [
        "# Fichier généré par tools/gen_culture_adjectives.py — ne pas modifier à la main",
        "CultureAdjectiveMasculine = {",
        "    type = culture",
        "",
        "    # Exceptions : la règle fr_culture_masculin ne donne pas le bon masculin",
    ]
    for k in exceptions:
        lines += [
            f"    # {loc.get(k, '?')} -> {loc[k + SUFFIX]}",
            "    text = {",
            f"        trigger = {{ this = culture:{k} }}",
            f"        localization_key = {k}{SUFFIX}",
            "    }",
        ]
    lines += [
        "",
        "    # Cas général : nom de la culture passé par la règle fr_culture_masculin",
        "    text = {",
        "        fallback = yes",
        f"        localization_key = {FALLBACK_KEY}",
        "    }",
        "}",
        "",
    ]
    OUT.write_text("\n".join(lines), encoding="utf-8-sig")

    print(f"{len(exceptions)} exceptions écrites dans {OUT.relative_to(MOD)} :")
    for k in exceptions:
        print(f"  {k}: {loc.get(k, '?')} -> {loc[k + SUFFIX]} (règle : {masculine(loc.get(k, ''), rules)})")
    print(f"\n{len(by_rule)} cultures accordées par la règle (à relire) :")
    for k in by_rule:
        name = loc.get(k, "?")
        result = masculine(name, rules)
        print(f"  {k}: {name}" + (f" -> {result}" if result != name else " (inchangé)"))
    if redundant:
        print(f"\nExceptions inutiles (la règle donne déjà le même résultat) : {' '.join(redundant)}")
    if orphans:
        print(f"\nClés {SUFFIX} sans culture de ce nom (ignorées) : {' '.join(orphans)}")


if __name__ == "__main__":
    main()
