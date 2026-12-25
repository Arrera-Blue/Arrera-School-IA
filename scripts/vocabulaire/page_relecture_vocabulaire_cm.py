"""La page de relecture des tables du vocabulaire du CM1 et du CM2 (lot 9, étape 9.8) : les synonymes et leurs pièges, les
mots de plusieurs sens et leurs phrases, les suffixes et leurs sens, les mots fréquents et leurs orthographes fausses.

Usage : python -I page_relecture_vocabulaire_cm.py <generateur/procedural/donnees> <page.md>"""
import sys
from pathlib import Path

import yaml

donnees, page = Path(sys.argv[1]), Path(sys.argv[2])
charger = lambda nom: yaml.safe_load((donnees / "francais" / f"{nom}.yaml").read_text(encoding="utf-8"))["lignes"]
RELIRE = '`.venv/bin/python -m generateur.procedural.tables relire francais/{} --par "…"`'

texte = ["# Relecture : les tables du vocabulaire du CM1 et du CM2", "",
         "> Page générée depuis les tables. **À relire, puis à valider** (depuis `Arrera-School-IA`), table par table : la",
         "> commande est sous chaque titre. Les tables du cycle 2 (contraires, familles, préfixes, lettres muettes) ne",
         "> changent pas : le CM1 et le CM2 les lisent aussi. Déjà contrôlé : chaque paire de synonymes est donnée par le",
         "> Wiktionnaire ou le CNRTL, et aucune des deux sources ne range deux mots d'une même question parmi les synonymes",
         "> l'un de l'autre ; chaque sens d'un mot se retrouve dans une définition du Wiktionnaire ; chaque suffixe dans",
         "> l'étymologie du mot ; chaque mot fréquent est fréquent dans Lexique 3.83, et ses orthographes fausses en sont",
         "> absentes. Ce que ta relecture garantit : que les pièges ne sont jamais justes **pour un élève**, et que chaque",
         "> phrase n'a qu'un sens.", "",
         "## Les synonymes (`francais/synonymes`, CM1 et CM2)", "", f"> {RELIRE.format('synonymes')}", "",
         "| Classe | Mot | Synonyme | Pièges |", "|---|---|---|---|"]
texte += [f"| {l['classe']} | {l['mot']} | **{l['synonyme']}** | {l['pieges'].replace(' ', ', ')} |"
          for l in charger("synonymes")]
texte += ["", "## Les mots de plusieurs sens (`francais/polysemie`, CM2)", "", f"> {RELIRE.format('polysemie')}", "",
          "| Mot | Sens | Phrase | Indice (Wiktionnaire) |", "|---|---|---|---|"]
texte += [f"| {l['mot']} | **{l['sens']}** | {l['phrase']} | {l['indice']} |" for l in charger("polysemie")]
texte += ["", "## Les suffixes (`francais/suffixes`, CM1 et CM2)", "", f"> {RELIRE.format('suffixes')}", "",
          "| Mot | Base + suffixe | Sens | Sens faux proposés | Suffixes pièges |", "|---|---|---|---|---|"]
texte += [f"| {l['mot']} | {l['base']} + {l['suffixe']} | **{l['sens']}** | {l['faux_sens'].replace(' | ', ' ; ')} | "
          f"{l['pieges'].replace(' ', ', ')} |" for l in charger("suffixes")]
texte += ["", "## Les mots fréquents (`francais/mots_frequents`, CM1 et CM2)", "", f"> {RELIRE.format('mots_frequents')}",
          "", "| Mot | Phrase | Orthographes fausses | Ce qui aide à l'écrire |", "|---|---|---|---|"]
texte += [f"| **{l['mot']}** | {l['phrase']} | {l['pieges'].replace(' | ', ', ')} | {l['regle']} |"
          for l in charger("mots_frequents")]
page.parent.mkdir(parents=True, exist_ok=True)
page.write_text("\n".join(texte) + "\n", encoding="utf-8")
print(f"{page} : 4 tables")
