"""Les techniques des arts plastiques, du CP au CE2 (lot 6, étape 6.5 : docs/Generateur-Procedural/lot-6-arts-plastiques.md
§6.7).

Le programme : « Représenter le monde environnant ou donner forme à son imaginaire en explorant la diversité des
domaines (dessin, collage, modelage, sculpture, photographie …) » (un QCM : décision 10 du 10/12) ; il nomme aussi des
gestes (« modeler, creuser », « coller, superposer ») et des outils et matériaux (« craies », « argile »). Tout se lit
dans une table sourcée et relue (donnees/arts-plastiques/techniques.yaml : les définitions du TLFi, le sens des arts
plastiques) : chaque ligne est une question entière ; jamais deux domaines qui se recouvrent face à face (le modelage et
la sculpture, le dessin et la peinture au pinceau).
"""

import random

from generateur.procedural import Precision, Squelette, lecture_de_table
from generateur.procedural.arts_plastiques import CYCLE_2

NOM, TITRE, NOTION, NIVEAU = "techniques", "Les techniques", "les techniques des arts plastiques", "CE1"
MATIERE, NIVEAUX = "arts-plastiques", CYCLE_2
TABLES = ("techniques",)
MOTS_CLES = ("modelage", "modeler", "collage", "sculpt", "dessin", "photograph", "techniques", "domaines", "gestes",
             "outils", "pinceau", "argile", "craie", "superposer", "creuser")
# les couleurs : leur générateur ; « la peinture » seule n'est pas un mot-clé (« les couleurs en peinture »)
EXCLUS = ("couleur",)

PRECISIONS = (
    Precision(r"gestes?|modeler\b|creuser|superposer", "les gestes", ("gestes",)),
    Precision(r"outils?|pinceaux?|craies?|argile|materiaux?", "les outils et les matériaux", ("outils",)),
    # les noms des domaines, pas les verbes : « les outils pour peindre et dessiner » ne demande pas les domaines
    Precision(r"domaines?|modelage|collage|sculpt|\bdessins?\b|photograph|\bpeintures?\b", "les domaines", ("domaines",)),
)


def _question(genre: str, rng: random.Random, niveau: str) -> Squelette:
    return lecture_de_table.question(MATIERE, "techniques", NOM, genre, rng, niveau)


def domaines(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """Le modelage, le collage, le dessin, la peinture ; au CE1, la photographie, la sculpture."""
    return _question("domaines", rng, niveau)


def gestes(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """Superposer, creuser."""
    return _question("gestes", rng, niveau)


def outils(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """Le pinceau, l'argile, la craie."""
    return _question("outils", rng, niveau)


GENRES = (domaines, gestes, outils)
CLASSES_DU_GENRE = {"domaines": CYCLE_2, "gestes": ("CE1", "CE2"), "outils": CYCLE_2}
# l'objectif du programme : « Représenter le monde environnant… en explorant la diversité des domaines » (décision 10)
ATTENDUS = {g.__name__: {c: (f"arts-plastiques.{c.lower()}.experimenter-produire-creer.04",)
                         for c in CLASSES_DU_GENRE[g.__name__]} for g in GENRES}
