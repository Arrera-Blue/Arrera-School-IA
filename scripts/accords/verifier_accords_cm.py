"""Le second contrôle des tables des accords du CM1 et du CM2 (lot 9, étape 9.5), en deux parties, chacune dans son
environnement :

- `lexique <Lexique383.tsv> <donnees>` : chaque adjectif et chaque déterminant comparé à Lexique 3.83 (téléchargé à
  part, jamais dans le projet) : la forme existe, avec ce genre et ce nombre ; les adjectifs : quatre formes du même
  lemme ;
- `verbiste <donnees>` (le python où verbecc est installé) : chaque participe passé (ses quatre formes) comparé à
  Verbiste ; et chaque réponse de `participes_avoir` est bien une forme de son participe.

Usage : python -I verifier_accords_cm.py lexique <Lexique383.tsv> <generateur/procedural/donnees>
        <python de verbecc> -I verifier_accords_cm.py verbiste <generateur/procedural/donnees>"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

import yaml

GENRE_NOMBRE = {"ms": ("m", "s"), "fs": ("f", "s"), "mp": ("m", "p"), "fp": ("f", "p")}


def table(donnees: Path, nom: str) -> list[dict]:
    return yaml.safe_load((donnees / "francais" / f"{nom}.yaml").read_text(encoding="utf-8"))["lignes"]


def lexique(chemin: Path, donnees: Path) -> list[str]:
    par_forme = defaultdict(list)
    with open(chemin, encoding="utf-8") as f:
        for ligne in csv.DictReader(f, delimiter="\t"):
            par_forme[ligne["ortho"]].append(ligne)
    ecarts, n, remarques = [], 0, set()
    for a in table(donnees, "adjectifs_cm"):
        lemmes = set()
        for case, (genre, nombre) in GENRE_NOMBRE.items():
            n += 1
            entrees = [e for e in par_forme.get(a[case], []) if e["cgram"] == "ADJ"]
            justes = [e for e in entrees if e["genre"] in (genre, "") and e["nombre"] in (nombre, "")]
            if not justes:
                ecarts.append(f"adjectif {a[case]} ({case}) : {'absent' if not entrees else 'genre ou nombre différent'}")
            lemmes |= {e["lemme"] for e in justes}
        if a["ms"] not in lemmes:
            ecarts.append(f"adjectif {a['ms']} : les formes ne sont pas rangées sous ce lemme ({sorted(lemmes)})")
    for d in table(donnees, "determinants"):
        n += 1
        forme = d["forme"]
        entrees = [e for e in par_forme.get(forme.rstrip("'") + ("e" if forme == "l'" else ""), par_forme.get(forme, []))
                   if e["cgram"].startswith(("ART", "ADJ:dem", "ADJ:pos"))]
        if forme == "l'":
            entrees = [e for e in par_forme.get("le", []) + par_forme.get("la", []) if e["cgram"].startswith("ART")]
        if not entrees and forme == "leur" and any(e["cgram"] == "PRO:pos" for e in par_forme.get("leur", [])):
            remarques.add("« leur » : Lexique ne le range que comme pronom possessif (« leurs » y est déterminant) ; "
                          "« leur maison » est bien un déterminant possessif")
            continue
        if not entrees:
            ecarts.append(f"déterminant {forme} ({d['sorte']}) : absent de Lexique comme déterminant")
            continue
        nombres = {e["nombre"] for e in entrees}
        if d["nombre"] not in nombres and "" not in nombres:
            ecarts.append(f"déterminant {forme} : nombre {d['nombre']}, Lexique {sorted(nombres)}")
    print(f"{n - len(ecarts)} formes sur {n} conformes à Lexique 3.83")
    for r in sorted(remarques):
        print("  (remarque)", r)
    return ecarts


def verbiste(donnees: Path) -> list[str]:
    import logging

    from verbecc import CompleteConjugator
    logging.disable(logging.CRITICAL)
    cg = CompleteConjugator(lang="fr")
    ecarts, n = [], 0
    for p in table(donnees, "participes"):
        entrees = cg.conjugate_mood_tense(p["infinitif"], "participe", "participe-passé", conjugate_pronouns=False)
        formes = set()
        for e in entrees:
            valeur = getattr(e, "_conjugations", None) or getattr(e, "conjugations", None) or []
            formes |= set(getattr(valeur, "value", valeur))
        for case in GENRE_NOMBRE:
            n += 1
            if p[case] not in formes:
                ecarts.append(f"participe {p['infinitif']} ({case}) : table « {p[case]} », Verbiste {sorted(formes)}")
    participes = {p["infinitif"]: p for p in table(donnees, "participes")}
    for ph in table(donnees, "participes_avoir"):
        n += 1
        p = participes[ph["infinitif"]]
        attendu = p[{"s": "ms", "p": "mp"}[ph["nombre"]].replace("m", ph["genre"])] if ph["place"] == "avant" else p["ms"]
        if ph["reponse"] != attendu:
            ecarts.append(f"phrase « {ph['phrase']} » : réponse {ph['reponse']}, attendu {attendu}")
    print(f"{n - len(ecarts)} formes sur {n} identiques à Verbiste (et réponses des phrases conformes)")
    return ecarts


if __name__ == "__main__":
    if sys.argv[1] == "lexique":
        ecarts = lexique(Path(sys.argv[2]), Path(sys.argv[3]))
    else:
        ecarts = verbiste(Path(sys.argv[2]))
    for e in ecarts:
        print("  ✗", e)
    sys.exit(1 if ecarts else 0)
