"""Les générateurs procéduraux des maths (étape 1.7) : un module par notion (calcul mental, fractions, pourcentages,
Pythagore). Le programme tire les nombres, calcule la réponse et fabrique les distracteurs ; le modèle ne fait que
réécrire l'énoncé, sous contrôle (../habillage.py). Conception : docs/etapes/etape-1.7-procedural.md.

Rangés ici depuis le générateur procédural du cycle 2 (lot 0, étape 0.2 : un sous-dossier par matière,
docs/Generateur-Procedural/cycle-2-cp-ce1-ce2.md), sans rien changer à leur comportement. Ceux de l'étape 1.7 servent au
collège seulement (`COLLEGE`). Les maths du CP au CE2 (`CYCLE_2`) : le lot 5
(docs/Generateur-Procedural/lot-5-maths-cycle-2.md), où le modèle n'écrit rien ; la numération (étape 5.1), le calcul
(étape 5.2), les fractions (étape 5.3), les grandeurs (étape 5.4), les problèmes (étape 5.5), la géométrie (étape 5.6).
"""

import re

MATIERE = "maths"
COLLEGE = ("6e", "5e", "4e", "3e")
CYCLE_2 = ("CP", "CE1", "CE2")

# d'autres notions de maths : si la demande en cite une, elle n'est pas couverte en entier par un générateur ;
# en début de mot (« aire » n'est pas dans « scolaire », ni « angle » dans « triangle »)
AUTRES_NOTIONS = re.compile(r"\b(?:decima|equation|relatif|proportionnal|aires?\b|perimetre|volume|"
                            r"puissance|racine|statisti|probabilit|thales|trigonometr|fonction|geometr|symetr|"
                            r"division euclidienne)")


def generateurs() -> tuple:
    """Les modules de la matière. Import local : le paquet reste léger à charger."""
    from generateur.procedural.maths import (calcul, calcul_mental, estimer, fractions, fractions_cycle_2, geometrie,
                                             grandeurs, numeration, pourcentages, problemes, pythagore)
    return (calcul_mental, fractions, pourcentages, pythagore, numeration, calcul, fractions_cycle_2, grandeurs, estimer,
            problemes, geometrie)
