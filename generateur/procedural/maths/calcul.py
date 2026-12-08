"""Le calcul, du CP au CE2 (lot 5, étape 5.2 : docs/Generateur-Procedural/lot-5-maths-cycle-2.md §4).

Les faits numériques (les tables d'addition et de multiplication, dans les deux sens ; les doubles, les moitiés, les
multiples de 25 et les décompositions de 60 que le programme nomme), le calcul réfléchi (+ 9, − 9, + 10, × 10, × 4…), le
produit par décomposition (14 × 6 = 10 × 6 + 4 × 6), les opérations posées, le sens de la multiplication et de la
division, les mots des opérations (somme, différence, terme, produit, facteur, multiple). Tout se calcule ; le modèle
n'écrit rien (décision 4 du lot 5).

Les mauvaises réponses sont des erreurs d'élève : la retenue oubliée (47 + 38 = 75) ou écrite bout à bout (715), la
soustraction chiffre à chiffre du plus petit au plus grand (52 − 38 = 26), la table voisine (7 × 8 = 48), l'opération
confondue (7 + 8 = 56), + 10 au lieu de + 9, les produits partiels mal alignés (47 × 23 = 235).

Le champ des nombres (le programme) : résultats jusqu'à 100 au CP, 1 000 au CE1, 10 000 au CE2. Chaque énoncé est relu
par N4 (n4_calcul pour « Calcule 7 + 5. », « Quelle est la somme de… » ; validation/n4_cycle_2.py pour le reste), qui
refait la réponse de son côté (décision 7).
"""

import random

from generateur.procedural import Precision, Retirer, Squelette, distracteurs
from generateur.procedural.maths import CYCLE_2
from generateur.procedural.maths.numeration import ecrire

NOM, TITRE, NOTION, NIVEAU = "calcul", "Le calcul", "le calcul", "CE1"
MATIERE, NIVEAUX = "maths", CYCLE_2  # NIVEAU : la classe par défaut ; NIVEAUX : celles où il s'applique
MOTS_CLES = ("calcul", "addition", "soustraction", "multiplication", "division", "table", "double", "moitie",
             "complement", "operation", "pose", "en colonnes", "somme", "difference", "produit", "multiple", "facteur",
             "ajouter", "soustraire", "multiplier", "partag")
# ce qui relève d'un autre générateur du lot (la numération, les fractions, les grandeurs, les problèmes, la géométrie)
EXCLUS = ("fraction", "probleme", "monnaie", "euro", "mesure", "longueur", "masse", "contenance", "heure", "duree",
          "solide", "figure", "tableau", "diagramme", "en lettres", "ordinaux", "convers", "metre", " gramme", "kilogramme",
          "litre", "centime", "cartesien", "fois plus", "fois moins",
          # la géométrie (« sommets » contient « somme »)
          "geometr", "sommet", "face", "arete", "cube", "pave", "solide", "cote", "angle", "symetr")
MAXIMUM = {"CP": 100, "CE1": 1000, "CE2": 10000}
PLUS, MOINS, FOIS, DIVISE = "+", "−", "×", "÷"

MENTAL = ("tables_addition", "tables_multiplication", "doubles_moities", "complement", "calcul_reflechi", "multiplier",
          "decomposer_produit")
PRECISIONS = (
    Precision(r"posee?s?\b|en colonnes?|\bposer\b", "les opérations posées", ("posee",)),
    Precision(r"tables? d.addition", "les tables d'addition", ("tables_addition",)),
    # des tables nommées (« les tables de 2, 3, 4 et 5 ») : celles-là seulement (critère de fin du lot 5)
    Precision(r"\btables? (?:de multiplication )?(?:de |du |des )((?:\d+(?:, ?| et | ou ))*\d+)\b", "la table de {}",
              ("tables_multiplication",), nombres="table"),
    Precision(r"tables? de multiplication|tables? de \d+\b|\btables\b", "les tables de multiplication",
              ("tables_multiplication",)),
    Precision(r"doubles?|moities?|moitie", "les doubles et les moitiés", ("doubles_moities",)),
    # « les compléments à 10 » : de 1 à 9 (la dizaine supérieure, c'est 10 ; critère de fin du lot 5)
    Precision(r"complements? (?:a|au) (\d+)\b", "les compléments à {}", ("complement",), nombres="cible"),
    Precision(r"complements?", "les compléments", ("complement",)),
    Precision(r"decompos|distributiv", "le produit par décomposition", ("decomposer_produit",)),
    Precision(r"\bdivisions?\b|\bpartag|÷", "la division", ("division",)),
    Precision(r"\bsommes?\b|\bdifferences?\b|\bproduits?\b|\btermes?\b|\bfacteurs?\b|\bmultiples?\b|vocabulaire",
              "les mots des opérations", ("vocabulaire",)),
    Precision(r"sens de la multiplication|addition(?:s)? (?:repetee|itere)|\bcommutativ", "le sens de la multiplication",
              ("sens",)),
    Precision(r"calcul mental|calculer mentalement|de tete|calcul reflechi", "le calcul mental", MENTAL),
    # une opération nommée : un critère pour tous les genres (`genres` vide), qui écarte ceux qui ne la font pas ; avec
    # une autre notion, seulement elle (« les soustractions posées » : des soustractions, posées)
    Precision(r"\badditions?\b|\bajouter\b", "l'addition", (), (("operation", (PLUS,)),)),
    Precision(r"\bsoustractions?\b|\bsoustraire\b|\benlever\b", "la soustraction", (), (("operation", (MOINS,)),)),
    Precision(r"\bmultiplications?\b|\bmultiplier\b", "la multiplication", (), (("operation", (FOIS,)),)),
)

