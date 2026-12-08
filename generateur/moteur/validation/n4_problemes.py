"""N4 pour les problèmes du cycle 2 (lot 5, étape 5.5 : generateur/procedural/maths/problemes.py). Chaque lecteur est
ancré sur un énoncé entier ; il retrouve l'opération par les mots de l'énoncé (« en reçoit » : on ajoute ; « il lui en
reste » : ce qui reste ; « de plus que » ; « fois moins » ; « entièrement » : les groupes pleins ; « pour tout ranger » :
un groupe de plus pour le reste) et refait le calcul de son côté, sans rien prendre au générateur. Un énoncé qu'aucun
lecteur ne reconnaît reste « à relire ».

Les mêmes noms doivent revenir là où l'énoncé les reprend (« Combien de billes… » après « … 43 billes ») : sinon le
lecteur ne reconnaît pas l'énoncé.
"""

import re

from generateur.moteur.validation.n4_calcul import A_RELIRE, Verdict
from generateur.moteur.validation.n4_cycle_2 import _centimes, _duree, _heure
from generateur.moteur.validation.n4_numeration import N, _selon, entier, entiers

NOM = r"[A-ZÉÈ][a-zàâçéèêëîïôûùüÿœ]+"
MOT = r"[a-zàâçéèêëîïôûùüÿœ' -]+?"
IL, IL_ = r"(?:Il|Elle)", r"(?:il|elle)"
DE = r"(?:de |d')"
QUE = r"(?:que |qu')"
UN = r"(?:un|une|Un|Une)"
EUROS = rf"{N}(?:,\d\d)? €"
HEURE = r"\d{1,2} h(?: \d\d)?"


def _n(texte: str) -> int:
    return entier(texte)


def _montants(q: dict) -> list:
    return [_centimes(p) for p in q["propositions"]]


def _exact(a: int, b: int) -> int | None:
    return a // b if b and a % b == 0 else None


