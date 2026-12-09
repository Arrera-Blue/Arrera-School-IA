"""Les droits de l'enfant, au CP (lot 4, étape 4.5 : docs/Generateur-Procedural/lot-4-emc.md §6.5) ; en révision au
CE1 et au CE2.

« Savoir que les enfants ont des droits (Convention internationale des droits de l'enfant, 1989) » ; le programme
propose d'aborder la Convention « par des extraits choisis ». Tout se lit dans une table sourcée et relue
(donnees/emc/droits-enfant.yaml : le texte de la Convention reproduit par le Défenseur des droits) : seulement ce que
disent les articles lus (1, 7, 12, 19, 24, 28, 31) ; jamais un droit discuté.
"""

import random

from generateur.procedural import Squelette
from generateur.procedural.emc import CYCLE_2, lecture

NOM, TITRE, NOTION, NIVEAU = "droits", "Les droits de l'enfant", "les droits de l'enfant", "CP"
MATIERE, NIVEAUX = "emc", CYCLE_2
TABLES = ("droits-enfant",)
MOTS_CLES = ("droits de l'enfant", "droits des enfants", "droit des enfants", "convention internationale", "cide")


def droits(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """La Convention (1989, l'ONU), qui est un enfant, et les droits qu'elle nomme : l'école, la santé, un nom, le
    jeu, la protection, donner son avis."""
    return lecture.question("droits-enfant", NOM, "droits", rng, niveau)


GENRES = (droits,)
ATTENDUS = {"droits": {"CP": ("emc.cp.regles-autonomie.07",)}}
