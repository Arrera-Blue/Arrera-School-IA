"""Brouillon du référentiel de l'EMC du cycle 2 (lot 4, étape 4.1) : les « Contenus d'enseignement » de chaque classe,
mot pour mot, avec le titre de la classe, le thème et les notions abordées.

Le programme (annexe de l'arrêté du 29 mai 2024, BO n° 24 du 13 juin 2024) range, pour chaque classe (« CP : Se
reconnaitre comme individu et élève »…), des thèmes en tableaux à trois colonnes : « Notions abordées | Contenus
d'enseignement | Démarches et situations d'apprentissage possibles ». pypdf, en mode ordinaire, rend chaque colonne d'un
seul tenant (le mode mise en page ne rend rien sur ces pages) : les contenus sont des puces « » (U+F0B7), chacune
terminée par « ; » ou « . » en fin de ligne ; ce qui suit une puce terminée, sans nouvelle puce, est la colonne des
démarches. Les notions sont les mots qui précèdent une puce sur sa ligne, ou les lignes entre l'en-tête du tableau et
la première puce.

Les thèmes viennent du sommaire de l'annexe (page 4) ; la partie du cycle 2 s'arrête au titre du CM1.

Usage : python -I extraire_objectifs_emc_c2.py <bo24.pdf> -> JSON sur la sortie standard ; sur la sortie d'erreur,
ce qui est à relire."""
import json
import re
import sys

from pypdf import PdfReader

PUCE = ""
CLASSES = {"CP": "Se reconnaitre comme individu et élève", "CE1": "Respecter les autres",
           "CE2": "Apprendre ensemble et vivre ensemble"}
THEMES = {
    "CP": ["Connaissance et maîtrise de soi", "Les règles collectives et l’autonomie",
           "Règles d’hygiène et exigence d’intimité", "Être élève à l’école de la République"],
    "CE1": ["Altérité et sociabilité", "Règles collectives et prise d’initiative",
            "Principes et symboles de la République"],
    "CE2": ["L’engagement pour le bien commun", "La République et son fonctionnement"],
}
ENTETE = "Notions abordées Contenus d’enseignement Démarches et situations d’apprentissage possibles"


def lignes_du_cycle_2(pdf: str) -> list[str]:
    texte = []
    for page in PdfReader(pdf).pages:
        texte += [l.strip() for l in (page.extract_text() or "").splitlines()]
    debut = next(i for i, l in enumerate(texte) if l.startswith("CP : Se reconnaitre comme individu et élève")
                 and i > 0 and texte[i - 1].startswith("ÉCOLE ÉLÉMENTAIRE"))
    fin = next(i for i, l in enumerate(texte) if i > debut and l.startswith("CM1 : Faire société"))
    return [l for l in texte[debut:fin] if l and not l.startswith(("education.gouv.fr", "=== "))]


def recoller(texte: str, suite: str) -> str:
    """Un mot coupé en fin de ligne après un trait d'union est recollé sans espace."""
    return texte + suite if re.search(r"[a-zà-ÿ]-$", texte) else f"{texte} {suite}"


def extraire(pdf: str) -> list[dict]:
    blocs, classe, theme, puce, a_relire = [], None, None, None, []
    courtes: list[str] = []  # les lignes courtes qui précèdent une puce : ses notions (« Droits et devoirs », « de l’élève »)
    fermee = False           # une puce vient de se terminer par « ; » : une ligne en minuscule la continue
    for ligne in lignes_du_cycle_2(pdf):
        if m := re.match(r"^(CP|CE1|CE2) : (.+)$", ligne):
            classe = m[1]
            if m[2].strip() != CLASSES[classe]:
                a_relire.append(f"titre de classe inattendu : {ligne}")
            continue
        if classe and ligne.rstrip() in THEMES[classe]:
            theme = ligne.rstrip()
            blocs.append({"classe": classe, "titre_classe": CLASSES[classe], "theme": theme, "notions": [], "objectifs": []})
            courtes, fermee, puce = [], False, None
            continue
        if not theme or ligne.startswith(ENTETE):
            continue
        if PUCE in ligne:
            avant, _, apres = ligne.partition(PUCE)
            morceaux = courtes + ([avant.strip()] if avant.strip() else [])
            notions: list[str] = []  # une notion peut tenir sur deux lignes : « Dignité de la » + « personne humaine »
            for morceau in morceaux:
                if notions and (morceau[:1].islower() or notions[-1].endswith((" de", " de la", " et"))):
                    notions[-1] += " " + morceau
                else:
                    notions.append(morceau)
            blocs[-1]["notions"] += [x for x in notions if x not in blocs[-1]["notions"]]
            courtes, fermee = [], False
            puce = apres.strip()
        elif puce is not None:  # la suite de la puce en cours
            puce = recoller(puce, ligne.strip())
        elif fermee and ligne[:1].islower():  # « … dans la commune ; » + « connaître son rôle… » : la même case
            puce = recoller(blocs[-1]["objectifs"].pop(), ligne.strip())
            a_relire.append(f"puce continuée sans nouvelle puce : {puce[:60]}…")
        else:
            fermee = False
            courtes = courtes + [ligne.strip()] if len(ligne) < 35 and not ligne.rstrip().endswith((".", ";", ":", ")")) else []
            continue
        if puce.endswith((";", ".")):
            blocs[-1]["objectifs"].append(puce)
            fermee, puce = puce.endswith(";"), None
    if puce is not None:
        a_relire.append(f"puce non terminée : {puce}")
    for b in blocs:
        if not b["objectifs"]:
            a_relire.append(f"thème sans contenu : {b['classe']} {b['theme']}")
    for message in a_relire:
        print(message, file=sys.stderr)
    return blocs


if __name__ == "__main__":
    print(json.dumps(extraire(sys.argv[1]), ensure_ascii=False, indent=1))
