"""La page de relecture des tables des fonctions du CM1 et du CM2 (lot 9, étape 9.7) : chaque phrase et la fonction de
ses groupes, les groupes nominaux et leur construction, les phrases simples et complexes.

Usage : python -I page_relecture_fonctions.py <generateur/procedural/donnees> <page.md>"""
import sys
from pathlib import Path

import yaml

donnees, page = Path(sys.argv[1]), Path(sys.argv[2])
charger = lambda nom: yaml.safe_load((donnees / "francais" / f"{nom}.yaml").read_text(encoding="utf-8"))["lignes"]
RELIRE = '`.venv/bin/python -m generateur.procedural.tables relire francais/{} --par "…"`'
FONCTIONS = {"sujet": "sujet", "verbe": "verbe", "cod": "COD", "coi": "COI", "cc_lieu": "CC de lieu",
             "cc_temps": "CC de temps", "cc_cause": "CC de cause", "attribut": "attribut du sujet"}
SORTES = {"pronom": "pronom", "groupe_nominal": "groupe nominal", "plusieurs_noms": "plusieurs noms"}
CONSTRUCTIONS = {"det_nom": "Dét. + Nom", "det_nom_adj": "Dét. + Nom + Adj.", "det_adj_nom": "Dét. + Adj. + Nom",
                 "det_nom_cdn": "Dét. + Nom + complément du nom"}

texte = ["# Relecture : les tables des fonctions du CM1 et du CM2", "",
         "> Page générée depuis les tables. **À relire, puis à valider** (depuis `Arrera-School-IA`), table par table : la",
         "> commande est sous chaque titre. Chaque mot a déjà été comparé à Lexique 3.83 (le verbe est un verbe, le noyau un",
         "> nom, l'épithète et l'attribut des adjectifs accordés) ; la **fonction** de chaque groupe, c'est ta relecture qui la",
         "> garantit. Au CM1, les compléments circonstanciels sont posés sans être distingués (« un complément",
         "> circonstanciel ») ; de lieu, de temps ou de cause, seulement au CM2.", "",
         "## Les phrases et la fonction de leurs groupes (`francais/fonctions`)", "", f"> {RELIRE.format('fonctions')}", "",
         "| Classe | Phrase | Les groupes et leur fonction | Sujet : sorte, noyau |", "|---|---|---|---|"]
for p in charger("fonctions"):
    groupes = " · ".join(f"{g.rsplit('/', 1)[0]} (**{FONCTIONS[g.rsplit('/', 1)[1]]}**)" for g in p["groupes"].split(" | "))
    texte.append(f"| {p['depuis']} | {p['phrase']} | {groupes} | {SORTES[p['sorte_sujet']]}, {p['noyau_sujet']} |")
texte += ["", "## Les groupes nominaux (`francais/groupes_nominaux`)", "", f"> {RELIRE.format('groupes_nominaux')}", "",
          "| Classe | Groupe nominal | Construction | Nom noyau | Épithète | Complément du nom |", "|---|---|---|---|---|---|"]
texte += [f"| {g['depuis']} | {g['groupe']} | {CONSTRUCTIONS[g['construction']]} | **{g['noyau']}** | {g['epithete']} | "
          f"{g['complement_du_nom']} |" for g in charger("groupes_nominaux")]
texte += ["", "## Phrase simple ou complexe (`francais/phrases_complexes`, CM2)", "",
          f"> {RELIRE.format('phrases_complexes')}", "", "| Phrase | Verbes conjugués | Sorte |", "|---|---|---|"]
texte += [f"| {p['phrase']} | {p['verbes_conjugues'].replace(' | ', ', ')} | **{p['sorte']}** |"
          for p in charger("phrases_complexes")]
page.parent.mkdir(parents=True, exist_ok=True)
page.write_text("\n".join(texte) + "\n", encoding="utf-8")
print(f"{page} : 3 tables")
