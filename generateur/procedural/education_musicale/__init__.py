"""Les générateurs procéduraux de l'éducation musicale, du CP au CE2 (lot 7 du générateur procédural du cycle 2 :
docs/Generateur-Procedural/lot-7-education-musicale.md). Le programme : celui du cycle 2 (annexe 1 de l'arrêté du
17 juillet 2020, BO n° 31 du 30 juillet 2020), un programme de cycle.

Seuls les **faits** vont au générateur, lus dans des tables sourcées et relues (donnees/education-musicale/) : le
vocabulaire du son et les familles d'instruments (décision 2 du 11/12) ; et des sons fabriqués par le programme, à écouter
et comparer (décision 3), dont la réponse se calcule. Les œuvres, les comparaisons de musiques
entières et la pratique (chanter, inventer, exprimer ses émotions) restent au modèle, sans consigne, avec la relecture
de l'enseignant (décisions 4 et 5).

Un générateur dont une table n'est pas relue n'est jamais proposé (procedural.candidats).
"""

import re

MATIERE = "education-musicale"
CYCLE_2 = ("CP", "CE1", "CE2")

# le nom de la matière, retiré de la demande avant de chercher les mots-clés des générateurs
NOM_DE_LA_MATIERE = re.compile(r"\beducation musicale\b|\bmusique\b")

# les notions de l'éducation musicale qu'aucun générateur ne couvre (sans accents, en début de mot) : une demande qui
# en cite une part au modèle (les œuvres, les compositeurs, les chansons, le rythme, les notes, le solfège)
AUTRES_NOTIONS = re.compile(r"\b(?:(?:oe)?uvres?|compositeurs?|chansons?|comptines?|chorale|rythme|pulsation|melodie|"
                            r"notes? de musique|solfege|partition|portee|emotions?|repertoire)")


def generateurs() -> tuple:
    """Les modules de la matière. Import local : le paquet reste léger à charger."""
    from generateur.procedural.education_musicale import ecoute, instruments, son
    return (son, instruments, ecoute)
