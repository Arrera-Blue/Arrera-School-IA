"""Une question lue telle quelle dans une table sourcée et relue (l'EMC, lot 4 ; les arts plastiques, lot 6) : chaque
ligne est une question entière, sa bonne réponse, ses mauvaises réponses (séparées par « | » ; trois sont tirées) et son
explication, qui cite la source. La classe d'une ligne est la première où elle peut être posée ; elle sert aussi dans les
classes suivantes (une révision). Chaque énoncé est unique dans sa table : N3 refuse deux énoncés identiques dans un
exercice. Une ligne peut décrire une figure (des pastilles de couleur : moteur/figures.py), que `figure` traduit. Une
table peut donner à chaque ligne un `sujet` : deux lignes du même sujet (« le contraire de chanter juste », « le contraire
de chanter faux » : l'une donne la réponse de l'autre) ne viennent ensemble que s'il ne reste pas assez d'autres sujets
(`Squelette.sujet` ; l'éducation musicale, lot 7)."""

import random
from collections.abc import Callable

from generateur.procedural import Retirer, Squelette, distracteurs, tables

CYCLE_2 = ("CP", "CE1", "CE2")


def lignes(matiere: str, table: str, genre: str, niveau: str) -> list[dict]:
    rang = CYCLE_2.index(niveau)
    choix = [l for l in tables.charger(matiere, table).filtrer(genre=genre) if CYCLE_2.index(l["classe"]) <= rang]
    if not choix:
        raise Retirer("pas de question de ce genre dans cette classe")
    return choix


def question(matiere: str, table: str, nom: str, genre: str, rng: random.Random, niveau: str,
             figure: Callable[[dict], dict | None] | None = None) -> Squelette:
    ligne = rng.choice(lignes(matiere, table, genre, niveau))
    mauvaises = [x.strip() for x in ligne["mauvaises"].split("|")]
    rng.shuffle(mauvaises)
    return Squelette(
        genre=f"{nom}.{genre}", enonce=ligne["question"], reponse=ligne["reponse"],
        distracteurs=distracteurs(ligne["reponse"], mauvaises),
        explication=ligne["explication"], cle=(table, ligne["question"]),
        sujet=(table, ligne["sujet"]) if ligne.get("sujet") else None,
        figure=figure(ligne) if figure else None)
