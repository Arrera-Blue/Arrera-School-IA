"""Les couleurs en peinture, du CP au CE2 (lot 6, étape 6.4 : docs/Generateur-Procedural/lot-6-arts-plastiques.md §6.6).

Le programme : « Expérimenter les effets des couleurs… » ; « Agir […] sur les couleurs (mélanges, dégradés, contrastes,
etc.) ». Au CP, les trois couleurs primaires, les trois mélanges, éclaircir et foncer ; au CE1, les couleurs secondaires,
que mélanger pour obtenir une couleur, les couleurs chaudes et froides ; au CE2, les mêmes questions, et deux de plus.

Tout se lit dans une table sourcée et relue (donnees/arts-plastiques/couleurs.yaml) : chaque ligne est une question
entière ; une convention n'est demandée qu'avec son cadre dit (« en peinture » : les primaires de l'école, le jaune, le
rouge magenta et le bleu cyan ; décision 3 du 10/12), jamais au-delà de ce que dit la source. Une question de mélange
porte une figure : les pastilles des couleurs (« jaune + bleu cyan = ? », moteur/figures.py), toujours avec leur nom
écrit (décision 6) ; l'énoncé dit tout en mots, pour la voix et pour qui ne voit pas les couleurs.
"""

import random

from generateur.procedural import Precision, Squelette, lecture_de_table
from generateur.procedural.arts_plastiques import CYCLE_2

NOM, TITRE, NOTION, NIVEAU = "couleurs", "Les couleurs", "les couleurs en peinture", "CE1"
MATIERE, NIVEAUX = "arts-plastiques", CYCLE_2
TABLES = ("couleurs",)
MOTS_CLES = ("couleur", "melang", "primaire", "secondaire", "chaude", "froide", "nuance", "eclairc", "foncer")
# la lumière (l'arc-en-ciel, les écrans) n'est pas la peinture ; les couleurs en anglais, le vocabulaire des couleurs
EXCLUS = ("arc-en-ciel", "arc en ciel", "lumiere", "ecran", "anglais", "vocabulaire des couleurs")

PRECISIONS = (
    Precision(r"\bprimaires?\b", "les couleurs primaires", ("primaires",)),
    Precision(r"\bsecondaires?\b", "les couleurs secondaires", ("secondaires",)),
    Precision(r"melang", "les mélanges", ("melanges",)),
    Precision(r"chaudes?|froides?", "les couleurs chaudes et froides", ("chaudes_froides",)),
    Precision(r"eclairc|foncer|plus claire|plus foncee|nuances?", "éclaircir et foncer", ("nuances",)),
)


def _figure(ligne: dict) -> dict | None:
    """« jaune + bleu cyan = ? » → la figure des pastilles ; « non » → pas de figure."""
    if ligne["figure"] == "non":
        return None
    gauche, droite = ligne["figure"].split(" = ")
    return {"genre": "melange", "couleurs": [x.strip() for x in gauche.split(" + ")] + [droite.strip()]}


def _question(genre: str, rng: random.Random, niveau: str) -> Squelette:
    return lecture_de_table.question(MATIERE, "couleurs", NOM, genre, rng, niveau, _figure)


def primaires(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """Combien, lesquelles, laquelle l'est ou ne l'est pas ; au CE2, celle qui n'entre pas dans un mélange."""
    return _question("primaires", rng, niveau)


def melanges(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """Au CP, ce que donnent deux primaires (avec les pastilles) ; au CE1, que mélanger, qu'ajouter pour obtenir une couleur."""
    return _question("melanges", rng, niveau)


def secondaires(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """Lesquelles, laquelle l'est ou ne l'est pas, comment on les obtient."""
    return _question("secondaires", rng, niveau)


def nuances(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """Éclaircir avec du blanc, foncer avec du noir ; au CE2, la couleur la plus claire."""
    return _question("nuances", rng, niveau)


def chaudes_froides(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """Les cas nets seulement (décision 4) : le rouge, l'orange et le jaune sont chaudes, le bleu froide."""
    return _question("chaudes_froides", rng, niveau)


GENRES = (primaires, melanges, secondaires, nuances, chaudes_froides)
CLASSES_DU_GENRE = {"primaires": CYCLE_2, "melanges": CYCLE_2, "nuances": CYCLE_2, "secondaires": ("CE1", "CE2"),
                    "chaudes_froides": ("CE1", "CE2")}
# l'objectif du programme (arts-plastiques-cp.yaml…) : un programme de cycle, le même libellé dans les trois classes
ATTENDUS = {g.__name__: {c: (f"arts-plastiques.{c.lower()}.expression-emotions.02",) for c in CLASSES_DU_GENRE[g.__name__]}
            for g in GENRES}
