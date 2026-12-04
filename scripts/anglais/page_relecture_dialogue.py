"""La page de relecture des tables du dialogue en anglais (lot 3, étape 3.3) : les 2 tables du générateur « Le
dialogue en anglais », pour que l'enseignant les relise avant de les valider. Chaque table avec ses sources, ce qui
est écarté (et pourquoi), ce que le générateur en tire (des questions tirées, avec leurs mauvaises réponses), et la
commande qui la valide ; pour les formules, les moments (deux formules d'un même moment ne sont jamais proposées
ensemble) ; pour les questions, les réponses, dont chacune ne doit répondre qu'à la sienne.

Usage (depuis Arrera-School-IA) : python -I scripts/anglais/page_relecture_dialogue.py <page.md>"""
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # le dépôt : -I n'y met pas le dossier courant
from generateur.procedural import tables  # noqa: E402
from generateur.procedural.anglais import dialogue  # noqa: E402

page = Path(sys.argv[1])


def ecartes(nom: str) -> str:
    """Ce qui est écarté, que dit l'en-tête du fichier (« # Écartés : … »)."""
    entete = (tables.DOSSIER / "anglais" / f"{nom}.yaml").read_text(encoding="utf-8").split("\ndescription:")[0]
    texte = entete.split("# Écartés : ")[1].split("\n# À relire")[0]
    return " ".join(ligne.removeprefix("#").strip() for ligne in texte.splitlines()).removesuffix(".")


def exemples(genre, nombre: int, graine: str) -> list[str]:
    rng, vus, lignes = random.Random(graine), set(), []
    while len(lignes) < nombre:
        s = genre(rng, "CE2")
        if s.cle in vus:
            continue
        vus.add(s.cle)
        lignes.append(f"| {s.enonce} | **{s.reponse}** | {' ; '.join(s.distracteurs)} |")
    return ["| Question | Réponse | Mauvaises réponses |", "|---|---|---|"] + lignes


def sources(table) -> list[str]:
    return ["Sources :"] + [f"- `{ident}` : {s['nom']} — <{s['url']}> (consulté le {s['consulte']}"
                            + (f", {s['licence']}" if s.get("licence") else "") + ")"
                            for ident, s in table.sources.items()]


formules, questions = tables.charger("anglais", "formules"), tables.charger("anglais", "questions")
moments: dict[str, list[str]] = {}
for l in formules.lignes:
    for moment in l["quand"].split(" ou "):
        moments.setdefault(moment, []).append(l["anglais"])

t = ["# Relecture : les tables du dialogue en anglais", "",
     "> Page générée depuis les tables (`scripts/anglais/page_relecture_dialogue.py`). **À relire, puis à valider**",
     "> (depuis `Arrera-School-IA`), table par table : la commande est sous chaque titre. Les formules et les",
     "> questions du programme (langues vivantes de 2026, BO n° 12 du 19 mars 2026 : la note dit la page et la classe) ;",
     "> le sens en français, celui du Wiktionnaire ou du Wiktionary, décision 5. **Second contrôle** fait",
     "> (`scripts/anglais/verifier_dialogue.py`) : chaque sens confronté à l'entrée de la formule ou de la question,",
     "> chaque citation du programme retrouvée à sa page, dans sa classe : aucun écart.", "",
     "Au **CE2**, l'anglais est écrit. Au **CP** et au **CE1**, il s'entend, sans être écrit : les formules seulement,",
     "« Écoute. Que veut dire ce que tu entends ? » (Thank you) → merci. Les mêmes tables servent.",
     "Trois genres :", "",
     "- **les formules**, dans les deux sens : « En anglais, que dit-on pour remercier ? » → Thank you ; « Que veut",
     "  dire « Good night » ? » → bonne nuit ;",
     "- **la question et sa réponse** : « On te demande « How old are you? ». Quelle réponse convient ? » → I'm",
     "  seven years old ;",
     "- **la réponse et sa question** : « On te répond « It's sunny ». Quelle était la question ? » → How's the",
     "  weather?",
     "",
     "La première mauvaise réponse est celle qui ressemble le plus à la bonne (How are you? et How old are you?) ;",
     "l'explication la signale (une formule, si elle ressemble vraiment).", "",
     f"## Les formules ({len(formules.lignes)})", "",
     "`.venv/bin/python -m generateur.procedural.tables relire anglais/formules --par \"…\"`", ""]
t += sources(formules)
t += ["", f"**Écartés** : {ecartes('formules')}.", "",
      "**Ce qu'il faut regarder** : chaque formule, son sens, la situation (elle fait l'énoncé : « En anglais, que",
      "dit-on *pour remercier* ? »), et **les moments** : deux formules d'un même moment ne sont jamais proposées",
      "ensemble, car l'une pourrait convenir à la place de l'autre. Une formule d'un autre moment ne doit jamais",
      "convenir à la situation (Thank you n'est jamais une façon de dire au revoir).", ""]
t += [f"- *{moment}* : {', '.join(noms)}" for moment, noms in moments.items()]
t += ["", "| Anglais | Sens | Situation | Quand | Source | Note |", "|---|---|---|---|---|---|"]
t += [f"| {l['anglais']} | {l['francais']} | {l['situation']} | {l['quand']} | {l['source']} | {l.get('note', '')} |"
      for l in formules.lignes]
t += ["", "Des questions tirées :", ""] + exemples(dialogue.formules, 6, "page-formules") + [""]
t += [f"## Les questions ({len(questions.lignes)})", "",
      "`.venv/bin/python -m generateur.procedural.tables relire anglais/questions --par \"…\"`", ""]
t += sources(questions)
t += ["", f"**Écartés** : {ecartes('questions')}.", "",
      "**Ce qu'il faut regarder** : chaque question, sa réponse, la question en français (elle sert à l'explication),",
      "et surtout que **chaque réponse ne réponde qu'à sa question** : les mauvaises réponses d'une question sont les",
      "réponses des autres (" + ", ".join(f"« {l['reponse']} »" for l in questions.lignes) + ").", "",
      "**« sujet »** : *soi*, les questions demandées pour « se présenter » ; *moment*, le temps et l'heure.", "",
      "| Question | Réponse | En français | Sujet | Source | Note |", "|---|---|---|---|---|---|"]
t += [f"| {l['question']} | {l['reponse']} | {l['francais']} | {l['sujet']} | {l['source']} | {l.get('note', '')} |"
      for l in questions.lignes]
t += ["", "Des questions tirées :", ""] + exemples(dialogue.reponses, 3, "page-reponses")
t += exemples(dialogue.questions, 3, "page-questions")[2:] + [""]

texte = "\n".join(t)
assert not re.search(r"\{|\}", texte), "une accolade oubliée"
page.write_text(texte, encoding="utf-8")
print(f"{page} : {len(t)} lignes")
