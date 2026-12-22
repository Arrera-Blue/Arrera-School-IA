"""La page de relecture des tables des accords du CM1 et du CM2 (lot 9, étape 9.5) : les déterminants en grille, les
adjectifs, les participes passés, les phrases avec avoir.

Usage : python -I page_relecture_accords_cm.py <generateur/procedural/donnees> <page.md>"""
import sys
from pathlib import Path

import yaml

donnees, page = Path(sys.argv[1]), Path(sys.argv[2])
charger = lambda nom: yaml.safe_load((donnees / "francais" / f"{nom}.yaml").read_text(encoding="utf-8"))["lignes"]
RELIRE = '`.venv/bin/python -m generateur.procedural.tables relire francais/{} --par "…"`'
QUI = {"aucune": "", "moi": "à moi", "toi": "à toi", "lui": "à lui, à elle", "nous": "à nous", "vous": "à vous",
       "eux": "à eux, à elles"}
SORTE = {"article_defini": "article défini", "article_indefini": "article indéfini", "demonstratif": "démonstratif",
         "possessif": "possessif"}

texte = ["# Relecture : les tables des accords du CM1 et du CM2", "",
         "> Page générée depuis les tables. **À relire, puis à valider** (depuis `Arrera-School-IA`), table par table : la",
         "> commande est sous chaque titre. Les tables du cycle 2 (`noms`, `adjectifs`…) ne changent pas.", "",
         "## Les déterminants (`francais/determinants`)", "", f"> {RELIRE.format('determinants')}", "",
         "> Au singulier : devant une consonne, puis devant une voyelle ou un h muet (« cet arbre », « mon école »).", "",
         "| Sorte | | masc. sing. | masc. sing. (voyelle) | fém. sing. | fém. sing. (voyelle) | pluriel |",
         "|---|---|---|---|---|---|---|"]
dets = charger("determinants")
for sorte, personne in dict.fromkeys((d["sorte"], d["personne"]) for d in dets):
    case = lambda g, n, v: next(d["forme"] for d in dets if (d["sorte"], d["personne"], d["genre"], d["nombre"], d["voyelle"])
                                == (sorte, personne, g, n, v))
    texte.append(f"| {SORTE[sorte]} | {QUI[personne]} | {case('m', 's', 'non')} | {case('m', 's', 'oui')} | "
                 f"{case('f', 's', 'non')} | {case('f', 's', 'oui')} | {case('m', 'p', 'non')} |")
texte += ["", "## Les adjectifs du CM (`francais/adjectifs_cm`)", "", f"> {RELIRE.format('adjectifs_cm')}", "",
          "| masc. sing. | fém. sing. | masc. plur. | fém. plur. | place | pour |", "|---|---|---|---|---|---|"]
texte += [f"| {l['ms']} | {l['fs']} | {l['mp']} | {l['fp']} | {l['place']} | {l['pour']} |" for l in charger("adjectifs_cm")]
texte += ["", "## Les participes passés (`francais/participes`)", "", f"> {RELIRE.format('participes')}", "",
          "| infinitif | auxiliaire | masc. sing. | fém. sing. | masc. plur. | fém. plur. |", "|---|---|---|---|---|---|"]
texte += [f"| {l['infinitif']} | {l['auxiliaire']} | {l['ms']} | {l['fs']} | {l['mp']} | {l['fp']} |"
          for l in charger("participes")]
texte += ["", "## Les phrases avec avoir (`francais/participes_avoir`, CM2)", "", f"> {RELIRE.format('participes_avoir')}",
          "", "> Le COD placé avant le verbe : le participe s'accorde avec lui ; après : il ne s'accorde pas.", "",
          "| Phrase | Verbe | COD | Place | Réponse |", "|---|---|---|---|---|"]
texte += [f"| {l['phrase']} | {l['infinitif']} | {l['cod']} | {l['place']} | **{l['reponse']}** |"
          for l in charger("participes_avoir")]
page.parent.mkdir(parents=True, exist_ok=True)
page.write_text("\n".join(texte) + "\n", encoding="utf-8")
print(f"{page} : 4 tables")
