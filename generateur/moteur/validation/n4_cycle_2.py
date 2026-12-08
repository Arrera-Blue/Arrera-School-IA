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


# --- les fractions (étape 5.3) --------------------------------------------------------------------------------------

from fractions import Fraction  # noqa: E402

from generateur.moteur.validation.n4_numeration import en_nombre  # noqa: E402

F = r"\d+/\d+"
# le nom d'une part, relu de son côté (pas la table du générateur) ; singulier et pluriel
PARTS = {"demi": 2, "tiers": 3, "quart": 4, "cinquième": 5, "sixième": 6, "septième": 7, "huitième": 8, "neuvième": 9,
         "dixième": 10, "onzième": 11, "douzième": 12}


def _part(mot: str) -> int | None:
    return PARTS.get(mot) or PARTS.get(mot[:-1]) if mot.endswith("s") else PARTS.get(mot)


def _f(texte: str) -> Fraction | None:
    m = re.fullmatch(r"(\d+)/(\d+)", texte.strip())
    return Fraction(int(m[1]), int(m[2])) if m and int(m[2]) else None


def _ecrite(texte: str) -> tuple[int, int] | None:
    """« 3/8 » → (3, 8) : l'écriture, pas seulement la valeur (6/16 n'est pas « trois huitièmes » écrit)."""
    m = re.fullmatch(r"(\d+)/(\d+)", texte.strip())
    return (int(m[1]), int(m[2])) if m else None


