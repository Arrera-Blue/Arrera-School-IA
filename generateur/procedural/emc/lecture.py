"""Une question de l'EMC lue telle quelle dans une table sourcée et relue (donnees/emc/) : chaque ligne est une question
entière, sa bonne réponse, ses mauvaises réponses (séparées par « | » ; trois sont tirées) et son explication, qui cite
la source. La classe d'une ligne est la première où elle peut être posée ; elle sert aussi dans les classes suivantes
(une révision). Chaque énoncé est unique dans sa table : N3 refuse deux énoncés identiques dans un exercice."""

import random

from generateur.procedural import Retirer, Squelette, distracteurs, tables

CYCLE_2 = ("CP", "CE1", "CE2")


def lignes(table: str, genre: str, niveau: str) -> list[dict]:
    rang = CYCLE_2.index(niveau)
    choix = [l for l in tables.charger("emc", table).filtrer(genre=genre) if CYCLE_2.index(l["classe"]) <= rang]
    if not choix:
        raise Retirer("pas de question de ce genre dans cette classe")
    return choix


def question(table: str, nom: str, genre: str, rng: random.Random, niveau: str) -> Squelette:
    ligne = rng.choice(lignes(table, genre, niveau))
    mauvaises = [x.strip() for x in ligne["mauvaises"].split("|")]
    rng.shuffle(mauvaises)
    return Squelette(
        genre=f"{nom}.{genre}", enonce=ligne["question"], reponse=ligne["reponse"],
        distracteurs=distracteurs(ligne["reponse"], mauvaises),
        explication=ligne["explication"], cle=(table, ligne["question"]))
