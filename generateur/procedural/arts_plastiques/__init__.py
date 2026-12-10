"""Les générateurs procéduraux des arts plastiques, du CP au CE2 (lot 6 du générateur procédural du cycle 2 :
docs/Generateur-Procedural/lot-6-arts-plastiques.md). Le programme : celui du cycle 2 (annexe 1 de l'arrêté du 17 juillet
2020, BO n° 31 du 30 juillet 2020), un programme de cycle.

Seuls les **faits** vont au générateur, lus dans des tables sourcées et relues (donnees/arts-plastiques/) : les couleurs
(décisions 2 à 4 du 10/12), les techniques (les domaines, les gestes, les outils : décisions 2 et 10). Les œuvres d'art (sans image), et tout ce qui se pratique (produire, s'exprimer, comparer des
œuvres) restent au modèle, avec la relecture de l'enseignant (décisions 5 et 7).

Un générateur dont une table n'est pas relue n'est jamais proposé (procedural.candidats).
"""

import re

MATIERE = "arts-plastiques"
CYCLE_2 = ("CP", "CE1", "CE2")

# le nom de la matière, retiré de la demande avant de chercher les mots-clés des générateurs
NOM_DE_LA_MATIERE = re.compile(r"\barts? plastiques?\b|\barts? visuels?\b")

# les notions des arts plastiques qu'aucun générateur ne couvre (sans accents, en début de mot) : une demande qui en
# cite une part au modèle (les œuvres, les artistes, les contrastes, les complémentaires…) ; pas « le peintre » : « les
# outils du peintre » sont des techniques (critère de fin du lot 6)
AUTRES_NOTIONS = re.compile(r"\b(?:(?:oe)?uvres?|tableaux?|artistes?|musee|gravure|assemblage|"
                            r"complementaires?|contrastes?|camaieu|degrade|aplat|cercle chromatique|palette)")


def generateurs() -> tuple:
    """Les modules de la matière. Import local : le paquet reste léger à charger."""
    from generateur.procedural.arts_plastiques import couleurs, techniques
    return (couleurs, techniques)
