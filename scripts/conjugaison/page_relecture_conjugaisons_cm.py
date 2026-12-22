"""La page de relecture des tables de conjugaison du CM1 et du CM2 (lot 9, étape 9.4) : une grille par verbe, comme celle
du cycle 2 (page_relecture_conjugaisons.py), pour `francais/conjugaisons_cm`, puis `terminaisons_cm` et `marques`.

Usage : python -I page_relecture_conjugaisons_cm.py <generateur/procedural/donnees> <page.md>"""
import sys
from pathlib import Path

import yaml

donnees, page = Path(sys.argv[1]), Path(sys.argv[2])
charger = lambda nom: yaml.safe_load((donnees / "francais" / f"{nom}.yaml").read_text(encoding="utf-8"))
conj, term, marques = charger("conjugaisons_cm"), charger("terminaisons_cm"), charger("marques")
TEMPS = {"present": "Présent", "imparfait": "Imparfait", "futur": "Futur", "passe_compose": "Passé composé",
         "passe_simple": "Passé simple", "plus_que_parfait": "Plus-que-parfait"}
PERSONNES = ("je", "tu", "il", "nous", "vous", "ils")
CLASSE = {"CM1": "au CM1", "CM2": "au CM2"}
RELIRE = '`.venv/bin/python -m generateur.procedural.tables relire francais/{} --par "…"`'


def ecrite(pronom: str, forme: str) -> str:
    return f"j'{forme}" if pronom == "je" and forme[0] in "aeéèêiîoôuy" else f"{pronom} {forme}"


lignes = conj["lignes"]
verbes = list(dict.fromkeys(l["infinitif"] for l in lignes))
texte = [
    "# Relecture : les conjugaisons du CM1 et du CM2 (`francais/conjugaisons_cm`)", "",
    f"> Page générée depuis la table ({len(lignes)} formes, {len(verbes)} verbes). **À relire, puis à valider** (depuis",
    f"> `Arrera-School-IA`) : {RELIRE.format('conjugaisons_cm')}. Chaque forme a déjà été comparée à Verbiste par le",
    "> programme : identiques toutes. La table du cycle 2 (`francais/conjugaisons`) ne change pas.",
    "> Ce qu'il faut regarder : les formes, et **ce que chaque classe voit** : au CM1, les verbes du 2e groupe et ceux du",
    "> 1er groupe dont le radical change, aux 4 temps du cycle 2 ; au CM2, le passé simple et le plus-que-parfait de tous",
    "> les verbes. Une case « — » : exprès (avec être, seulement il et ils ; céder n'a pas de futur, deux graphies",
    "> justes ; les autres temps des verbes du cycle 2 sont dans sa table).", ""]
for verbe in verbes:
    du_verbe = [l for l in lignes if l["infinitif"] == verbe]
    temps = [t for t in TEMPS if any(l["temps"] == t for l in du_verbe)]
    quand = " ; ".join(f"{TEMPS[t].lower()} {CLASSE[next(l['depuis'] for l in du_verbe if l['temps'] == t)]}" for t in temps)
    texte += [f"## {verbe}", "", f"*{quand}*", "", "| | " + " | ".join(TEMPS[t] for t in temps) + " |",
              "|---|" + "---|" * len(temps)]
    for p in PERSONNES:
        cases = [ecrite(p, l["forme"]) if (l := next((x for x in du_verbe if x["temps"] == t and x["personne"] == p), None))
                 else "—" for t in temps]
        texte.append(f"| **{p}** | " + " | ".join(cases) + " |")
    texte.append("")
texte += ["# Relecture : les terminaisons du CM (`francais/terminaisons_cm`)", "",
          f"> Le passé simple des verbes en -er (CM2) ; les verbes du 2e groupe (pour les explications). À valider :",
          f"> {RELIRE.format('terminaisons_cm')}", "", "| | -er, passé simple | 2e groupe, présent | imparfait | futur | passé simple |",
          "|---|---|---|---|---|---|"]
for p in PERSONNES:
    case = lambda g, t: next(l["terminaison"] for l in term["lignes"] if (l["groupe"], l["temps"], l["personne"]) == (g, t, p))
    texte.append(f"| **{p}** | {case('1', 'passe_simple')} | " + " | ".join(case("2", t) for t in
                                                                           ("present", "imparfait", "futur", "passe_simple")) + " |")
texte += ["", "# Relecture : les marques de temps et de personne (`francais/marques`)", "",
          "> La terminaison est la marque de temps, puis la marque de personne (le programme du CM1 : « les marques de temps",
          f"> de l'imparfait (-ai-, -i-) ; du futur (-r-) »). À valider : {RELIRE.format('marques')}", "",
          "| | Imparfait (temps + personne) | Futur (temps + personne) |", "|---|---|---|"]
for p in PERSONNES:
    m = {l["temps"]: f"{l['marque_de_temps']} + {l['marque_de_personne']}" for l in marques["lignes"] if l["personne"] == p}
    texte.append(f"| **{p}** | {m['imparfait']} | {m['futur']} |")
page.parent.mkdir(parents=True, exist_ok=True)
page.write_text("\n".join(texte) + "\n", encoding="utf-8")
print(f"{page} : {len(verbes)} grilles")
