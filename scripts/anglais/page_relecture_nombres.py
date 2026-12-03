"""La page de relecture des tables de l'anglais, « les nombres et le temps » (lot 3, étape 3.1) : les noms des nombres
et le calendrier, pour que l'enseignant les relise avant de les valider. Chaque table avec ses sources, ce que le
générateur en tire (des questions tirées, avec leurs mauvaises réponses), et la commande qui la valide.

Usage (depuis Arrera-School-IA) : python -I scripts/anglais/page_relecture_nombres.py <page.md>"""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # le dépôt : -I n'y met pas le dossier courant
from generateur.procedural import tables  # noqa: E402
from generateur.procedural.anglais import nombres  # noqa: E402

page = Path(sys.argv[1])


def titre(nom: str, texte: str, table: tables.Table) -> list[str]:
    t = [f"## {texte} ({len(table.lignes)})", "",
         f"`.venv/bin/python -m generateur.procedural.tables relire anglais/{nom} --par \"…\"`", "", "Sources :"]
    t += [f"- `{ident}` : {s['nom']} — <{s['url']}> (consulté le {s['consulte']}"
          + (f", {s['licence']}" if s.get("licence") else "") + ")" for ident, s in table.sources.items()]
    return t + [""]


def exemples(genre, nombre: int, graine: str) -> list[str]:
    rng, vus, lignes = random.Random(graine), set(), []
    while len(lignes) < nombre:
        s = genre(rng, "CE2")
        if s.cle in vus:
            continue
        vus.add(s.cle)
        lignes.append(f"| {s.enonce} | **{s.reponse}** | {' ; '.join(s.distracteurs)} |")
    return ["| Question | Réponse | Mauvaises réponses |", "|---|---|---|"] + lignes


t = ["# Relecture : les tables de l'anglais (les nombres et le temps)", "",
     "> Page générée depuis les tables (`scripts/anglais/page_relecture_nombres.py`). **À relire, puis à valider**",
     "> (depuis `Arrera-School-IA`), table par table : la commande est sous chaque titre. Les exemples du programme",
     "> d'abord (langues vivantes de 2026, BO n° 12 du 19 mars 2026), puis le Wiktionary (la graphie britannique) et",
     "> le Wiktionnaire (le sens en français), décision 5. **Second contrôle** fait : chaque ligne, et chaque nombre de",
     "> 1 à 99 formé par le générateur, confrontés aux pages des sources (`scripts/anglais/verifier_nombres_calendrier.py`) :",
     "> aucun écart. Ce qu'il faut regarder : **chaque mot**, et **ce qui n'est jamais demandé** (dit sous chaque table).",
     "", "Au **CE2**, l'anglais est écrit. Au **CP** et au **CE1**, il s'entend, sans être écrit : les nombres (jusqu'à",
     "10, jusqu'à 31) et les jours, « Écoute. Quel jour entends-tu ? » (Tuesday) → mardi. Les mêmes tables servent.",
     ""]

table = tables.charger("anglais", "nombres")
t += titre("nombres", "Les noms des nombres", table)
t += ["> Questions : « Quel nombre s'écrit « fourteen » en anglais ? » → 14 ; « Comment écrit-on 40 en anglais ? » →",
      "> forty. Au CE2, une fois sur deux jusqu'à 20, une fois sur deux de 21 à 100. Les mauvaises réponses : -teen et",
      "> -ty (fourteen et forty), les chiffres inversés (42 et 24), twelve et twenty, les voisins. **Jamais** : zéro",
      "> (zero, nought ou oh selon les usages), « a hundred » en mauvaise réponse (juste aussi), « six » seul (il",
      "> s'écrit comme en français : colonne « transparent »).", "",
      "| Nombre | Cardinal | Ordinal | Transparent | Source | Note |", "|---|---|---|---|---|---|"]
t += [f"| {l['nombre']} | {l['cardinal']} | {l['ordinal']} | {l['transparent']} | {l['source']} | {l.get('note', '')} |"
      for l in table.lignes]
t += ["", "**Formés par le générateur** (la dizaine, un trait d'union, l'unité ; pour l'ordinal, seul le dernier mot "
      "change) : " + ", ".join(f"{n} {nombres.en_lettres(n)}" for n in (21, 34, 42, 57, 68, 75, 89, 99))
      + " ; les ordinaux des dates : " + ", ".join(f"{n} {nombres.ordinal(n)}" for n in range(21, 32)) + ".", ""]
t += exemples(nombres.nombre, 8, "page-nombres") + [""]

table = tables.charger("anglais", "calendrier")
t += titre("calendrier", "Le calendrier", table)
t += ["> Questions : « Que veut dire « Tuesday » ? » → mardi ; « Comment dit-on juin en anglais ? » → June ; la date,",
      "> « Que veut dire « the third of December » ? » → le 3 décembre ; l'heure ronde, « Que veut dire « It's eight",
      "> o'clock » ? » → Il est 8 heures. Les mauvaises réponses : Tuesday et Thursday, Saturday et Sunday, June et",
      "> July, March et May ; third et thirteenth, thirtieth, twenty-third. **Jamais** : un mois « transparent » seul",
      "> (il se devine du français, règle 13 : janvier, mars, avril, mai, septembre à décembre ; il ne sert que dans",
      "> une date, où la question porte sur le jour ; à la limite, février, juin et août sont demandés) ; le premier",
      "> jour de la semaine ; la date à l'américaine (« December 3rd ») ;",
      "> « twelve o'clock » (midi ou minuit) ; 20 heures pour « eight o'clock » ; un jour qui n'existe pas (le 31 avril,",
      "> le 29 février).", "",
      "| Suite | Rang | Anglais | Français | Transparent | Source | Note |", "|---|---|---|---|---|---|---|"]
t += [f"| {l['suite']} | {l['rang']} | {l['anglais']} | {l['francais']} | {l['transparent']} | {l['source']} | "
      f"{l.get('note', '')} |" for l in table.lignes]
t += ["", "Des questions tirées :", ""]
t += exemples(nombres.jour, 4, "page-jours") + [""] + exemples(nombres.mois, 4, "page-mois") + [""]
t += exemples(nombres.date, 4, "page-dates") + [""] + exemples(nombres.heure, 4, "page-heures") + [""]

page.write_text("\n".join(t), encoding="utf-8")
print(f"{page} : {len(t)} lignes")
