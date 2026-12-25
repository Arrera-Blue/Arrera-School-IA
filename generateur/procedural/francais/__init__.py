"""Les générateurs procéduraux du français, du CP au CE2 (lot 1 du générateur procédural du cycle 2 :
docs/Generateur-Procedural/lot-1-francais.md). La réponse ne se calcule pas : elle se lit dans une **table de
référence relue par l'enseignant** (../tables.py, donnees/francais/) ; les mauvaises réponses sont de vraies formes,
prises dans les tables ; l'explication sort d'une règle. Aucun énoncé n'est écrit par le modèle.

Un générateur dont une table n'est pas relue n'est jamais proposé (procedural.candidats).
"""

import random
import re

from generateur.procedural import Retirer

MATIERE = "francais"
CYCLE_2 = ("CP", "CE1", "CE2")
# l'école, du CP au CM2 : les générateurs du cycle 2 prolongés au CM1 et au CM2 (lot 9 :
# docs/Generateur-Procedural/lot-9-francais-cm1-cm2.md)
ECOLE = CYCLE_2 + ("CM1", "CM2")

# les notions de français qu'aucun générateur ne couvre : une demande qui en cite une part au modèle (sans accents,
# en début de mot) ; les synonymes : pas de générateur au cycle 2 (décision 6 du lot 1 : un piège pourrait être juste) ;
# au CM1 et au CM2, le vocabulaire les a (lot 9, étape 9.8), comme les suffixes et la polysémie : une notion que les
# mots-clés d'un générateur nomment ne l'exclut pas
AUTRES_NOTIONS = re.compile(r"\b(?:homophone|passe simple|subjonctif|conditionnel|imperatif|plus-que-parfait|"
                            r"futur anterieur|participe passe|2e groupe|deuxieme groupe|lecture|comprehension|"
                            r"poesie|poeme|conte|dictee|redaction|production d'ecrit|oral|discours rapporte|"
                            r"synonyme|suffixe|sens propre|sens figure|polysemie|expression)")


def generateurs() -> tuple:
    """Les modules de la matière. Import local : le paquet reste léger à charger."""
    from generateur.procedural.francais import accords, conjugaison, fonctions, phrase, vocabulaire
    return (conjugaison, accords, phrase, vocabulaire, fonctions)


def respecte(ligne: dict, criteres: dict | None) -> bool:
    """La ligne d'une table respecte-t-elle les critères d'une notion précise ({"temps": ("imparfait",)}) ?"""
    return all(ligne.get(cle) in valeurs for cle, valeurs in (criteres or {}).items())


def une(rng: random.Random, lignes: list):
    """Une ligne tirée au sort ; aucune (les critères d'une notion précise n'en laissent pas) : on tire autrement."""
    if not lignes:
        raise Retirer("aucune ligne de la table ne répond à la demande")
    return rng.choice(lignes)


def avant_ou_egale(classe: str, depuis: str) -> bool:
    """La ligne d'une table (« depuis » : sa première classe) sert-elle à cette classe ?"""
    return ECOLE.index(depuis) <= ECOLE.index(classe)
