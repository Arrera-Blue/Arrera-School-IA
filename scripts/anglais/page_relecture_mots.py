"""La page de relecture des tables du vocabulaire anglais (lot 3, étape 3.2) : les 9 tables du générateur « Les mots
familiers en anglais », pour que l'enseignant les relise avant de les valider. Chaque table avec ses sources, les mots
écartés (et pourquoi), ce que le générateur en tire (des questions tirées, avec leurs mauvaises réponses), et la
commande qui la valide ; en tête, la règle 13 (le mot qui se devine du français) et ses cas limites.

Usage (depuis Arrera-School-IA) : python -I scripts/anglais/page_relecture_mots.py <page.md>"""
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # le dépôt : -I n'y met pas le dossier courant
from generateur.procedural import tables  # noqa: E402
from generateur.procedural.anglais import ecart, mots, se_devine  # noqa: E402

page = Path(sys.argv[1])
TITRES = {"couleurs": "Les couleurs", "corps": "Le corps", "emotions": "Les émotions", "famille": "La famille",
          "animaux": "Les animaux", "nourriture": "La nourriture", "ecole": "L'école", "meteo": "La météo",
          "vetements": "Les vêtements"}


def ecartes(nom: str) -> str:
    """Les mots écartés, que dit l'en-tête du fichier (« # Écartés : … »)."""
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


# les mots à la limite de la règle 13, dans toutes les tables de l'anglais
limites = [(l["anglais"], l["francais"]) for t in mots.TABLES for l in tables.charger("anglais", t).lignes
           if ecart(l["anglais"], l["francais"]) == 0.5]
calendrier = tables.charger("anglais", "calendrier")
limites_calendrier = [l["anglais"] for l in calendrier.lignes if ecart(l["anglais"], l["francais"]) == 0.5
                      and not se_devine(l["anglais"], l["francais"])]
total = sum(len(tables.charger("anglais", t).lignes) for t in mots.TABLES)

t = ["# Relecture : les tables du vocabulaire anglais (les mots familiers)", "",
     "> Page générée depuis les tables (`scripts/anglais/page_relecture_mots.py`). **À relire, puis à valider**",
     "> (depuis `Arrera-School-IA`), table par table : la commande est sous chaque titre. Les mots du programme",
     "> d'abord (langues vivantes de 2026, BO n° 12 du 19 mars 2026 : la note dit la page et la classe), puis d'autres",
     "> mots familiers du thème ; le sens en français, celui du Wiktionnaire (le Wiktionary pour 4 mots : 3 qu'il n'a",
     "> pas, et scared, qu'il n'a que comme verbe), décision 5. **Second contrôle** fait (`scripts/anglais/verifier_mots.py`) : chaque sens confronté à",
     "> l'entrée du mot, chaque citation du programme retrouvée à sa page, dans sa classe : aucun écart.",
     "> Ce qu'il faut regarder : **chaque mot et son sens**, et **les mots écartés** (sous chaque table).", "",
     f"{total} mots dans 9 tables. Au **CP** et au **CE1**, le mot s'entend, sans être écrit : « Écoute. Que veut dire ce",
     "mot ? » (dog) → chien ; tous les thèmes sauf la météo (dès le CE1) et les vêtements (au CE2). Au **CE2**, l'anglais",
     "est écrit, et chaque mot est demandé dans les deux sens : « Que veut dire « dog » ? » → chien ;",
     "« Comment dit-on chien en anglais ? » → dog. La première mauvaise réponse est le mot anglais qui ressemble le",
     "plus à la réponse (shirt et skirt, head et hand), que l'explication signale s'il ressemble vraiment (« « shirt » veut dire",
     "chemise. Attention : « skirt », c'est jupe. ») ; puis deux autres mots du même thème.", "",
     "## La règle 13 : le mot qui se devine du français", "",
     "Un mot anglais **se devine** quand il commence par les trois mêmes lettres que le mot français (January et",
     "janvier, grandmother et grand-mère), ou quand moins de la moitié de ses lettres changent (April et avril, cat",
     "et chat). Il n'est jamais demandé seul : il n'est pas dans les tables du vocabulaire. La règle est la même",
     "pour toutes les tables de l'anglais, calculée (`anglais.se_devine`) et vérifiée par les tests.", "",
     "**Ce qu'elle change à l'étape 3.1** : dans le calendrier, **April et May** se devinent aussi ; ils ne sont",
     "plus demandés seuls (seulement dans une date). Les mois demandés seuls : février, juin, juillet, août. **La",
     "table du calendrier a donc changé : elle est à valider avec celles-ci.**", "",
     "**À la limite** (la moitié des lettres changent), la table décide :", "",
     "| Mot | Décision |", "|---|---|"]
t += [f"| {en} ({fr}) | gardé : ne se devine pas |" for en, fr in limites]
t += [f"| {', '.join(limites_calendrier)} (calendrier) | demandés seuls, comme à l'étape 3.1 (June et July se "
      "confondent entre eux) |",
      "| blue (bleu), grey (gris) | laissés hors de la table des couleurs : « blue » s'écrit avec les lettres de "
      "« bleu » |", ""]

for nom in mots.TABLES:
    table = tables.charger("anglais", nom)
    t += [f"## {TITRES[nom]} ({len(table.lignes)})", "",
          f"`.venv/bin/python -m generateur.procedural.tables relire anglais/{nom} --par \"…\"`", "", "Sources :"]
    t += [f"- `{ident}` : {s['nom']} — <{s['url']}> (consulté le {s['consulte']}"
          + (f", {s['licence']}" if s.get("licence") else "") + ")" for ident, s in table.sources.items()]
    plus = [c for c in table.proprietes if c not in ("anglais", "francais")]  # les animaux : « ferme »
    t += ["", f"**Écartés** : {ecartes(nom)}.", ""]
    if plus:
        t += ["**« ferme »** : les animaux demandés pour « les animaux de la ferme ».", ""]
    t += [f"| Anglais | Français |{''.join(f' {c} |' for c in plus)} Source | Note |", "|---" * (4 + len(plus)) + "|"]
    t += [f"| {l['anglais']} | {l['francais']} |{''.join(f' {l[c]} |' for c in plus)} {l['source']} | {l.get('note', '')} |"
          for l in table.lignes]
    t += ["", "Des questions tirées :", ""] + exemples(getattr(mots, nom), 4, f"page-{nom}") + [""]

texte = "\n".join(t)
assert not re.search(r"\{|\}", texte.replace("{{", "")), "une accolade oubliée"
page.write_text(texte, encoding="utf-8")
print(f"{page} : {len(t)} lignes")
