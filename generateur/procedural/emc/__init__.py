"""Les générateurs procéduraux de l'enseignement moral et civique (EMC), du CP au CE2 (lot 4 du générateur procédural
du cycle 2 : docs/Generateur-Procedural/lot-4-emc.md). Le programme : l'arrêté du 29 mai 2024 (BO n° 24 du 13 juin
2024), au CE2 depuis la rentrée 2026.

Seuls les **faits** du programme vont au générateur, lus dans des tables sourcées et relues (donnees/emc/) ; les
**jugements** (les émotions, les règles de l'école, la civilité, le bien commun dans une situation, le sens de la devise)
restent au modèle, avec la relecture de l'enseignant (décision 2 du 08/12) ; l'hygiène et les adultes de l'école aussi
(décisions 3 et 4).

Un générateur dont une table n'est pas relue n'est jamais proposé (procedural.candidats).
"""

import re

MATIERE = "emc"
CYCLE_2 = ("CP", "CE1", "CE2")

# le nom de la matière, retiré de la demande avant de chercher les mots-clés des générateurs
NOM_DE_LA_MATIERE = re.compile(r"\bemc\b|\benseignement moral et civique\b|\beducation civique\b")

# les notions de l'EMC qu'aucun générateur ne couvre (sans accents, en début de mot) : une demande qui en cite une part
# au modèle (les jugements, l'hygiène, les adultes de l'école : décisions 2 à 4 du 08/12)
AUTRES_NOTIONS = re.compile(r"\b(?:emotions?|sentiments?|regles? (?:de l'ecole|de la classe|de vie|collectives)|"
                            r"civilite|politesse|harcelement|hygiene|intimite|bien commun|interet general|"
                            r"stereotypes?|prejuges?|empathie|entraide|confiance en soi|estime de soi|"
                            r"adultes de l'ecole|sens de la devise|dangers? (?:a la maison|domestiques?|de la maison)|"
                            r"premiers secours|gestes qui sauvent|message d'alerte)")


def generateurs() -> tuple:
    """Les modules de la matière. Import local : le paquet reste léger à charger."""
    from generateur.procedural.emc import droits, republique, securite, symboles
    return (symboles, republique, securite, droits)
