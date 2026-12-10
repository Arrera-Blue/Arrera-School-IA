"""Brouillon du référentiel des arts plastiques du cycle 2 (lot 6, étape 6.1) : les « Compétences travaillées », les
« Attendus de fin de cycle » et les « Connaissances et compétences associées » de chaque question, mot pour mot.

Le programme du cycle 2 (annexe 1 de l'arrêté du 17 juillet 2020, BO n° 31 du 30 juillet 2020) est écrit **par
cycle**, pas par classe. La partie « Arts plastiques » (volet 3, « Enseignements artistiques ») a trois tableaux, que
pypdf rend en mode ordinaire :
- les compétences travaillées : l'intitulé de la compétence (sur une ou deux lignes), ses items « - … », puis les
  domaines du socle (« 1, 2,4, 5 ») ;
- les attendus de fin de cycle : des items « - … » ;
- les trois questions (« La représentation du monde »…) : deux colonnes ; la colonne de gauche (les connaissances et
  compétences associées, des items « - … » terminés par un point) d'abord, puis celle de droite (les exemples de
  situations, que le référentiel ne relève pas).

Usage : python -I extraire_objectifs_arts_c2.py <annexe1.pdf> -> JSON sur la sortie standard ; sur la sortie d'erreur,
ce qui est à relire."""
import json
import re
import sys

from pypdf import PdfReader

QUESTIONS = ["La représentation du monde", "L’expression des émotions", "La narration et le témoignage par les images"]
SOCLE = re.compile(r"^\d+(?:, ?\d+)*$")


def lignes_des_arts(pdf: str) -> list[str]:
    texte = []
    for page in PdfReader(pdf).pages:
        texte += [l.strip() for l in (page.extract_text() or "").splitlines()]
    texte = [l for l in texte if l and not l.startswith("©")]
    # le titre de la partie (le sommaire a aussi une ligne « Arts plastiques ») : suivi de son premier paragraphe
    debut = next(i for i, l in enumerate(texte)
                 if l == "Arts plastiques" and texte[i + 1].startswith("L’enseignement des arts plastiques"))
    fin = next(i for i, l in enumerate(texte) if i > debut and l.startswith("Croisements entre enseignements"))
    return texte[debut:fin]


def recoller(texte: str, suite: str) -> str:
    """Un mot coupé en fin de ligne après un trait d'union est recollé sans espace."""
    return texte + suite if re.search(r"[a-zà-ÿ]-$", texte) else f"{texte} {suite}"


def competences(lignes: list[str], a_relire: list[str]) -> list[dict]:
    debut = lignes.index("Compétences travaillées Domaines du socle") + 1
    fin = next(i for i, l in enumerate(lignes) if l.startswith("Ces compétences sont développées"))
    blocs, intitule, item = [], None, None
    for ligne in lignes[debut:fin]:
        if SOCLE.match(ligne):  # la fin d'une compétence : les domaines du socle
            if item:
                blocs[-1]["objectifs"].append(item)
            blocs[-1]["socle"] = ligne
            intitule, item = None, None
        elif ligne.startswith("- "):
            if intitule is not None:  # le premier item : l'intitulé est complet
                blocs.append({"theme": intitule, "objectifs": []})
                intitule = None
            elif item:
                blocs[-1]["objectifs"].append(item)
            item = ligne[2:].strip()
        elif item is not None:
            item = recoller(item, ligne)
        else:  # l'intitulé, sur une ou deux lignes
            intitule = ligne if intitule is None else recoller(intitule, ligne)
    if len(blocs) != 4:
        a_relire.append(f"{len(blocs)} compétences au lieu de 4")
    return blocs


def attendus_fin_de_cycle(lignes: list[str], a_relire: list[str]) -> list[str]:
    debut = lignes.index("Attendus de fin de cycle") + 1
    items: list[str] = []
    for ligne in lignes[debut:]:
        if ligne.startswith("Connaissances et"):
            break
        if ligne.startswith("- "):
            items.append(ligne[2:].strip())
        elif items:
            items[-1] = recoller(items[-1], ligne)
    if len(items) != 5:
        a_relire.append(f"{len(items)} attendus de fin de cycle au lieu de 5")
    return items


def connaissances(lignes: list[str], a_relire: list[str]) -> list[dict]:
    """La colonne de gauche de chaque question : des items « - … » terminés par un point ; ce qui suit un item terminé,
    sans nouveau tiret, est la colonne de droite."""
    blocs, item = [], None
    debut = next(i for i, l in enumerate(lignes) if l.startswith("Exemples de situations"))
    for ligne in lignes[debut:]:
        if ligne in QUESTIONS:
            blocs.append({"theme": ligne, "objectifs": []})
            item = None
        elif not blocs:
            continue
        elif ligne.startswith("- "):
            item = ligne[2:].strip()
        elif item is not None:
            item = recoller(item, ligne)
        else:
            continue
        if item is not None and item.endswith((".", "…")):
            blocs[-1]["objectifs"].append(item)
            item = None
    if [b["theme"] for b in blocs] != QUESTIONS:
        a_relire.append(f"questions trouvées : {[b['theme'] for b in blocs]}")
    return blocs


def extraire(pdf: str) -> dict:
    lignes, a_relire = lignes_des_arts(pdf), []
    resultat = {"competences": competences(lignes, a_relire),
                "attendus_fin_de_cycle": attendus_fin_de_cycle(lignes, a_relire),
                "questions": connaissances(lignes, a_relire)}
    # pypdf coupe parfois un mot d'une espace (« artistiqu e », « dès l e ») : à relire sur la page
    textes = [t for g in ("competences", "questions") for b in resultat[g] for t in (b["theme"], *b["objectifs"])]
    for texte in textes + resultat["attendus_fin_de_cycle"]:
        if coupe := re.search(r"[a-zà-ÿœ]{2,} (?!à\b|y\b|a\b)[a-zà-ÿ](?![\w’'])", texte):
            a_relire.append(f"un mot coupé ? « {coupe.group(0)} » dans : {texte[:70]}")
    for message in a_relire:
        print(message, file=sys.stderr)
    return resultat


if __name__ == "__main__":
    print(json.dumps(extraire(sys.argv[1]), ensure_ascii=False, indent=1))
