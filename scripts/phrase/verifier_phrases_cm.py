"""Le second contrôle des tables de la phrase du CM1 et du CM2 (lot 9, étape 9.6), comme verifier_phrases.py au cycle 2 :
la nature déclarée de chaque mot de `phrases_cm` doit être l'une des catégories que Lexique 3.83 donne à ce mot (une
nature impossible, « chat/verbe », est attrapée ; la nature dans la phrase, c'est la relecture qui la garantit) ; chaque
pronom de `pronoms` est un pronom personnel de Lexique, présent dans sa phrase réécrite ; chaque négation de `negations`
diffère de ses erreurs.

Usage : python -I verifier_phrases_cm.py <Lexique383.tsv> <generateur/procedural/donnees>"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

import yaml

lexique, donnees = Path(sys.argv[1]), Path(sys.argv[2])
categories = defaultdict(set)
with open(lexique, encoding="utf-8") as f:
    for ligne in csv.DictReader(f, delimiter="\t"):
        categories[ligne["ortho"]].add(ligne["cgram"])
PERMISES = {
    "article_defini": {"ART:def"}, "article_indefini": {"ART:ind"}, "determinant_possessif": {"ADJ:pos"},
    "determinant_demonstratif": {"ADJ:dem"}, "nom": {"NOM"}, "adjectif": {"ADJ"}, "verbe": {"VER", "AUX"},
    "pronom_sujet": {"PRO:per"}, "pronom_complement": {"PRO:per"}, "adverbe": {"ADV"}, "negation": {"ADV"},
    "conjonction_coordination": {"CON"}, "conjonction_subordination": {"CON"}, "preposition": {"PRE"},
}
ELISIONS = {"l'": ("le", "la"), "m'": ("me",), "t'": ("te",), "n'": ("ne",), "puisqu'": ("puisque",), "qu'": ("que",)}
charger = lambda nom: yaml.safe_load((donnees / "francais" / f"{nom}.yaml").read_text(encoding="utf-8"))["lignes"]
ecarts, n = [], 0
for p in charger("phrases_cm"):
    for jeton in p["mots"].split():
        if "/" not in jeton:
            continue
        mot, nature = jeton.split("/")
        n += 1
        if nature == "nom_propre":
            if not mot[0].isupper():
                ecarts.append(f"« {p['phrase']} » : {mot}, nom propre sans majuscule")
            continue
        # Lexique écrit « oe » pour « œ » (soeur)
        formes = ELISIONS.get(mot.lower(), (mot.lower().lstrip("-").replace("œ", "oe"),))
        trouvees = set().union(*(categories.get(f, set()) for f in formes))
        if not trouvees & PERMISES[nature]:
            ecarts.append(f"« {p['phrase']} » : {mot}/{nature}, Lexique {sorted(trouvees) or 'absent'}")
for p in charger("pronoms"):
    n += 1
    if "PRO:per" not in categories.get(p["pronom"], set()) or p["pronom"] not in p["avec_le_pronom"].lower().split():
        ecarts.append(f"pronom {p['pronom']} ({p['phrase']}) : pas un pronom personnel de Lexique, ou absent de sa phrase")
for p in charger("negations"):
    n += 1
    erreurs = [e.strip() for e in p["erreurs"].split("|")]
    if p["negative"] in erreurs or len(set(erreurs)) != 3 or p["affirmative"] == p["negative"]:
        ecarts.append(f"négation « {p['affirmative']} » : la juste parmi les erreurs, ou des erreurs en double")
print(f"{n - len(ecarts)} contrôles sur {n} conformes")
for e in ecarts:
    print("  ✗", e)
sys.exit(1 if ecarts else 0)
