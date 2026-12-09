"""La République, au CE1 et au CE2 (lot 4, étape 4.5 : docs/Generateur-Procedural/lot-4-emc.md §6.5).

Au CE1, « savoir que le français est la langue de la République » et « aborder le principe de la liberté de
conscience » (la laïcité, « liberté de croire, de ne pas croire ou de changer de croyance », comme le dit le programme) ;
au CE2, « le chef de l'État est le président de la République et il est élu », « le maire est un élu local, et le
représentant de l'État dans la commune ; connaître son rôle (état civil, école…) », « il existe des institutions et des
associations au service du bien commun » (les pompiers, la police, le SAMU).

Tout se lit dans une table sourcée et relue (donnees/emc/republique.yaml : la Constitution, les pages de la direction
générale des collectivités locales, service-public.fr, le programme). Le bien commun et l'intérêt général comme notions
sont des jugements : au modèle (décision 2 du 08/12).
"""

import random

from generateur.procedural import Precision, Squelette
from generateur.procedural.emc import lecture

NOM, TITRE, NOTION, NIVEAU = "republique", "La République", "la République et son fonctionnement", "CE2"
MATIERE, NIVEAUX = "emc", ("CE1", "CE2")
TABLES = ("republique",)
MOTS_CLES = ("president", "chef de l'etat", "maire", "conseil municipal", "conseillers municipaux", "commune",
             "laicite", "liberte de conscience", "langue de la republique", "constitution", "service public",
             "services publics", "pompiers", "police", "samu", "elections", "elu")
# le bien commun, l'intérêt général : des jugements (décision 2) ; les numéros d'urgence : la sécurité
EXCLUS = ("bien commun", "interet general", "numeros d'urgence", "numero d'urgence")

PRECISIONS = (
    Precision(r"langue de la republique|langue francaise", "la langue de la République", ("langue",)),
    Precision(r"laicite|liberte de conscience|croyances?", "la laïcité", ("laicite",)),
    Precision(r"president|chef de l'etat", "le président de la République", ("president",)),
    Precision(r"maire|conseil(?:lers?)? municipa|commune", "le maire et la commune", ("maire",)),
    Precision(r"services? publics?|pompiers|police|samu", "les services publics", ("service_public",)),
    # « les élections » : celles du président et du conseil municipal (après les notions plus précises)
    Precision(r"\belections?\b|\belus?\b|\bvote[rs]?\b", "les élections", ("president", "maire")),
)


def _question(genre: str, rng: random.Random, niveau: str) -> Squelette:
    return lecture.question("republique", NOM, genre, rng, niveau)


def langue(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """La langue de la République ; au CE2, le texte qui le dit."""
    return _question("langue", rng, niveau)


def laicite(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """La laïcité comme liberté de croire ou de ne pas croire ; le respect de toutes les croyances."""
    return _question("laicite", rng, niveau)


def president(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """Le chef de l'État, élu, pour cinq ans, deux mandats de suite au plus."""
    return _question("president", rng, niveau)


def maire(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """Qui l'élit, le conseil municipal, l'état civil, les écoles, le représentant de l'État."""
    return _question("maire", rng, niveau)


def service_public(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """Les institutions au service de tous : qui répond au 15, au 17, au 18."""
    return _question("service_public", rng, niveau)


GENRES = (langue, laicite, president, maire, service_public)
CLASSES_DU_GENRE = {"langue": ("CE1", "CE2"), "laicite": ("CE1", "CE2"), "president": ("CE2",), "maire": ("CE2",),
                    "service_public": ("CE2",)}
ATTENDUS = {
    "langue": {"CE1": ("emc.ce1.principes-symboles.05",)},
    "laicite": {"CE1": ("emc.ce1.principes-symboles.04",)},
    "president": {"CE2": ("emc.ce2.republique-fonctionnement.01",)},
    "maire": {"CE2": ("emc.ce2.republique-fonctionnement.02",)},
    "service_public": {"CE2": ("emc.ce2.bien-commun.02",)},
}
