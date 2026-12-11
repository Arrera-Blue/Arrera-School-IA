"""Brouillon du référentiel de l'éducation musicale du cycle 2 (lot 7, étape 7.1) : les « Compétences travaillées », les
« Attendus de fin de cycle » et les « Connaissances et compétences associées » de chaque compétence, mot pour mot.

Le programme du cycle 2 (annexe 1 de l'arrêté du 17 juillet 2020, BO n° 31 du 30 juillet 2020) est écrit **par
cycle**. La partie « Éducation musicale » (volet 3, « Enseignements artistiques ») a trois tableaux, que pypdf rend en
mode ordinaire :
- les compétences travaillées : l'intitulé (« Chanter »…), ses items « - … », puis les domaines du socle (« 1.4, 5 ») ;
- les attendus de fin de cycle : des items « - … » ;
- les connaissances et compétences associées : pour chaque compétence, la colonne de gauche d'abord, avec deux sortes de
  puces : « - » (les compétences associées) et « » (U+F0A7 : les connaissances), chacune terminée par un point ; puis la
  colonne de droite (les exemples de situations, que le référentiel ne relève pas).

Usage : python -I extraire_objectifs_musique_c2.py <annexe1.pdf> -> JSON sur la sortie standard ; sur la sortie
d'erreur, ce qui est à relire."""
import json
import re
import sys

from pypdf import PdfReader

COMPETENCES = ["Chanter", "Écouter, comparer", "Explorer et imaginer", "Échanger, partager"]
SOCLE = re.compile(r"^\d+(?:\.\d+)?(?:, ?\d+(?:\.\d+)?)*$")
PUCE = "\uf0a7"


def lignes_de_la_musique(pdf: str) -> list[str]:
    texte = []
    for page in PdfReader(pdf).pages:
        texte += [l.strip() for l in (page.extract_text() or "").splitlines()]
    texte = [l for l in texte if l and not l.startswith("©")]
    debut = next(i for i, l in enumerate(texte)
                 if l == "Éducation musicale" and texte[i + 1].startswith("L’éducation musicale développe"))
    fin = next(i for i, l in enumerate(texte) if i > debut and l.startswith("Repères de progressivité"))
    return texte[debut:fin]


def recoller(texte: str, suite: str) -> str:
    return texte + suite if re.search(r"[a-zà-ÿ]-$", texte) else f"{texte} {suite}"


def competences(lignes: list[str], a_relire: list[str]) -> list[dict]:
    debut = lignes.index("Compétences travaillées Domaines du socle") + 1
    fin = lignes.index("Attendus de fin de cycle")
    blocs, item = [], None
    for ligne in lignes[debut:fin]:
        if SOCLE.match(ligne):
            if item:
                blocs[-1]["objectifs"].append(item)
            blocs[-1]["socle"] = ligne
            item = None
        elif ligne in COMPETENCES:
            blocs.append({"theme": ligne, "objectifs": []})
        elif ligne.startswith("- "):
            if item:
                blocs[-1]["objectifs"].append(item)
            item = ligne[2:].strip()
        elif item is not None:
            item = recoller(item, ligne)
    if [b["theme"] for b in blocs] != COMPETENCES:
        a_relire.append(f"compétences trouvées : {[b['theme'] for b in blocs]}")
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
    if len(items) != 4:
        a_relire.append(f"{len(items)} attendus de fin de cycle au lieu de 4")
    return items


def connaissances(lignes: list[str], a_relire: list[str]) -> list[dict]:
    """La colonne de gauche de chaque compétence : les puces « - » (compétences) et « » (connaissances), chacune
    terminée par un point ; ce qui suit une puce terminée, sans nouvelle puce, est la colonne de droite."""
    debut = lignes.index("Connaissances et compétences associées")
    blocs, item, sorte = [], None, None
    for ligne in lignes[debut:]:
        if ligne in COMPETENCES:
            blocs.append({"theme": ligne, "competences": [], "connaissances": []})
            item = None
            continue
        if not blocs:
            continue
        if ligne.startswith("- "):
            item, sorte = ligne[2:].strip(), "competences"
        elif ligne.startswith(PUCE):
            item, sorte = ligne[1:].strip(), "connaissances"
        elif item is not None:
            item = recoller(item, ligne)
        else:
            continue
        if item.endswith((".", "…")):
            blocs[-1][sorte].append(item)
            item = None
    if [b["theme"] for b in blocs] != COMPETENCES:
        a_relire.append(f"compétences des connaissances : {[b['theme'] for b in blocs]}")
    return blocs


def extraire(pdf: str) -> dict:
    lignes, a_relire = lignes_de_la_musique(pdf), []
    resultat = {"competences": competences(lignes, a_relire),
                "attendus_fin_de_cycle": attendus_fin_de_cycle(lignes, a_relire),
                "connaissances": connaissances(lignes, a_relire)}
    # pypdf coupe parfois un mot d'une espace (« mo bilisation ») : à relire sur la page
    textes = [*resultat["attendus_fin_de_cycle"]]
    for b in resultat["competences"]:
        textes += b["objectifs"]
    for b in resultat["connaissances"]:
        textes += b["competences"] + b["connaissances"]
    for texte in textes:
        if coupe := re.search(r"[a-zà-ÿœ]{2,} (?!à\b|y\b|a\b)[a-zà-ÿ](?![\w’'])", texte):
            a_relire.append(f"un mot coupé ? « {coupe.group(0)} » dans : {texte[:70]}")
    for message in a_relire:
        print(message, file=sys.stderr)
    return resultat


if __name__ == "__main__":
    print(json.dumps(extraire(sys.argv[1]), ensure_ascii=False, indent=1))
