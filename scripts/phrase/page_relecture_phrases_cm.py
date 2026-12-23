"""La page de relecture des tables de la phrase du CM1 et du CM2 (lot 9, étape 9.6) : chaque phrase et la nature de ses
mots, les négations et leurs erreurs, les interrogations, les pronoms.

Usage : python -I page_relecture_phrases_cm.py <generateur/procedural/donnees> <page.md>"""
import sys
from pathlib import Path

import yaml

donnees, page = Path(sys.argv[1]), Path(sys.argv[2])
charger = lambda nom: yaml.safe_load((donnees / "francais" / f"{nom}.yaml").read_text(encoding="utf-8"))["lignes"]
RELIRE = '`.venv/bin/python -m generateur.procedural.tables relire francais/{} --par "…"`'
NATURES = {"article_defini": "art. déf.", "article_indefini": "art. indéf.", "determinant_possessif": "dét. poss.",
           "determinant_demonstratif": "dét. dém.", "nom": "nom", "nom_propre": "nom propre", "adjectif": "adj.",
           "verbe": "verbe", "pronom_sujet": "pron. sujet", "pronom_complement": "pron. compl.", "adverbe": "adv.",
           "conjonction_coordination": "conj. coord.", "conjonction_subordination": "conj. sub.", "preposition": "prép.",
           "negation": "négation"}

texte = ["# Relecture : les tables de la phrase du CM1 et du CM2", "",
         "> Page générée depuis les tables. **À relire, puis à valider** (depuis `Arrera-School-IA`), table par table : la",
         "> commande est sous chaque titre. La table du cycle 2 (`francais/phrases`) ne change pas. Chaque nature a déjà été",
         "> comparée aux catégories de Lexique 3.83 ; la nature **dans la phrase**, c'est ta relecture qui la garantit.", "",
         "## Les phrases et la nature de leurs mots (`francais/phrases_cm`)", "", f"> {RELIRE.format('phrases_cm')}", "",
         "| Classe | Phrase | Les mots et leur nature |", "|---|---|---|"]
for p in charger("phrases_cm"):
    mots = " · ".join(f"{j.split('/')[0]} ({NATURES[j.split('/')[1]]})" for j in p["mots"].split() if "/" in j)
    texte.append(f"| {p['depuis']} | {p['phrase']} | {mots} |")
texte += ["", "## La forme négative d'un temps composé (`francais/negations`)", "", f"> {RELIRE.format('negations')}", "",
          "| Classe | Phrase | Forme négative | Erreurs proposées |", "|---|---|---|---|"]
texte += [f"| {n['depuis']} | {n['affirmative']} | **{n['negative']}** | {n['erreurs']} |" for n in charger("negations")]
texte += ["", "## Les façons de poser une question (`francais/interrogations`, CM1)", "",
          f"> {RELIRE.format('interrogations')}", "",
          "| Déclarative | Intonation | « Est-ce que » | Inversion du sujet |", "|---|---|---|---|"]
texte += [f"| {i['declarative']} | {i['intonation']} | {i['est_ce_que']} | {i['inversion']} |" for i in charger("interrogations")]
texte += ["", "## Le pronom qui remplace un groupe (`francais/pronoms`)", "", f"> {RELIRE.format('pronoms')}", "",
          "| Classe | Phrase | Groupe | Fonction | Pronom | Avec le pronom |", "|---|---|---|---|---|---|"]
texte += [f"| {p['depuis']} | {p['phrase']} | {p['groupe']} | {p['fonction']} | **{p['pronom']}** | {p['avec_le_pronom']} |"
          for p in charger("pronoms")]
page.parent.mkdir(parents=True, exist_ok=True)
page.write_text("\n".join(texte) + "\n", encoding="utf-8")
print(f"{page} : 4 tables")