def fraction_ecrite(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(r"Comment s'écrit « ([a-zàâçéèêëîïôûù-]+) ([a-zéè]+) » \?", enonce)
    if not m:
        return None
    a, b = en_nombre(m[1]), _part(m[2])
    if a is None or b is None:
        return Verdict(A_RELIRE)
    return _selon(n, q, [_ecrite(p) for p in q["propositions"]], (a, b), f"« {m[1]} {m[2]} » s'écrit {a}/{b}")


def parts_d_un_tout(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(r"Une? [a-zâéè]+ est coupée? en (\d+) parts égales\. On en prend (\d+) : quelle fraction \?", enonce)
    if m:
        b, a = int(m[1]), int(m[2])
        cible = (a, b)
    else:
        m = re.fullmatch(rf"On colorie (\d+)/(\d+) d'une figure\. Quelle fraction reste à colorier \?", enonce)
        if not m:
            return None
        a, b = int(m[1]), int(m[2])
        cible = (b - a, b)
    if not 0 < cible[0] < b:
        return Verdict(A_RELIRE)
    return _selon(n, q, [_ecrite(p) for p in q["propositions"]], cible, f"la fraction est {cible[0]}/{cible[1]}")


def _comparaison_de_fractions(texte: str) -> bool | None:
    m = re.fullmatch(rf"({F}) ([<>=]) ({F})", texte.strip())
    if not m:
        return None
    x, y = _f(m[1]), _f(m[3])
    return {"<": x < y, ">": x > y, "=": x == y}[m[2]]


def ecriture_de_fractions(n: int, q: dict, enonce: str) -> Verdict | None:
    if not re.fullmatch(rf"Compare ({F}) et ({F}) : quelle écriture est juste \?", enonce):
        return None
    return _selon(n, q, [_comparaison_de_fractions(p) for p in q["propositions"]], True,
                  "une seule de ces écritures est vraie")


def fraction_extreme(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(rf"Quelle est la plus (grande|petite) : ((?:{F}, )+{F} ou {F}) \?", enonce)
    if not m:
        return None
    debut, _, dernier = m[2].rpartition(" ou ")
    cites = [_f(x) for x in debut.split(", ") + [dernier]]
    if None in cites or len(set(cites)) != len(cites):
        return Verdict(A_RELIRE)
    cible = max(cites) if m[1] == "grande" else min(cites)
    return _selon(n, q, [_f(p) for p in q["propositions"]], cible, f"la plus {m[1]} vaut {cible}")


def egale_a_un(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(r"Quelle fraction de dénominateur (\d+) est égale à 1 \?", enonce)
    if m:
        b = int(m[1])
        return _selon(n, q, [_ecrite(p) for p in q["propositions"]], (b, b), f"{b}/{b} = 1")
    m = re.fullmatch(r"Combien de ([a-zéè]+) font (1|\d+/\d+) \?", enonce)
    if not m:
        return None
    d, valeur = _part(m[1]), Fraction(1) if m[2] == "1" else _f(m[2])
    if d is None or valeur is None or (valeur * d).denominator != 1:
        return Verdict(A_RELIRE)
    combien = int(valeur * d)
    return _selon(n, q, entiers(q), combien, f"{m[2]} = {combien}/{d}")


def numerateur_denominateur(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(r"Dans la fraction (\d+)/(\d+), quel est le (numérateur|dénominateur) \?", enonce)
    if not m:
        return None
    cible = int(m[1]) if m[3] == "numérateur" else int(m[2])
    return _selon(n, q, entiers(q), cible, f"le {m[3]} de {m[1]}/{m[2]} est {cible}")


RECONNAISSEURS = (*RECONNAISSEURS, fraction_ecrite, parts_d_un_tout, ecriture_de_fractions, fraction_extreme, egale_a_un,
                  numerateur_denominateur)


# --- les grandeurs (étape 5.4) --------------------------------------------------------------------------------------

# les unités, relues de leur côté (en millimètres, grammes, centilitres) ; les noms au pluriel
FACTEURS = {"mm": 1, "cm": 10, "dm": 100, "m": 1000, "km": 1_000_000, "g": 1, "kg": 1000, "t": 1_000_000,
            "cL": 1, "dL": 10, "L": 100}
GRANDEUR = {"mm": "l", "cm": "l", "dm": "l", "m": "l", "km": "l", "g": "m", "kg": "m", "t": "m", "cL": "c", "dL": "c",
            "L": "c"}
PAR_NOM = {"millimètres": "mm", "centimètres": "cm", "décimètres": "dm", "mètres": "m", "kilomètres": "km",
           "grammes": "g", "kilogrammes": "kg", "tonnes": "t", "centilitres": "cL", "décilitres": "dL", "litres": "L"}
U = r"(?:mm|cm|dm|km|m|kg|g|t|cL|dL|L)"


def _mesure(texte: str) -> tuple[str, int] | None:
    """« 1 200 g » → ("m", 1200) : la grandeur et la valeur en unité de base."""
    m = re.fullmatch(rf"({N}) ({U})", texte.strip())
    return (GRANDEUR[m[2]], entier(m[1]) * FACTEURS[m[2]]) if m else None


def conversion(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(rf"Combien de ([a-zéè]+) font ({N}) ({U})(?: ({N}) ({U}))? \?", enonce)
    if not m or m[1] not in PAR_NOM:
        return None
    cible = PAR_NOM[m[1]]
    total = entier(m[2]) * FACTEURS[m[3]] + (entier(m[4]) * FACTEURS[m[5]] if m[4] else 0)
    unites = {m[3], cible} | ({m[5]} if m[5] else set())
    if len({GRANDEUR[u] for u in unites}) != 1 or total % FACTEURS[cible]:
        return Verdict(A_RELIRE)
    resultat = total // FACTEURS[cible]
    return _selon(n, q, entiers(q), resultat, f"cela fait {resultat} {m[1]}")


def complement_a_l_unite(n: int, q: dict, enonce: str) -> Verdict | None:
    """« Combien de centimètres manque-t-il à 70 cm pour faire 1 m ? » : 30."""
    m = re.fullmatch(rf"Combien de ([a-zéè]+) manque-t-il à ({N}) ({U}) pour faire 1 ({U}) \?", enonce)
    if not m or m[1] not in PAR_NOM:
        return None
    cible, donne, grande = PAR_NOM[m[1]], entier(m[2]) * FACTEURS[m[3]], FACTEURS[m[4]]
    if len({GRANDEUR[u] for u in (cible, m[3], m[4])}) != 1 or not 0 < donne < grande or (grande - donne) % FACTEURS[cible]:
        return Verdict(A_RELIRE)
    resultat = (grande - donne) // FACTEURS[cible]
    return _selon(n, q, entiers(q), resultat, f"il manque {resultat} {m[1]}")


def mesure_extreme(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(rf"Quelle est la plus (grande|petite) (longueur|masse|contenance) : ((?:{N} {U}, )+{N} {U} ou {N} {U}) \?",
                     enonce)
    if not m:
        return None
    debut, _, dernier = m[3].rpartition(" ou ")
    cites = [_mesure(x) for x in debut.split(", ") + [dernier]]
    if None in cites or len({g for g, _ in cites}) != 1 or len({v for _, v in cites}) != len(cites):
        return Verdict(A_RELIRE)
    cible = (max if m[1] == "grande" else min)(cites, key=lambda c: c[1])
    return _selon(n, q, [_mesure(p) for p in q["propositions"]], cible, f"la plus {m[1]} {m[2]} est celle de {cible[1]}")


def _centimes(texte: str) -> int | None:
    """« 2,60 € » → 260 ; « 16 € » → 1600."""
    m = re.fullmatch(rf"({N})(?:,(\d\d))? €", texte.strip())
    return entier(m[1]) * 100 + (int(m[2]) if m[2] else 0) if m else None


def monnaie_somme(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(r"Combien font (.+) \?", enonce)
    if not m or "€" not in m[1] and "centime" not in m[1]:
        return None
    total = 0
    for objet in re.split(r", | et ", m[1]):
        o = re.fullmatch(r"(\d+) (?:billet|pièce)s? de (\d+) (€|centimes)", objet.strip())
        if not o:
            return Verdict(A_RELIRE)
        total += int(o[1]) * int(o[2]) * (100 if o[3] == "€" else 1)
    return _selon(n, q, [_centimes(p) for p in q["propositions"]], total, f"cela fait {total} centimes")


def rendre_la_monnaie(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(rf"Tu paies ({N}(?:,\d\d)? €) un objet à ({N}(?:,\d\d)? €)\. Combien te rend-on \?", enonce)
    if not m:
        return None
    rendu = _centimes(m[1]) - _centimes(m[2])
    if rendu <= 0:
        return Verdict(A_RELIRE)
    return _selon(n, q, [_centimes(p) for p in q["propositions"]], rendu, f"on rend {rendu} centimes")


def centimes(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(r"Combien de centimes font (\d+) € \?", enonce)
    if m:
        return _selon(n, q, entiers(q), int(m[1]) * 100, f"{m[1]} € = {int(m[1]) * 100} centimes")
    m = re.fullmatch(r"Comment écrit-on (\d+) € et (\d+) centimes \?", enonce)
    if not m or int(m[2]) >= 100:
        return None if not m else Verdict(A_RELIRE)
    ecrit = f"{m[1]},{int(m[2]):02d} €"  # l'écriture, pas seulement la valeur : « 3,5 € » n'est pas « 3,05 € »
    return _selon(n, q, [p.strip() for p in q["propositions"]], ecrit, f"on écrit {ecrit}")


def montants_poses(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(rf"Pose et calcule ({N}(?:,\d\d)? €) ([+−]) ({N}(?:,\d\d)? €)\.", enonce)
    if not m:
        return None
    a, b = _centimes(m[1]), _centimes(m[3])
    resultat = a + b if m[2] == "+" else a - b
    if resultat < 0:
        return Verdict(A_RELIRE)
    return _selon(n, q, [_centimes(p) for p in q["propositions"]], resultat, f"le résultat est {resultat} centimes")


def _heure(texte: str) -> int | None:
    m = re.fullmatch(r"(\d{1,2}) h(?: (\d\d))?", texte.strip())
    return int(m[1]) * 60 + (int(m[2]) if m[2] else 0) if m and int(m[1]) < 24 else None


EN_MOTS = {"un quart d'heure": 15, "une demi-heure": 30, "trois quarts d'heure": 45, "une heure": 60, "deux heures": 120}


def _duree(texte: str) -> int | None:
    """« 1 h 15 min » → 75 ; « 45 min » → 45 ; « 2 h » → 120 ; « une demi-heure » → 30."""
    texte = texte.strip()
    if texte in EN_MOTS:
        return EN_MOTS[texte]
    m = re.fullmatch(r"(?:(\d+) h)?(?: ?(\d+) min)?", texte)
    return (int(m[1] or 0) * 60 + int(m[2] or 0)) if m and (m[1] or m[2]) else None


def durees(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(r"Combien de minutes (?:y a-t-il dans|font) (.+) \?", enonce)
    if m:
        d = _duree(m[1])
        return Verdict(A_RELIRE) if d is None else _selon(n, q, entiers(q), d, f"{m[1]}, c'est {d} minutes")
    m = re.fullmatch(r"Il est (\d{1,2} h(?: \d\d)?)\. Quelle heure sera-t-il dans (.+) \?", enonce)
    if m:
        depart, ajout = _heure(m[1]), _duree(m[2])
        if depart is None or ajout is None or depart + ajout >= 24 * 60:
            return Verdict(A_RELIRE)
        return _selon(n, q, [_heure(p) for p in q["propositions"]], depart + ajout, "l'heure d'arrivée")
    m = re.fullmatch(r"Combien de temps s'écoule entre (\d{1,2} h(?: \d\d)?) et (\d{1,2} h(?: \d\d)?) \?", enonce)
    if m:
        ecart = _heure(m[2]) - _heure(m[1])
        return Verdict(A_RELIRE) if ecart <= 0 else _selon(n, q, [_duree(p) for p in q["propositions"]], ecart,
                                                             f"il s'écoule {ecart} minutes")
    m = re.fullmatch(r"(\d{2}) h, c'est quelle heure de l'après-midi ou du soir \?", enonce)
    if m:
        h = int(m[1])
        if not 13 <= h <= 23:
            return Verdict(A_RELIRE)
        return _selon(n, q, [_heure(p) for p in q["propositions"]], (h - 12) * 60, f"{h} h, c'est {h - 12} h")
    m = re.fullmatch(r"Quelle est la plus (longue|courte) durée : (.+) ou (.+) \?", enonce)
    if m:
        cites = [_duree(x) for x in m[2].split(", ") + [m[3]]]
        if None in cites or len(set(cites)) != len(cites):
            return Verdict(A_RELIRE)
        cible = max(cites) if m[1] == "longue" else min(cites)
        return _selon(n, q, [_duree(p) for p in q["propositions"]], cible, f"la plus {m[1]} dure {cible} minutes")
    return None


RECONNAISSEURS = (*RECONNAISSEURS, conversion, complement_a_l_unite, mesure_extreme, monnaie_somme, rendre_la_monnaie, centimes,
                  montants_poses, durees)