# les faits que le programme nomme (« Connaitre des faits multiplicatifs usuels »), classe par classe
DOUBLES = {"CP": [*range(1, 11), 20, 30, 40, 50],
           "CE1": [*range(1, 16), 20, 25, 30, 35, 40, 45, 50, 100, 150, 200, 250, 300, 500],
           "CE2": [*range(1, 21), 25, 30, 35, 40, 45, 50, 60, 75, 100, 150, 200, 250, 300, 400, 500, 600]}
MOITIES = {"CP": [*range(2, 21, 2), 40, 60, 80, 100],
           "CE1": [*range(2, 31, 2), 40, 50, 60, 70, 80, 90, 100, 200, 300, 400, 500, 600, 1000],
           "CE2": [*range(2, 41, 2), 50, 60, 70, 80, 90, 100, 120, 150, 200, 300, 400, 500, 600, 800, 1000, 1200]}
TABLES_MULTIPLICATION = {"CE1": (2, 3, 4, 5, 10), "CE2": tuple(range(2, 11))}


def _sans_operation(criteres: dict | None) -> None:
    """Un genre qui n'est pas une opération (le double, la moitié, les mots) : écarté si une opération est demandée."""
    if (criteres or {}).get("operation"):
        raise Retirer("une opération est demandée")


def _operations(criteres: dict | None, permises: tuple[str, ...]) -> tuple[str, ...]:
    """Les opérations du genre, restreintes à celles qu'une notion précise demande (« les soustractions »)."""
    voulues = (criteres or {}).get("operation")
    retenues = tuple(o for o in permises if not voulues or o in voulues)
    if not retenues:
        raise Retirer("l'opération demandée n'est pas dans ce genre")
    return retenues


def calculer(a: int, op: str, b: int) -> int:
    return {PLUS: a + b, MOINS: a - b, FOIS: a * b}[op]


def _sans_retenue(a: int, b: int) -> int:
    """47 + 38 en oubliant la retenue : 75 (chaque colonne garde seulement ses unités)."""
    resultat, rang = 0, 1
    while a or b:
        resultat += (a % 10 + b % 10) % 10 * rang
        a, b, rang = a // 10, b // 10, rang * 10
    return resultat


def _chiffre_a_chiffre(a: int, b: int) -> int:
    """52 − 38 en soustrayant dans chaque colonne le plus petit chiffre du plus grand : 26."""
    resultat, rang = 0, 1
    while a or b:
        resultat += abs(a % 10 - b % 10) * rang
        a, b, rang = a // 10, b // 10, rang * 10
    return resultat


def _erreurs(a: int, op: str, b: int) -> list[int]:
    """Les erreurs d'élève les plus fréquentes pour a op b, de la plus plausible à la moins plausible."""
    juste = calculer(a, op, b)
    if op == PLUS:
        return [_sans_retenue(a, b), juste + 10, juste - 10, juste + 1, juste - 1, a - b if a > b else b - a]
    if op == MOINS:
        return [_chiffre_a_chiffre(a, b), juste + 10, juste - 10, juste + 1, juste - 1, a + b]
    # la multiplication : une table voisine, l'addition à la place, un facteur de plus ou de moins
    return [a * (b + 1), a * (b - 1), (a + 1) * b, (a - 1) * b, a + b, juste + 10, juste - 10]


def _possibles(rng: random.Random, juste: int, erreurs: list[int], plafond: int) -> list[str]:
    return [ecrire(e) for e in erreurs if 0 < e <= plafond and e != juste]


