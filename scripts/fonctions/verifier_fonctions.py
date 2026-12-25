"""Le second contrôle des tables des fonctions du CM1 et du CM2 (lot 9, étape 9.7), contre Lexique 3.83 (téléchargé à
part, jamais dans le projet) : chaque mot des trois tables existe ; le verbe de chaque phrase est un verbe (ou un
auxiliaire), le nom noyau un nom (un pronom personnel pour un sujet pronom), l'épithète et l'attribut des adjectifs, qui
peuvent avoir le genre et le nombre de leur nom ; les verbes conjugués de `phrases_complexes` sont des verbes. La fonction
de chaque groupe, c'est la relecture qui la garantit.

Usage : python -I verifier_fonctions.py <Lexique383.tsv> <generateur/procedural/donnees>"""
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

import yaml

lexique, donnees = Path(sys.argv[1]), Path(sys.argv[2])
entrees = defaultdict(list)
with open(lexique, encoding="utf-8") as f:
    for ligne in csv.DictReader(f, delimiter="\t"):
        entrees[ligne["ortho"]].append(ligne)
charger = lambda nom: yaml.safe_load((donnees / "francais" / f"{nom}.yaml").read_text(encoding="utf-8"))["lignes"]
ELISIONS = {"l'": "le", "d'": "de", "qu'": "que", "j'": "je", "n'": "ne"}


def forme(mot: str) -> str:
    # Lexique écrit « oe » pour « œ » (sœur)
    return mot.lower().replace("œ", "oe")


def categories(mot: str) -> set[str]:
    return {e["cgram"] for e in entrees.get(forme(mot), [])}


def mots(texte: str) -> list[str]:
    sortie = []
    for m in re.findall(r"[\wœàâçéèêëîïôûùüÿ'-]+", texte):
        if "'" in m and m.split("'")[0] + "'" in ELISIONS:
            sortie += [ELISIONS[m.split("'")[0].lower() + "'"], m.split("'", 1)[1]]
        else:
            sortie.append(m)
    return [m for m in sortie if m]


def accordables(adjectif: str, nom: str) -> bool:
    adj = {(e["genre"], e["nombre"]) for e in entrees.get(forme(adjectif), []) if e["cgram"] == "ADJ"}
    noms = {(e["genre"], e["nombre"]) for e in entrees.get(forme(nom), []) if e["cgram"] == "NOM"}
    juste = lambda a, b: a in ("", b) or b == ""
    return any(juste(ga, gn) and juste(na, nn) for ga, na in adj for gn, nn in noms)


ecarts, n = [], 0
textes = ([p["phrase"] for p in charger("fonctions")] + [g["groupe"] for g in charger("groupes_nominaux")]
          + [p["phrase"] for p in charger("phrases_complexes")])
for texte in textes:
    for m in mots(texte):
        n += 1
        if not categories(m) and not categories(m.replace("-", " ")):
            ecarts.append(f"« {texte} » : {m}, absent de Lexique")
for p in charger("fonctions"):
    groupes = dict(reversed(g.rsplit("/", 1)) for g in p["groupes"].split(" | "))
    n += 2
    verbe = groupes["verbe"].split()[-1]
    if not categories(verbe) & {"VER", "AUX"}:
        ecarts.append(f"« {p['phrase']} » : le verbe « {verbe} », Lexique {sorted(categories(verbe))}")
    for noyau in p["noyau_sujet"].split(", "):
        attendue = "PRO:per" if p["sorte_sujet"] == "pronom" else "NOM"
        if attendue not in categories(noyau):
            ecarts.append(f"« {p['phrase']} » : le noyau « {noyau} » n'est pas {attendue} ({sorted(categories(noyau))})")
    if "attribut" in groupes:
        n += 1
        attribut = groupes["attribut"]
        if "ADJ" not in categories(attribut) or not accordables(attribut, p["noyau_sujet"]):
            ecarts.append(f"« {p['phrase']} » : l'attribut « {attribut} » n'est pas un adjectif accordé à {p['noyau_sujet']}")
for g in charger("groupes_nominaux"):
    n += 1
    if "NOM" not in categories(g["noyau"]):
        ecarts.append(f"« {g['groupe']} » : le noyau « {g['noyau']} » n'est pas un nom ({sorted(categories(g['noyau']))})")
    if g["epithete"] != "—":
        n += 1
        if "ADJ" not in categories(g["epithete"]) or not accordables(g["epithete"], g["noyau"]):
            ecarts.append(f"« {g['groupe']} » : l'épithète « {g['epithete']} » n'est pas un adjectif accordé à {g['noyau']}")
for p in charger("phrases_complexes"):
    for v in p["verbes_conjugues"].split(" | "):
        n += 1
        if not categories(v) & {"VER", "AUX"}:
            ecarts.append(f"« {p['phrase']} » : « {v} » n'est pas un verbe ({sorted(categories(v))})")
print(f"{n - len(ecarts)} contrôles sur {n} conformes à Lexique 3.83")
for e in ecarts:
    print("  ✗", e)
sys.exit(1 if ecarts else 0)