# chaque lecteur : (motif, calcul à partir des groupes nommés, lecture des propositions)
GABARITS = (
    # --- parties-tout, en une étape ---
    (rf"(?P<p>{NOM}) a (?P<a>{EUROS}) dans son portemonnaie\. {IL} achète {UN} {MOT} à (?P<b>{EUROS})\. "
     rf"Combien lui reste-t-il \?", lambda g: _centimes(g["a"]) - _centimes(g["b"]), _montants),
    (rf"{NOM} a (?P<a>{N}) (?P<o>{MOT})\. {IL} en reçoit (?P<b>{N})\. Combien {DE}(?P=o) a-t-{IL_} maintenant \?",
     lambda g: _n(g["a"]) + _n(g["b"]), entiers),
    (rf"{NOM} a (?P<a>{N}) (?P<o>{MOT})\. {IL} en (?:donne|mange) (?P<b>{N})\. Combien {DE}(?P=o) lui reste-t-il \?",
     lambda g: _n(g["a"]) - _n(g["b"]), entiers),
    (rf"{NOM} avait (?P<a>{N}) {MOT}\. {IL} en a (?P<v>donné|mangé) et il lui en reste (?P<c>{N})\. "
     rf"Combien en a-t-{IL_} (?P=v) \?", lambda g: _n(g["a"]) - _n(g["c"]), entiers),
    (rf"{NOM} a (?:donné|mangé) (?P<b>{N}) (?P<o>{MOT})\. Il lui en reste (?P<c>{N})\. "
     rf"Combien {DE}(?P=o) avait-{IL_} au début \?", lambda g: _n(g["b"]) + _n(g["c"]), entiers),
    (rf"{NOM} a (?P<a>{N}) (?P<o>{MOT}) et {NOM} en a (?P<b>{N})\. Combien {DE}(?P=o) ont-(?:ils|elles) en tout \?",
     lambda g: _n(g["a"]) + _n(g["b"]), entiers),
    (rf"(?P<p>{NOM}) et (?P<q>{NOM}) ont (?P<t>{N}) (?P<o>{MOT}) en tout\. (?P=p) en a (?P<a>{N})\. "
     rf"Combien {DE}(?P=o) (?P=q) a-t-{IL_} \?", lambda g: _n(g["t"]) - _n(g["a"]), entiers),
    (rf"{NOM} a reçu (?P<b>{N}) (?P<o>{MOT})\. {IL} en a maintenant (?P<t>{N})\. Combien {DE}(?P=o) avait-{IL_} avant \?",
     lambda g: _n(g["t"]) - _n(g["b"]), entiers),
    # --- la comparaison ---
    (rf"(?P<p>{NOM}) a (?P<a>{N}) (?P<o>{MOT})\. (?P<q>{NOM}) en a (?P<d>{N}) de (?P<sens>plus|moins) {QUE}(?P=p)\. "
     rf"Combien {DE}(?P=o) (?P=q) a-t-{IL_} \?",
     lambda g: _n(g["a"]) + _n(g["d"]) if g["sens"] == "plus" else _n(g["a"]) - _n(g["d"]), entiers),
    (rf"(?P<p>{NOM}) a (?P<a>{N}) (?P<o>{MOT}) et (?P<q>{NOM}) en a (?P<b>{N})\. "
     rf"Combien {DE}(?P=o) (?P=q) a-t-{IL_} de plus {QUE}(?P=p) \?", lambda g: _n(g["b"]) - _n(g["a"]), entiers),
    (rf"(?P<q>{NOM}) a (?P<b>{N}) (?P<o>{MOT})\. {IL} en a (?P<d>{N}) de plus {QUE}(?P<p>{NOM})\. "
     rf"Combien {DE}(?P=o) (?P=p) a-t-{IL_} \?", lambda g: _n(g["b"]) - _n(g["d"]), entiers),
    # --- en deux étapes ---
    (rf"{NOM} achète {UN} {MOT} à (?P<a>{EUROS}) et {UN} {MOT} à (?P<b>{EUROS})\. {IL} paie avec un billet de "
     rf"(?P<billet>{EUROS})\. Combien lui rend-on \?",
     lambda g: _centimes(g["billet"]) - _centimes(g["a"]) - _centimes(g["b"]), _montants),
    (rf"{NOM} a (?P<a>{N}) (?P<o>{MOT})\. {IL} en reçoit (?P<b>{N}), puis en (?:donne|mange) (?P<c>{N})\. "
     rf"Combien {DE}(?P=o) a-t-{IL_} maintenant \?", lambda g: _n(g["a"]) + _n(g["b"]) - _n(g["c"]), entiers),
    (rf"{NOM} a (?P<t>{N}) (?P<o>{MOT})\. {IL} en donne (?P<a>{N}) à {NOM} et (?P<b>{N}) à {NOM}\. "
     rf"Combien {DE}(?P=o) lui reste-t-il \?", lambda g: _n(g["t"]) - _n(g["a"]) - _n(g["b"]), entiers),
    (rf"(?P<p>{NOM}) a (?P<a>{N}) (?P<o>{MOT})\. {NOM} en a (?P<d>{N}) de plus {QUE}(?P=p)\. "
     rf"Combien {DE}(?P=o) ont-(?:ils|elles) en tout \?", lambda g: 2 * _n(g["a"]) + _n(g["d"]), entiers),
    # --- les problèmes multiplicatifs ---
    (rf"{NOM} achète (?P<n>\d+) {MOT}\. {UN} {MOT} coute (?P<prix>{EUROS})\. Combien paie-t-{IL_} \?",
     lambda g: int(g["n"]) * _centimes(g["prix"]), _montants),
    (rf"{NOM} achète (?P<n>\d+) {MOT} et paie (?P<total>{EUROS}) en tout\. Combien coute {UN} {MOT} \?",
     lambda g: _exact(_centimes(g["total"]), int(g["n"])), _montants),
    (rf"{NOM} a (?P<n>\d+) (?P<g>{MOT}) {DE}(?P<o>{MOT})\. Chaque {MOT} contient (?P<k>{N}) (?P=o)\. "
     rf"Combien {DE}(?P=o) a-t-{IL_} en tout \?", lambda g: int(g["n"]) * _n(g["k"]), entiers),
    (rf"{NOM} a (?P<t>{N}) {MOT}\. {IL} les range par (?P<g>{MOT}) de (?P<k>\d+)\. Combien {DE}(?P=g) remplit-{IL_} \?",
     lambda g: _exact(_n(g["t"]), int(g["k"])), entiers),
    (rf"(?P<n>\d+) enfants se partagent (?P<t>{N}) (?P<o>{MOT})\. Chaque enfant doit avoir le même nombre {DE}(?P=o)\. "
     rf"Combien {DE}(?P=o) aura chaque enfant \?", lambda g: _exact(_n(g["t"]), int(g["n"])), entiers),
    (rf"{NOM} a (?P<t>{N}) {MOT}\. {IL} les range par (?P<g>{MOT}) de (?P<k>\d+)\. "
     rf"Combien {DE}(?P=g) peut-{IL_} remplir entièrement \?", lambda g: _n(g["t"]) // int(g["k"]), entiers),
    (rf"{NOM} veut ranger (?P<t>{N}) {MOT} par (?P<g>{MOT}) de (?P<k>\d+)\. Combien {DE}(?P=g) lui faut-il pour tout "
     rf"ranger \?", lambda g: -(-_n(g["t"]) // int(g["k"])), entiers),
    # --- les problèmes mixtes ---
    (rf"{NOM} achète (?P<n>\d+) {MOT}\. {UN} {MOT} coute (?P<prix>{EUROS})\. {IL} donne (?P<billet>{EUROS})\. "
     rf"Combien lui rend-on \?", lambda g: _centimes(g["billet"]) - int(g["n"]) * _centimes(g["prix"]), _montants),
    (rf"{UN} {MOT} coute (?P<a>{EUROS}) et {UN} {MOT} coute (?P<b>{EUROS})\. {NOM} achète (?P<n>\d+) {MOT} et autant "
     rf"de {MOT}\. Combien paie-t-{IL_} \?", lambda g: int(g["n"]) * (_centimes(g["a"]) + _centimes(g["b"])), _montants),
    (rf"{NOM} a (?P<a>{N}) (?P<o>{MOT})\. {IL} reçoit (?P<n>\d+) {MOT} de (?P<k>\d+) (?P=o)\. "
     rf"Combien {DE}(?P=o) a-t-{IL_} maintenant \?", lambda g: _n(g["a"]) + int(g["n"]) * int(g["k"]), entiers),
    (rf"{NOM} a (?P<n1>\d+) (?P<g>{MOT}) de (?P<k1>\d+) (?P<o>{MOT}) et (?P<n2>\d+) (?P=g) de (?P<k2>\d+) (?P=o)\. "
     rf"Combien {DE}(?P=o) a-t-{IL_} en tout \?",
     lambda g: int(g["n1"]) * int(g["k1"]) + int(g["n2"]) * int(g["k2"]), entiers),
    # --- la comparaison multiplicative ---
    (rf"{NOM} a (?P<a>{N}) (?P<o>{MOT})\. (?P<q>{NOM}) en a (?P<k>\d+) fois (?P<sens>plus|moins)\. "
     rf"Combien {DE}(?P=o) (?P=q) a-t-{IL_} \?",
     lambda g: _n(g["a"]) * int(g["k"]) if g["sens"] == "plus" else _exact(_n(g["a"]), int(g["k"])), entiers),
    # --- le produit cartésien ---
    (rf"{NOM} a (?P<a>\d+) (?P<x>{MOT}) et (?P<b>\d+) (?P<y>{MOT})\. Combien de tenues différentes peut-{IL_} composer "
     rf"avec un {MOT} et un {MOT} \?", lambda g: int(g["a"]) * int(g["b"]), entiers),
    (rf"Pour se déguiser, {NOM} a (?P<a>\d+) chapeaux, (?P<b>\d+) teeshirts et (?P<c>\d+) pantalons\. "
     rf"Combien de costumes différents peut-{IL_} composer \?", lambda g: int(g["a"]) * int(g["b"]) * int(g["c"]), entiers),
    # --- les durées ---
    (rf"{NOM} part de chez (?:lui|elle) à (?P<h1>{HEURE})\. {IL} rentre à (?P<h2>{HEURE})\. "
     rf"Combien de temps dure sa sortie \?", lambda g: _heure(g["h2"]) - _heure(g["h1"]),
     lambda q: [_duree(p) for p in q["propositions"]]),
    (rf"{NOM} part à (?P<h>{HEURE})\. Le trajet dure (?P<d>[^.]+)\. À quelle heure arrive-t-{IL_} \?",
     lambda g: _heure(g["h"]) + _duree(g["d"]), lambda q: [_heure(p) for p in q["propositions"]]),
    (rf"{NOM} doit arriver à (?P<h>{HEURE})\. Le trajet dure (?P<d>[^.]+)\. À quelle heure doit-{IL_} partir \?",
     lambda g: _heure(g["h"]) - _duree(g["d"]), lambda q: [_heure(p) for p in q["propositions"]]),
)
MOTIFS = tuple((re.compile(motif), calcul, lire) for motif, calcul, lire in GABARITS)


def probleme(n: int, q: dict, enonce: str) -> Verdict | None:
    for motif, calcul, lire in MOTIFS:
        m = motif.fullmatch(enonce)
        if not m:
            continue
        resultat = calcul(m.groupdict())
        if resultat is None or resultat <= 0:  # une division qui ne tombe pas juste, un reste négatif : à relire
            return Verdict(A_RELIRE)
        return _selon(n, q, lire(q), resultat, f"le problème donne {resultat}")
    return None


RECONNAISSEURS = (probleme,)