def _calcule(rng: random.Random, a: int, op: str, b: int, explication: str, genre: str, plafond: int,
             cle: tuple, erreurs: list[int] | None = None) -> Squelette:
    juste = calculer(a, op, b)
    erreurs = (erreurs or []) + _erreurs(a, op, b)
    return Squelette(
        genre=f"{NOM}.{genre}", enonce=f"Calcule {ecrire(a)} {op} {ecrire(b)}.", reponse=ecrire(juste),
        distracteurs=distracteurs(ecrire(juste), _possibles(rng, juste, erreurs, plafond)),
        explication=explication, cle=cle)


def _a_trou(rng: random.Random, a: int, op: str, c: int, genre: str, plafond: int, cle: tuple) -> Squelette:
    """« Complète : 7 + … = 12. » (5) ; « Complète : 4 × … = 12. » (3)."""
    manquant = c - a if op == PLUS else c // a
    if manquant <= 0 or (op == FOIS and c % a):
        raise Retirer("pas de nombre entier qui convienne")
    erreurs = [c + a, c, manquant + 1, manquant - 1, manquant + 10] if op == PLUS else \
        [c - a, c * a, manquant + 1, manquant - 1, c]
    explication = (f"{ecrire(c)} − {ecrire(a)} = {ecrire(manquant)} : {ecrire(a)} + {ecrire(manquant)} = {ecrire(c)}."
                   if op == PLUS else f"{ecrire(a)} × {ecrire(manquant)} = {ecrire(c)}.")
    return Squelette(
        genre=f"{NOM}.{genre}", enonce=f"Complète : {ecrire(a)} {op} … = {ecrire(c)}.", reponse=ecrire(manquant),
        distracteurs=distracteurs(ecrire(manquant), _possibles(rng, manquant, erreurs, plafond)),
        explication=explication, cle=cle)


# --- les faits numériques --------------------------------------------------------------------------------------------

