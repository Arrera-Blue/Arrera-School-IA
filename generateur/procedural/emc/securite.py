"""La sécurité, du CP au CE2 (lot 4, étape 4.5 : docs/Generateur-Procedural/lot-4-emc.md §6.5).

Au CP, « identifier les risques et les dangers de son environnement immédiat » : le piéton (l'attestation de première
éducation à la route) ; au CE1, « identifier les dangers » et « donner l'alerte (savoir où trouver les numéros
d'urgence) » : le piéton hors de la ville, les numéros d'urgence, le numéro national contre le harcèlement (décision 6 du
08/12) ; au CE2, les mêmes questions, en révision.

Tout se lit dans une table sourcée et relue (donnees/emc/securite.yaml : le dépliant « Être piéton » de la Sécurité
routière, service-public.fr). Les situations de harcèlement, les dangers de la maison, les gestes de premiers secours et
le message d'alerte restent au modèle : aucune source lue ne les fixe, ou ce sont des situations à juger.
"""

import random

from generateur.procedural import Precision, Squelette
from generateur.procedural.emc import CYCLE_2, lecture

NOM, TITRE, NOTION, NIVEAU = "securite", "La sécurité", "la sécurité du piéton et les numéros d'urgence", "CE1"
MATIERE, NIVEAUX = "emc", CYCLE_2
TABLES = ("securite",)
MOTS_CLES = ("pieton", "traverser", "trottoir", "securite routiere", "education a la route", "aper", "permis pieton",
             "dangers de la rue", "dangers de la route", "numeros d'urgence", "numero d'urgence", "numeros d'appel",
             "appeler les secours", "donner l'alerte", "alerter")

PRECISIONS = (
    Precision(r"pieton|traverser|trottoir|securite routiere|education a la route|\baper\b|dangers de la (?:rue|route)",
              "le piéton", ("pieton",)),
    Precision(r"numeros? d'(?:urgence|appel)|secours|alerte|alerter", "les numéros d'urgence", ("urgence",)),
)


def _question(genre: str, rng: random.Random, niveau: str) -> Squelette:
    return lecture.question("securite", NOM, genre, rng, niveau)


def pieton(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """Où marcher, où et quand traverser, être vu ; au CE1, hors de la ville, les vélos, le passage à niveau."""
    return _question("pieton", rng, niveau)


def urgence(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """Le 15, le 17, le 18, le 112, le 114, le 119, le 3018 ; les appels sont gratuits."""
    return _question("urgence", rng, niveau)


GENRES = (pieton, urgence)
CLASSES_DU_GENRE = {"pieton": CYCLE_2, "urgence": ("CE1", "CE2")}
ATTENDUS = {
    "pieton": {"CP": ("emc.cp.regles-autonomie.05",), "CE1": ("emc.ce1.regles-initiative.02",)},
    "urgence": {"CE1": ("emc.ce1.regles-initiative.02",)},
}
