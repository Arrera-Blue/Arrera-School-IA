"""Une question de l'EMC lue telle quelle dans une table sourcée et relue (donnees/emc/) : la lecture commune à toutes
les matières (procedural/lecture_de_table.py), pour l'EMC."""

import random

from generateur.procedural import Squelette, lecture_de_table

CYCLE_2 = lecture_de_table.CYCLE_2


def lignes(table: str, genre: str, niveau: str) -> list[dict]:
    return lecture_de_table.lignes("emc", table, genre, niveau)


def question(table: str, nom: str, genre: str, rng: random.Random, niveau: str) -> Squelette:
    return lecture_de_table.question("emc", table, nom, genre, rng, niveau)