def tables_addition(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """Les tables d'addition dans les deux sens : « Calcule 7 + 5. », « Calcule 12 − 5. », « Complète : 7 + … = 12. »."""
    ops = _operations(criteres, (PLUS, MOINS))
    a, b = rng.randint(2, 10), rng.randint(2, 10)
    c = a + b
    forme = rng.choice((["somme", "trou"] if PLUS in ops else []) + (["difference"] if MOINS in ops else []))
    if forme == "somme":
        return _calcule(rng, a, PLUS, b, f"Dans la table d'addition : {a} + {b} = {c}.", "tables_addition", 100,
                        ("addition", min(a, b), max(a, b)))
    if forme == "difference":
        return _calcule(rng, c, MOINS, a, f"{c} − {a} = {b}, car {a} + {b} = {c}.", "tables_addition", 100,
                        ("soustraction", c, a))
    return _a_trou(rng, a, PLUS, c, "tables_addition", 100, ("trou +", a, c))


def tables_multiplication(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """Les tables de multiplication dans les deux sens (CE1 : 2, 3, 4, 5 et 10 ; CE2 : toutes) : « Calcule 7 × 8. »,
    « Complète : 7 × … = 56. »."""
    _operations(criteres, (FOIS,))
    voulues = (criteres or {}).get("table")
    tables = [t for t in TABLES_MULTIPLICATION[niveau] if not voulues or str(t) in voulues]
    if not tables or (voulues and len(tables) < len(voulues)):
        raise Retirer("une table demandée n'est pas au programme de la classe")
    a, b = rng.choice(tables), rng.randint(2, 10)
    if rng.random() < 0.5:
        return _calcule(rng, a, FOIS, b, f"Dans la table de {a} : {a} × {b} = {a * b}.", "tables_multiplication",
                        MAXIMUM[niveau], ("multiplication", min(a, b), max(a, b)))
    return _a_trou(rng, a, FOIS, a * b, "tables_multiplication", MAXIMUM[niveau], ("trou ×", a, a * b))


def doubles_moities(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Quel est le double de 35 ? » (70) ; « Quelle est la moitié de 48 ? » (24) : les faits que le programme nomme,
    et d'autres nombres de la classe (« Déterminer la moitié d'un nombre pair »)."""
    _sans_operation(criteres)
    if rng.random() < 0.5:
        n = rng.choice(DOUBLES[niveau])
        juste = 2 * n
        # n + 2 (ajouter 2), la moitié, n (rien fait), le triple ; ± 10 (la retenue) seulement à partir de 10
        erreurs = [n + 2, n // 2 if n % 2 == 0 else n + 1, *([juste + 10, juste - 10] if n >= 10 else []), juste + 1,
                   3 * n, n, juste - 1]
        return Squelette(
            genre=f"{NOM}.doubles_moities", enonce=f"Quel est le double de {ecrire(n)} ?", reponse=ecrire(juste),
            distracteurs=distracteurs(ecrire(juste), _possibles(rng, juste, erreurs, 2 * MAXIMUM[niveau])),
            explication=f"Le double de {ecrire(n)}, c'est {ecrire(n)} + {ecrire(n)} = {ecrire(juste)}.",
            cle=("double", n))
    if rng.random() < 0.7:
        n = rng.choice(MOITIES[niveau])
    else:  # un autre nombre pair de la classe : 34, 58, 346
        n = rng.randrange(22, min(MAXIMUM[niveau], 1000) + 1, 2)
    juste = n // 2
    dizaines, unites = divmod(n, 10)
    erreurs = [dizaines // 2 * 10 + unites // 2,  # chaque chiffre divisé par 2, sans la dizaine qui reste : 34 → 12
               2 * n, n, *([juste + 10, juste - 10] if n >= 20 else []), juste + 1, juste - 1, juste + 2, n - 2]
    return Squelette(
        genre=f"{NOM}.doubles_moities", enonce=f"Quelle est la moitié de {ecrire(n)} ?", reponse=ecrire(juste),
        distracteurs=distracteurs(ecrire(juste), _possibles(rng, juste, erreurs, 2 * MAXIMUM[niveau])),
        explication=f"La moitié de {ecrire(n)}, c'est {ecrire(juste)}, car {ecrire(juste)} + {ecrire(juste)} = {ecrire(n)}.",
        cle=("moitie", n))


def complement(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Combien faut-il ajouter à 37 pour arriver à 40 ? » (3) : le complément à la dizaine supérieure (CP) ; « les
    compléments à 10 » : de 1 à 9 (« Combien faut-il ajouter à 7 pour arriver à 10 ? »)."""
    _operations(criteres, (PLUS,))
    voulue = (criteres or {}).get("cible")
    if voulue and voulue != ("10",):
        raise Retirer("seuls les compléments à 10 et à la dizaine supérieure sont au programme du CP")
    n = rng.randint(1, 9) if voulue else rng.randint(11, 98)
    if n % 10 == 0:
        raise Retirer("déjà une dizaine")
    cible = n // 10 * 10 + 10
    juste = cible - n
    erreurs = ([n, juste + 1, juste - 1, juste + 2, 10 + juste] if voulue
               else [n % 10, juste + 10, 10 - juste if 10 - juste != juste else juste + 2, juste + 1, juste - 1])
    return Squelette(
        genre=f"{NOM}.complement", enonce=f"Combien faut-il ajouter à {n} pour arriver à {cible} ?", reponse=str(juste),
        distracteurs=distracteurs(str(juste), _possibles(rng, juste, erreurs, 100)),
        explication=f"{n} + {juste} = {cible}.", cle=("complement", n))


# --- le calcul réfléchi ----------------------------------------------------------------------------------------------

AJOUTS = {"CP": (PLUS, (1, 2, 10, 20, 30, 40, 50, 60, 70, 80, 90, 3, 4, 5, 6, 7, 8, 9)),
          "CE1": (PLUS, (9, 19, 29, 10, 20, 30, 40, 50, 100, 200, 300)),
          "CE2": (PLUS, (8, 9, 18, 19, 28, 29, 38, 39))}
RETRAITS = {"CP": (1, 2, 10, 20, 30, 40, 50), "CE1": (9, 10, 20, 30, 100, 200, 3, 4, 5, 6, 7, 8),
            "CE2": (9, 19, 29, 39)}


def calcul_reflechi(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Calcule 47 + 9. », « Calcule 63 − 9. », « Calcule 50 − 7. » (CP : un nombre entier de dizaines moins un nombre
    inférieur à 10) ; au CP, aussi la somme de deux nombres inférieurs à 100."""
    ops = _operations(criteres, (PLUS, MOINS))
    op = rng.choice(ops)
    plafond = 100 if niveau == "CP" else 1000  # le calcul mental, sur des nombres jusqu'à 1 000 au CE2 aussi
    if op == PLUS:
        if niveau == "CP" and rng.random() < 0.25:  # ajouter deux nombres inférieurs à 100
            a, b = rng.randint(11, 60), rng.randint(11, 39)
        else:
            b = rng.choice(AJOUTS[niveau][1])
            if plafond - b < 11:
                raise Retirer("hors du champ")
            a = rng.randint(11, plafond - b)
        if a + b > plafond:
            raise Retirer("hors du champ")
        voisin = 10 * round(b / 10)
        explication = (f"{a} + {b}, c'est {a} + {voisin} − {voisin - b} = {a + b}." if voisin - b in (1, 2)
                       else f"{a} + {b} = {a + b}.")
        return _calcule(rng, a, PLUS, b, explication, "calcul_reflechi", plafond, ("+", a, b))
    if niveau == "CP" and rng.random() < 0.3:  # un nombre entier de dizaines moins un nombre inférieur à 10
        a, b = rng.randint(2, 9) * 10, rng.randint(2, 9)
    else:
        a, b = rng.randint(41, plafond), rng.choice(RETRAITS[niveau])
    if a - b <= 0:
        raise Retirer("hors du champ")
    voisin = 10 * round(b / 10)
    explication = (f"{a} − {b}, c'est {a} − {voisin} + {voisin - b} = {a - b}." if voisin - b in (1, 2)
                   else f"{a} − {b} = {a - b}.")
    return _calcule(rng, a, MOINS, b, explication, "calcul_reflechi", plafond, ("−", a, b))


def multiplier(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """× 10 (CE1 : un nombre inférieur à 100) ; × 10 ou × 100, × 4 ou × 8, un nombre inférieur à 10 × un nombre entier de
    dizaines (CE2) ; les faits usuels : les multiples de 25, les décompositions de 60 (CE2), « Complète : 2 × … = 70. »."""
    _operations(criteres, (FOIS,))
    forme = rng.choice(("10", "usuel") if niveau == "CE1" else ("10", "100", "4 ou 8", "dizaines", "usuel"))
    if forme == "10":
        a = rng.randint(11, 99)
        return _calcule(rng, a, FOIS, 10, f"Multiplier par 10 : chaque chiffre prend une valeur 10 fois plus grande. "
                                          f"{a} × 10 = {a * 10}.", "multiplier", MAXIMUM[niveau] * 10, ("×", a, 10),
                        [a + 10, a * 100, a * 10 + 10, a * 10 - 10, a])
    if forme == "100":
        a = rng.randint(11, 99)
        return _calcule(rng, a, FOIS, 100, f"Multiplier par 100 : chaque chiffre prend une valeur 100 fois plus grande. "
                                           f"{a} × 100 = {ecrire(a * 100)}.", "multiplier", MAXIMUM[niveau] * 10,
                        ("×", a, 100), [a + 100, a * 10, a * 1000, a * 100 + 100])
    if forme == "4 ou 8":
        a, b = rng.randint(11, 60), rng.choice((4, 8))
        return _calcule(rng, a, FOIS, b, f"Multiplier par {b}, c'est doubler {2 if b == 4 else 3} fois : "
                                         f"{a} × {b} = {a * b}.", "multiplier", MAXIMUM[niveau], ("×", a, b),
                        [a * b // 2, a * b * 2, a + b])
    if forme == "dizaines":
        a, d = rng.randint(2, 9), rng.randint(2, 9) * 10
        return _calcule(rng, a, FOIS, d, f"{a} × {d} = {a} × {d // 10} dizaines = {a * d // 10} dizaines = {a * d}.",
                        "multiplier", MAXIMUM[niveau], ("×", a, d), [a * d // 10, a * d * 10, a + d])
    # les faits usuels
    faits = [(2, n) for n in (25, 50, 35, 45, 150, 250, 500)] + [(k, 25) for k in (1, 3, 4)]
    if niveau == "CE2":  # les décompositions de 60 (sans 1 × 60 ni 6 × 10, déjà dans les tables)
        faits += [(2, 30), (3, 20), (4, 15), (5, 12)]
    a, b = rng.choice(faits)
    if rng.random() < 0.5:
        return _calcule(rng, a, FOIS, b, f"{a} × {b} = {a * b}.", "multiplier", MAXIMUM[niveau], ("×", a, b))
    return _a_trou(rng, a, FOIS, a * b, "multiplier", MAXIMUM[niveau], ("trou ×", a, a * b))


def decomposer_produit(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Calcule 14 × 6 en décomposant 14. » (CE1 : 11 à 19 ; CE2 : 11 à 99) : 10 × 6 + 4 × 6 = 60 + 24 = 84."""
    _operations(criteres, (FOIS,))
    a, b = rng.randint(11, 19 if niveau == "CE1" else 99), rng.randint(2, 9)
    dizaines, unites = a // 10 * 10, a % 10
    if unites == 0:
        raise Retirer("déjà un nombre entier de dizaines")
    juste = a * b
    erreurs = [dizaines * b + unites,  # 10 × 6 + 4 : le second produit oublié
               a // 10 * b + unites * b,  # 1 × 6 + 4 × 6 : la dizaine prise pour une unité
               dizaines * b + unites * b + 10, juste - 10, a + b, juste + b]
    return Squelette(
        genre=f"{NOM}.decomposer_produit", enonce=f"Calcule {a} × {b} en décomposant {a}.", reponse=ecrire(juste),
        distracteurs=distracteurs(ecrire(juste), _possibles(rng, juste, erreurs, MAXIMUM[niveau])),
        explication=f"{a} = {dizaines} + {unites}, donc {a} × {b} = {dizaines} × {b} + {unites} × {b} = "
                    f"{dizaines * b} + {unites * b} = {ecrire(juste)}.",
        cle=("decomposer", a, b))


# --- les opérations posées -------------------------------------------------------------------------------------------

def posee(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Pose et calcule 347 + 285. » : au CP, des additions (deux nombres à deux chiffres) ; au CE1, des additions et
    des soustractions jusqu'à 1 000 ; au CE2, jusqu'à 10 000, et des multiplications (2 ou 3 chiffres × 1 ou 2 chiffres)."""
    ops = _operations(criteres, {"CP": (PLUS,), "CE1": (PLUS, MOINS), "CE2": (PLUS, MOINS, FOIS)}[niveau])
    op = rng.choice(ops)
    chiffres = {"CP": 2, "CE1": 3, "CE2": 4}[niveau]
    if op == FOIS:
        b = rng.choice((rng.randint(3, 9), rng.randint(12, 49)))
        a = rng.randint(12, min(999, MAXIMUM[niveau] // b))
        if a % 10 == 0:
            raise Retirer("un nombre entier de dizaines")
    elif op == PLUS:
        a = rng.randint(10 ** (chiffres - 1), MAXIMUM[niveau] * 9 // 10)
        b = rng.randint(max(2, 10 ** (chiffres - 2) + 1), MAXIMUM[niveau] - a)
    else:
        a, b = rng.randint(10 ** (chiffres - 1), 10 ** chiffres - 1), rng.randint(10 ** (chiffres - 2) + 1, 10 ** chiffres - 1)
        if a < b:
            a, b = b, a
        if a - b <= 0:
            raise Retirer("hors du champ")
    juste = calculer(a, op, b)
    erreurs = _erreurs(a, op, b)
    if op == FOIS and b >= 10:  # les produits partiels mal alignés : 47 × 23 = 141 + 94 = 235
        erreurs = [a * (b % 10) + a * (b // 10)] + erreurs
    noms = {PLUS: "On additionne", MOINS: "On soustrait", FOIS: "On multiplie"}
    return Squelette(
        genre=f"{NOM}.posee", enonce=f"Pose et calcule {ecrire(a)} {op} {ecrire(b)}.", reponse=ecrire(juste),
        distracteurs=distracteurs(ecrire(juste), _possibles(rng, juste, erreurs, MAXIMUM[niveau])),
        explication=f"{noms[op]} colonne par colonne, en commençant par les unités, sans oublier les retenues : "
                    f"{ecrire(a)} {op} {ecrire(b)} = {ecrire(juste)}.",
        cle=("posee", a, op, b))


# --- le sens des opérations, leurs mots ------------------------------------------------------------------------------

def sens(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """Le sens de la multiplication : « 4 + 4 + 4, c'est combien de fois 4 ? » (CP) ; « Quelle multiplication est égale
    à 5 + 5 + 5 ? » ; « Quel calcul donne le même résultat que 7 × 3 ? » (la commutativité, CE1)."""
    _operations(criteres, (FOIS,))
    a, k = rng.randint(2, 10), rng.randint(2, 5)
    somme = " + ".join([str(a)] * k)
    if niveau == "CP":
        return Squelette(
            genre=f"{NOM}.sens", enonce=f"{somme}, c'est combien de fois {a} ?", reponse=str(k),
            distracteurs=distracteurs(str(k), [str(a), str(k * a), str(k + a), str(k + 1), str(k - 1)]),
            explication=f"Il y a {k} fois le nombre {a} : {somme} = {k} fois {a}.", cle=("fois", a, k))
    if rng.random() < 0.5:
        juste = f"{k} × {a}"
        fausses = [f"{a} × {a}", f"{k} + {a}", f"{k * a} × {a}", f"{k + 1} × {a}"]
        fausses = [f for f in fausses if f != juste and eval_simple(f) != k * a]
        return Squelette(
            genre=f"{NOM}.sens", enonce=f"Quelle multiplication est égale à {somme} ?", reponse=juste,
            distracteurs=distracteurs(juste, fausses),
            explication=f"{somme}, c'est {k} fois {a} : {juste} = {k * a}.", cle=("addition repetee", a, k))
    b = rng.randint(2, 10)
    if b == a:
        raise Retirer("le même facteur")
    juste = f"{b} × {a}"
    fausses = [f for f in (f"{a} + {b}", f"{a} × {a}", f"{b} × {b}", f"{a} − {b}" if a > b else f"{b} − {a}")
               if eval_simple(f) != a * b]
    return Squelette(
        genre=f"{NOM}.sens", enonce=f"Quel calcul donne le même résultat que {a} × {b} ?", reponse=juste,
        distracteurs=distracteurs(juste, fausses),
        explication=f"On peut changer l'ordre des facteurs : {a} × {b} = {b} × {a} = {a * b}.",
        cle=("commutativite", min(a, b), max(a, b)))


def eval_simple(expression: str) -> int:
    """« 3 × 5 » → 15 (une seule opération, deux entiers)."""
    a, op, b = expression.split(" ")
    return calculer(int(a), op, int(b))


def division(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """Le sens de la division et le symbole ÷ (CE2) : « Calcule 24 ÷ 6. » (4), dans les tables de multiplication."""
    _operations(criteres, (DIVISE,))
    b, q = rng.randint(2, 10), rng.randint(2, 10)
    a = b * q
    erreurs = [a - b, a + b, a * b, q + 1, q - 1, b]
    return Squelette(
        genre=f"{NOM}.division", enonce=f"Calcule {a} ÷ {b}.", reponse=str(q),
        distracteurs=distracteurs(str(q), [str(e) for e in erreurs if e > 0 and e != q]),
        explication=f"{a} ÷ {b} = {q}, car {b} × {q} = {a} : {a} partagé en {b} parts égales donne {q} par part.",
        cle=("division", a, b))


def vocabulaire(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """Les mots des opérations (CE2) : « Dans 12 + 7 = 19, comment s'appelle 19 ? » (la somme) ; « Quelle est la somme
    de 25 et 17 ? » ; « Quel est le produit de 6 et 7 ? » ; « Quel nombre est un multiple de 4 : 18, 22, 28 ou 30 ? »."""
    _sans_operation(criteres)
    forme = rng.choice(("nom", "somme", "difference", "produit", "multiple"))
    if forme == "nom":
        op = rng.choice((PLUS, MOINS, FOIS))
        a, b = (rng.randint(2, 9), rng.randint(2, 9)) if op == FOIS else (rng.randint(11, 60), rng.randint(2, 30))
        if op == MOINS and a <= b:
            raise Retirer("différence négative")
        c = calculer(a, op, b)
        resultat = {PLUS: "la somme", MOINS: "la différence", FOIS: "le produit"}[op]
        operande = "un facteur" if op == FOIS else "un terme"
        cible, juste = (c, resultat) if rng.random() < 0.6 else (rng.choice((a, b)), operande)
        if a == b or (cible == c and c in {a, b}):  # 40 − 20 = 20 : 20 est un terme et la différence
            raise Retirer("ambigu")
        noms = ["la somme", "la différence", "le produit", "un terme", "un facteur"]
        fausses = [n for n in noms if n != juste]
        return Squelette(
            genre=f"{NOM}.vocabulaire", enonce=f"Dans {a} {op} {b} = {c}, comment s'appelle {cible} ?", reponse=juste,
            distracteurs=distracteurs(juste, fausses),
            explication=(f"Le résultat d'une {'addition' if op == PLUS else 'soustraction' if op == MOINS else 'multiplication'} "
                         f"s'appelle {resultat} ; {'les nombres multipliés sont des facteurs' if op == FOIS else 'les nombres de départ sont des termes'}. "
                         f"Ici, {cible} est {juste}."),
            cle=("nom", a, op, b, cible))
    if forme in ("somme", "difference"):
        a, b = rng.randint(21, 99), rng.randint(11, 99)
        if forme == "difference":
            a, b = max(a, b), min(a, b)
            if a == b:
                raise Retirer("différence nulle")
            juste, op, mot = a - b, MOINS, "la différence entre"
        else:
            juste, op, mot = a + b, PLUS, "la somme de"
        return Squelette(
            genre=f"{NOM}.vocabulaire", enonce=f"Quelle est {mot} {a} et {b} ?", reponse=ecrire(juste),
            distracteurs=distracteurs(ecrire(juste), _possibles(rng, juste, _erreurs(a, op, b) + [a + b, a - b], MAXIMUM[niveau])),
            explication=f"{mot[0].upper()}{mot[1:]} {a} et {b}, c'est {a} {op} {b} = {ecrire(juste)}.",
            cle=(forme, a, b))
    if forme == "produit":
        a, b = rng.randint(2, 10), rng.randint(2, 10)
        return Squelette(
            genre=f"{NOM}.vocabulaire", enonce=f"Quel est le produit de {a} et {b} ?", reponse=str(a * b),
            distracteurs=distracteurs(str(a * b), _possibles(rng, a * b, _erreurs(a, FOIS, b), MAXIMUM[niveau])),
            explication=f"Le produit de {a} et {b}, c'est {a} × {b} = {a * b}.", cle=("produit", min(a, b), max(a, b)))
    d = rng.randint(3, 9)
    juste = d * rng.randint(3, 10)
    fausses = [juste + k for k in (1, 2, -1, -2, d // 2 + 1, 3) if (juste + k) % d and juste + k > 0]
    fausses = list(dict.fromkeys(fausses))
    rng.shuffle(fausses)
    choisis = fausses[:3]
    if len(choisis) < 3:
        raise Retirer("pas assez de nombres")
    cites = [juste, *choisis]
    rng.shuffle(cites)
    return Squelette(
        genre=f"{NOM}.vocabulaire",
        enonce=f"Quel nombre est un multiple de {d} : {', '.join(map(str, cites[:-1]))} ou {cites[-1]} ?",
        reponse=str(juste), distracteurs=tuple(map(str, choisis)),
        explication=f"{juste} = {d} × {juste // d} : {juste} est un multiple de {d}.", cle=("multiple", d, tuple(sorted(cites))))


GENRES = (tables_addition, tables_multiplication, doubles_moities, complement, calcul_reflechi, multiplier,
          decomposer_produit, posee, sens, division, vocabulaire)
CLASSES_DU_GENRE = {"tables_addition": CYCLE_2, "tables_multiplication": ("CE1", "CE2"), "doubles_moities": CYCLE_2,
                    "complement": ("CP",), "calcul_reflechi": CYCLE_2, "multiplier": ("CE1", "CE2"),
                    "decomposer_produit": ("CE1", "CE2"), "posee": CYCLE_2, "sens": ("CP", "CE1"),
                    "division": ("CE2",), "vocabulaire": ("CE2",)}
# les objectifs du programme (maths-cp.yaml…) que chaque genre travaille
_C, _O = "maths.{}.calcul-mental.{:02d}", "maths.{}.operations.{:02d}"
ATTENDUS = {
    "tables_addition": {"CP": (_C.format("cp", 1), _O.format("cp", 2)), "CE1": (_C.format("ce1", 1),),
                        "CE2": (_C.format("ce2", 1),)},
    "tables_multiplication": {"CE1": (_C.format("ce1", 2), _O.format("ce1", 2)), "CE2": (_C.format("ce2", 2),)},
    "doubles_moities": {"CP": (_C.format("cp", 2), _C.format("cp", 10)), "CE1": (_C.format("ce1", 3), _C.format("ce1", 9)),
                        "CE2": (_C.format("ce2", 3),)},
    "complement": {"CP": (_C.format("cp", 6),)},
    "calcul_reflechi": {"CP": tuple(_C.format("cp", i) for i in (3, 4, 5, 7, 8, 9, 11)),
                        "CE1": tuple(_C.format("ce1", i) for i in (4, 6, 7, 8)),
                        "CE2": tuple(_C.format("ce2", i) for i in (5, 6))},
    "multiplier": {"CE1": (_C.format("ce1", 5), _C.format("ce1", 3)),
                   "CE2": tuple(_C.format("ce2", i) for i in (3, 4, 7, 8))},
    "decomposer_produit": {"CE1": (_C.format("ce1", 10),), "CE2": (_C.format("ce2", 9),)},
    "posee": {"CP": (_O.format("cp", 3),), "CE1": (_O.format("ce1", 1),), "CE2": (_O.format("ce2", 2), _O.format("ce2", 5))},
    "sens": {"CP": (_O.format("cp", 4),), "CE1": (_O.format("ce1", 2), _O.format("ce1", 3))},
    "division": {"CE2": (_O.format("ce2", 4),)},
    "vocabulaire": {"CE2": (_O.format("ce2", 1), _O.format("ce2", 3))},
}
