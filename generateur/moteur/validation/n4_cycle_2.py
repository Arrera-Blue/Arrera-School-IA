"""N4 pour le calcul du cycle 2 (lot 5, étape 5.2 ; décision 7 : N4 confirme chaque question calculée).

Ce que n4_calcul lit déjà, il le garde (« Calcule 7 + 5. », « Pose et calcule 347 + 285. », « Calcule 24 ÷ 6. »,
« Quelle est la somme de 25 et 17 ? ») ; ici, les autres formulations du générateur (procedural/maths/calcul.py), chacune
ancrée sur l'énoncé entier, la réponse refaite de son côté : l'égalité à trou (« Complète : 7 + … = 12. »), le double et
la moitié, le complément, le produit par décomposition, le sens de la multiplication, les mots des opérations, les
multiples.
"""

import re

from generateur.moteur.validation.n4_calcul import A_RELIRE, Verdict
from generateur.moteur.validation.n4_numeration import N, _cites, _selon, entier, entiers

OPERATIONS = {"+": lambda a, b: a + b, "−": lambda a, b: a - b, "-": lambda a, b: a - b, "×": lambda a, b: a * b}


def _expression(texte: str) -> int | None:
    """« 3 × 5 » → 15 ; une seule opération entre deux entiers, sinon None."""
    m = re.fullmatch(rf"({N}) ([+−×-]) ({N})", texte.strip())
    return OPERATIONS[m[2]](entier(m[1]), entier(m[3])) if m else None


def a_trou(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(rf"Complète : ({N}) ([+×]) … = ({N})\.", enonce)
    if not m:
        return None
    a, c = entier(m[1]), entier(m[3])
    if m[2] == "+":
        manquant = c - a
    elif a and c % a == 0:
        manquant = c // a
    else:
        return Verdict(A_RELIRE)
    if manquant < 0:
        return Verdict(A_RELIRE)
    return _selon(n, q, entiers(q), manquant, f"{m[1]} {m[2]} {manquant} = {m[3]}")


def double_moitie(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(rf"Quel est le double de ({N}) \?|Quelle est la moitié de ({N}) \?", enonce)
    if not m:
        return None
    if m[1]:
        return _selon(n, q, entiers(q), 2 * entier(m[1]), f"le double de {m[1]} est {2 * entier(m[1])}")
    x = entier(m[2])
    if x % 2:
        return Verdict(A_RELIRE)
    return _selon(n, q, entiers(q), x // 2, f"la moitié de {m[2]} est {x // 2}")


def complement(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(rf"Combien faut-il ajouter à ({N}) pour arriver à ({N}) \?", enonce)
    if not m:
        return None
    ecart = entier(m[2]) - entier(m[1])
    if ecart <= 0:
        return Verdict(A_RELIRE)
    return _selon(n, q, entiers(q), ecart, f"{m[1]} + {ecart} = {m[2]}")


def produit_decompose(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(rf"Calcule ({N}) × ({N}) en décomposant ({N})\.", enonce)
    if not m:
        return None
    if m[3] not in (m[1], m[2]):
        return Verdict(A_RELIRE)
    produit = entier(m[1]) * entier(m[2])
    return _selon(n, q, entiers(q), produit, f"{m[1]} × {m[2]} = {produit}")


def combien_de_fois(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(r"((?:\d+ \+ )+\d+), c'est combien de fois (\d+) \?", enonce)
    if not m:
        return None
    termes = m[1].split(" + ")
    if set(termes) != {m[2]}:
        return Verdict(A_RELIRE)
    return _selon(n, q, entiers(q), len(termes), f"{m[1]}, c'est {len(termes)} fois {m[2]}")


def multiplication_egale(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(r"Quelle multiplication est égale à ((?:\d+ \+ )+\d+) \?", enonce)
    if not m:
        return None
    somme = sum(int(t) for t in m[1].split(" + "))
    lues = [_expression(p) if "×" in p else -1 for p in q["propositions"]]  # une addition n'est pas une multiplication
    return _selon(n, q, lues, somme, f"{m[1]} = {somme}")


def meme_resultat(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(rf"Quel calcul donne le même résultat que ({N}) × ({N}) \?", enonce)
    if not m:
        return None
    produit = entier(m[1]) * entier(m[2])
    return _selon(n, q, [_expression(p) for p in q["propositions"]], produit, f"{m[1]} × {m[2]} = {produit}")


NOMS = {"+": ("la somme", "un terme"), "−": ("la différence", "un terme"), "×": ("le produit", "un facteur")}


def nom_d_un_nombre(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(rf"Dans ({N}) ([+−×]) ({N}) = ({N}), comment s'appelle ({N}) \?", enonce)
    if not m:
        return None
    a, b, c, x = entier(m[1]), entier(m[3]), entier(m[4]), entier(m[5])
    if OPERATIONS[m[2]](a, b) != c:
        return Verdict(A_RELIRE)  # l'égalité de l'énoncé est fausse : ce n'est pas à N4 de nommer ses nombres
    resultat, operande = NOMS[m[2]]
    if x == c and x not in (a, b):
        attendu = resultat
    elif x in (a, b) and x != c:
        attendu = operande
    else:
        return Verdict(A_RELIRE)
    lues = [p.strip().lower() for p in q["propositions"]]
    return _selon(n, q, lues, attendu, f"dans {m[1]} {m[2]} {m[3]} = {m[4]}, {m[5]} est {attendu}")


def multiple(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(rf"Quel nombre est un multiple de ({N}) : ((?:{N}, )*{N} ou {N}) \?", enonce)
    if not m:
        return None
    d, cites = entier(m[1]), _cites(m[2], "ou")
    if cites is None or not d:
        return Verdict(A_RELIRE)
    return _selon(n, q, entiers(q), lambda v: v in cites and v % d == 0, f"un seul nombre doit être un multiple de {d}")


RECONNAISSEURS = (a_trou, double_moitie, complement, produit_decompose, combien_de_fois, multiplication_egale,
                  meme_resultat, nom_d_un_nombre, multiple)
