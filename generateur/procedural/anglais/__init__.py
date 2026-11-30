"""Les générateurs procéduraux de l'anglais, du CP au CE2 (lot 3 du générateur procédural du cycle 2 :
docs/Generateur-Procedural/lot-3-anglais.md). Le programme de langues vivantes de 2026 (BO n° 12 du 19 mars 2026), en
vigueur au CP depuis la rentrée 2026, au CE1 et au CE2 à la rentrée 2027.

La réponse se calcule (les nombres en lettres, les ordinaux, la date, l'heure ronde) ou se lit dans une **table de
référence relue par l'enseignant** (../tables.py, donnees/anglais/) ; les mauvaises réponses sont de vrais mots anglais,
fausses pour la question (jamais une forme inventée) ; l'explication sort d'une règle. Aucun énoncé n'est écrit par le
modèle. L'énoncé est en français ; **seul l'anglais y est entre guillemets** (« Que veut dire « Tuesday » ? »,
« Comment dit-on mardi en anglais ? ») : la voix anglaise (étape 3.4) saura ce qu'elle lit.

Au CP et au CE1, le programme est tout oral : l'anglais écrit n'y est pas au programme. Les générateurs n'y servent
qu'à l'étape 3.5, à l'écoute (décision 2 du lot 3) ; d'ici là, ils ne servent qu'au CE2.

Un générateur dont une table n'est pas relue n'est jamais proposé (procedural.candidats).
"""

import re

MATIERE = "anglais"
CYCLE_2 = ("CP", "CE1", "CE2")
A_L_ECRIT = ("CE2",)  # les classes où l'anglais se lit (le CP et le CE1 : à l'écoute, étape 3.5)

# les notions de l'anglais qu'aucun générateur ne couvre encore (sans accents, en début de mot) : une demande qui en
# cite une part au modèle. Le vocabulaire (étape 3.2) et le dialogue (étape 3.3) ; ce qui n'est pas un QCM (la
# prononciation, épeler, chanter) ; les repères culturels (décision 6) ; la grammaire du collège.
AUTRES_NOTIONS = re.compile(r"\b(?:couleurs?\b|animaux|animal\b|corps\b|famille|nourriture|aliments?\b|fruits?\b|"
                            r"legumes?\b|repas\b|ecole\b|fournitures?|vetements?|habits?\b|meteo|temps qu'il fait|"
                            r"emotions?|sentiments?|humeur|saluer|salutations?|bonjour|au revoir|politesse|remercier|"
                            r"dialogue|se presenter|alphabet|epel|verbes?\b|grammaire|preterit|"
                            r"present perfect|pronoms?\b|prononc|chansons?\b|comptines?|fetes?\b|noel\b|halloween|"
                            r"pays\b|drapeaux?\b|vocabulaire|mots? familiers?|consignes?|imperatif|gouts?\b|sports?\b|"
                            r"loisirs?|maison\b|colors?\b|animals\b|family\b|food\b|weather\b|clothes\b|greetings?\b)")


def generateurs() -> tuple:
    """Les modules de la matière. Import local : le paquet reste léger à charger."""
    from generateur.procedural.anglais import nombres
    return (nombres,)
