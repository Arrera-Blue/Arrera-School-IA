"""Les fractions, au CE1 et au CE2 (lot 5, étape 5.3 : docs/Generateur-Procedural/lot-5-maths-cycle-2.md §4).

Le programme : des fractions d'un tout, toujours inférieures ou égales à 1 ; au CE1, des dénominateurs 2, 3, 4, 5, 6, 8
ou 10 ; au CE2, jusqu'à 12. Écrire et lire une fraction, le numérateur et le dénominateur, les parts d'un tout, comparer
(au CE1 : même dénominateur, ou numérateur 1 ; au CE2 aussi : même numérateur, ou un dénominateur multiple de l'autre),
les égalités (5/5 = 1 au CE1 ; 6/8 = 3/4 au CE2), additionner et soustraire (au CE1 : même dénominateur ; au CE2 aussi :
un dénominateur multiple de l'autre). Tout se calcule ; le modèle n'écrit rien.

Les mauvaises réponses sont des erreurs d'élève : la fraction renversée (8/3 pour 3/8), les parts prises et celles qui
restent confondues (3/5 pour 3/8), les numérateurs et les dénominateurs additionnés (1/5 + 2/5 = 3/10), le plus grand
dénominateur pris pour la plus grande fraction (1/10 > 1/3).

La voix (au CE1, chaque question est lue d'office) dit « 3/8 » : « 3 huitièmes ». Aucun énoncé ne demande donc de lire une
fraction écrite (« Comment se lit 3/8 ? ») : la voix donnerait la réponse.

Chaque énoncé est relu par N4 (n4_calcul pour « Calcule 1/5 + 2/5. » ; validation/n4_cycle_2.py pour le reste), qui
refait la réponse de son côté (décision 7).
"""

import random
from fractions import Fraction

from generateur.procedural import Precision, Retirer, Squelette, distracteurs
from generateur.procedural.maths.numeration import en_lettres

NOM, TITRE, NOTION, NIVEAU = "fractions_cycle_2", "Les fractions", "les fractions", "CE1"
MATIERE, NIVEAUX = "maths", ("CE1", "CE2")  # au CP, pas de fractions
MOTS_CLES = ("fraction", "demi", "tiers", "quart", "numerateur", "denominateur", "cinquieme", "huitieme", "dixieme")
EXCLUS = ("probleme", "longueur", "mesure", "monnaie", "euro", "heure", "duree", "graduee", "litre", "masse", "metre")
DENOMINATEURS = {"CE1": (2, 3, 4, 5, 6, 8, 10), "CE2": tuple(range(2, 13))}
NOMS = {2: ("demi", "demis"), 3: ("tiers", "tiers"), 4: ("quart", "quarts"), 5: ("cinquième", "cinquièmes"),
        6: ("sixième", "sixièmes"), 7: ("septième", "septièmes"), 8: ("huitième", "huitièmes"), 9: ("neuvième", "neuvièmes"),
        10: ("dixième", "dixièmes"), 11: ("onzième", "onzièmes"), 12: ("douzième", "douzièmes")}
# les touts du programme (« une ficelle », « un gâteau »…), et leur genre pour l'accord
TOUTS = (("Un gâteau", "coupé", "du gâteau"), ("Une tarte", "coupée", "de la tarte"), ("Une pizza", "coupée", "de la pizza"),
         ("Une ficelle", "coupée", "de la ficelle"))

PRECISIONS = (
    Precision(r"\becri|\blire|lecture", "écrire les fractions", ("ecrire",)),
    Precision(r"colori", "les fractions coloriées", ("colorier",)),  # une figure dessinée (étape 5.7)
    Precision(r"partag|\bparts?\b|\bd.un tout\b", "les parts d'un tout", ("parts", "colorier")),
    Precision(r"compar|plus grande|plus petite|ranger", "comparer", ("comparer",)),
    Precision(r"\begal|egalites?|fractions egales|equivalent", "les égalités de fractions", ("egalites",)),
    Precision(r"addition|soustraction|additionner|soustraire|calcul|somme", "additionner et soustraire", ("calculer",)),
    Precision(r"numerateur|denominateur", "le numérateur et le dénominateur", ("vocabulaire",)),
)


def f(a: int, b: int) -> str:
    return f"{a}/{b}"


def en_mots(a: int, b: int) -> str:
    """3/8 → « trois huitièmes » ; 1/2 → « un demi »."""
    return f"{en_lettres(a)} {NOMS[b][0 if a == 1 else 1]}"


def _fraction(rng: random.Random, niveau: str, unitaire: bool = False) -> tuple[int, int]:
    """Une fraction de la classe, inférieure à 1 (numérateur 1 si `unitaire`)."""
    b = rng.choice(DENOMINATEURS[niveau])
    return (1 if unitaire else rng.randint(1, b - 1)), b


def _voisins(b: int, niveau: str) -> list[int]:
    """Les dénominateurs de la classe les plus proches de b (au CE1, 8 : 6 et 10), du plus proche au plus loin."""
    return sorted((x for x in DENOMINATEURS[niveau] if x != b), key=lambda x: (abs(x - b), x))


def _ecriture(a: int, b: int, signe: str, c: int, d: int) -> str:
    return f"{f(a, b)} {signe} {f(c, d)}"


# --- les genres ------------------------------------------------------------------------------------------------------

def ecrire(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Comment s'écrit « trois huitièmes » ? » (3/8) : les fractions unitaires d'abord (1/2, 1/3… au CE1), puis les
    autres."""
    a, b = _fraction(rng, niveau, unitaire=niveau == "CE1" and rng.random() < 0.5)
    juste = f(a, b)
    # renversée ; le bon numérateur sur un dénominateur voisin de la classe ; un numérateur voisin
    autres = [f(b, a), *(f(a, x) for x in _voisins(b, niveau)[:2] if x > a), f(a + 1, b) if a + 1 < b else f(a - 1, b),
              f(b - a, b) if b - a != a else f(a, _voisins(b, niveau)[2])]
    return Squelette(
        genre=f"{NOM}.ecrire", enonce=f"Comment s'écrit « {en_mots(a, b)} » ?", reponse=juste,
        distracteurs=distracteurs(juste, autres),
        explication=f"« {en_mots(a, b)} » s'écrit {juste} : {a} au numérateur, {b} au dénominateur.",
        cle=("ecrire", a, b))


def parts(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Un gâteau est coupé en 8 parts égales. On en prend 3 : quelle fraction ? » (3/8) ; « On colorie 3/8 d'une
    figure. Quelle fraction reste à colorier ? » (5/8)."""
    b = rng.choice([x for x in DENOMINATEURS[niveau] if x >= 3])
    a = rng.choice([x for x in range(1, b) if 2 * x != b])  # la moitié : la part prise et le reste se confondraient
    if rng.random() < 0.5:
        tout, coupe, de = rng.choice(TOUTS)
        juste = f(a, b)
        return Squelette(
            genre=f"{NOM}.parts",
            enonce=f"{tout} est {coupe} en {b} parts égales. On en prend {a} : quelle fraction ?", reponse=juste,
            distracteurs=distracteurs(juste, [f(b, a), f(a, b - a), f(b - a, b), f(a, b + a)]),
            explication=f"On partage en {b} parts égales et on en prend {a} : c'est {juste} {de}.",
            cle=("prend", a, b))
    juste = f(b - a, b)
    return Squelette(
        genre=f"{NOM}.parts", enonce=f"On colorie {f(a, b)} d'une figure. Quelle fraction reste à colorier ?",
        reponse=juste, distracteurs=distracteurs(juste, [f(a, b), f(b - a, a), f(b, b - a), f(a, b - a)]),
        explication=f"La figure entière, c'est {f(b, b)}. {f(b, b)} − {f(a, b)} = {juste}.", cle=("reste", a, b))


def comparer(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """Comparer : même dénominateur, numérateur 1 (CE1, CE2) ; même numérateur, un dénominateur multiple de l'autre (CE2).
    « Compare 2/5 et 3/5 : quelle écriture est juste ? » ; « Quelle est la plus grande : 1/3, 1/6, 1/8 ou 1/10 ? »."""
    formes = ["denominateur", "unitaires"] + (["numerateur", "multiple"] if niveau == "CE2" else [])
    forme = rng.choice(formes)
    if forme == "unitaires":
        bs = rng.sample(DENOMINATEURS[niveau], 4)
        plus = rng.random() < 0.5
        juste = min(bs) if plus else max(bs)  # la plus grande a le plus petit dénominateur
        fractions = [f(1, x) for x in bs]
        mot = "grande" if plus else "petite"
        return Squelette(
            genre=f"{NOM}.comparer",
            enonce=f"Quelle est la plus {mot} : {', '.join(fractions[:-1])} ou {fractions[-1]} ?", reponse=f(1, juste),
            distracteurs=tuple(x for x in fractions if x != f(1, juste)),
            explication=f"Plus on partage en parts nombreuses, plus chaque part est petite : la plus {mot} est "
                        f"{f(1, juste)}.",
            cle=("unitaires", tuple(sorted(bs)), plus))
    if forme == "denominateur":
        b = rng.choice([x for x in DENOMINATEURS[niveau] if x >= 3])
        a, c = rng.sample(range(1, b), 2)
        x, y = (a, b), (c, b)
        raison = f"même dénominateur : on compare les numérateurs, {min(a, c)} parts, c'est moins que {max(a, c)} parts"
    elif forme == "numerateur":
        a = rng.randint(1, 6)
        b, d = rng.sample([x for x in DENOMINATEURS[niveau] if x > a], 2)
        x, y = (a, b), (a, d)
        raison = f"même numérateur : plus le dénominateur est grand, plus les parts sont petites"
    else:  # un dénominateur multiple de l'autre : 3/4 et 5/8
        b = rng.choice((2, 3, 4, 5, 6))
        d = b * rng.choice((2, 3, 4) if b <= 3 else (2,))
        if d > 12:
            raise Retirer("dénominateur trop grand")
        a, c = rng.randint(1, b - 1), rng.randint(1, d - 1)
        x, y = (a, b), (c, d)
        raison = f"{f(a, b)} = {f(a * d // b, d)}, et on compare {f(a * d // b, d)} et {f(c, d)}"
    if rng.random() < 0.5:
        x, y = y, x
    vx, vy = Fraction(*x), Fraction(*y)
    signe = "<" if vx < vy else ">" if vx > vy else "="
    juste = _ecriture(*x, signe, *y)
    autres = [_ecriture(*x, s, *y) for s in "<>=" if s != signe]
    return Squelette(
        genre=f"{NOM}.comparer", enonce=f"Compare {f(*x)} et {f(*y)} : quelle écriture est juste ?", reponse=juste,
        distracteurs=tuple(autres), explication=f"{raison[0].upper()}{raison[1:]}. Donc {juste}.",
        cle=("ecriture", x, y))


def egalites(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Quelle fraction est égale à 1 ? » (5/5 : CE1, CE2) ; « Quelle fraction est égale à 3/4 ? » (6/8) et « Combien
    de huitièmes font 3/4 ? » (6) au CE2."""
    if niveau == "CE1" or rng.random() < 0.25:  # 5/5 = 1
        b = rng.choice([x for x in DENOMINATEURS[niveau] if x >= 3])
        if rng.random() < 0.5:
            juste = f(b, b)
            return Squelette(
                genre=f"{NOM}.egalites", enonce=f"Quelle fraction de dénominateur {b} est égale à 1 ?", reponse=juste,
                distracteurs=distracteurs(juste, [f(1, b), f(b - 1, b), f(b - 2, b), f(2, b)]),
                explication=f"{juste}, c'est toutes les parts : le tout entier, 1.", cle=("un", b))
        return Squelette(
            genre=f"{NOM}.egalites", enonce=f"Combien de {NOMS[b][1]} font 1 ?", reponse=str(b),
            distracteurs=distracteurs(str(b), [str(1), str(b - 1), str(b + 1), str(2 * b), str(10) if b != 10 else "12"]),
            explication=f"Le tout entier, c'est toutes les parts : {f(b, b)} = 1, donc {b} {NOMS[b][1]}.",
            cle=("combien font 1", b))
    b = rng.choice((2, 3, 4, 5, 6))
    k = rng.choice([m for m in (2, 3, 4) if b * m <= 12])
    a = rng.randint(1, b - 1)
    d = b * k
    if rng.random() < 0.5:
        juste = f(a * k, d)
        autres = [f(a, d), f(a + k, b + k), f(a * k, b), f(a * k + 1, d), f(a * k - 1, d) if a * k > 1 else f(a, d + 1)]
        return Squelette(
            genre=f"{NOM}.egalites", enonce=f"Quelle fraction est égale à {f(a, b)} ?", reponse=juste,
            distracteurs=distracteurs(juste, autres),
            explication=f"On partage chaque part en {k} et on prend {k} fois plus de parts : {f(a, b)} = {juste}.",
            cle=("egale", a, b))  # le même énoncé, quelle que soit la fraction égale retenue
    juste = a * k
    return Squelette(
        genre=f"{NOM}.egalites", enonce=f"Combien de {NOMS[d][1]} font {f(a, b)} ?", reponse=str(juste),
        distracteurs=distracteurs(str(juste), [str(a), str(a + k), str(juste + 1), str(juste - 1), str(d)]),
        explication=f"{f(a, b)} = {f(juste, d)} : cela fait {juste} {NOMS[d][1 if juste > 1 else 0]}.",
        cle=("combien de", a, b, d))


def calculer(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Calcule 1/5 + 2/5. » (3/5) ; « Calcule 2/3 − 1/3. » (1/3) ; au CE2 aussi « Calcule 1/2 + 1/4. » (3/4)."""
    plus = rng.random() < 0.5
    if niveau == "CE2" and rng.random() < 0.4:  # un dénominateur multiple de l'autre
        b = rng.choice((2, 3, 4, 5, 6))
        d = b * rng.choice([m for m in (2, 3, 4) if b * m <= 12])
        a = rng.randint(1, b - 1)
        a_d = a * d // b
        if plus and a_d >= d - 1 or not plus and a_d < 2:
            raise Retirer("hors de 0 et 1")
        c = rng.randint(1, d - 1 - a_d) if plus else rng.randint(1, a_d - 1)
        resultat = a_d + c if plus else a_d - c
        juste = f(resultat, d)
        signe = "+" if plus else "−"
        autres = [f(a + c, b + d) if plus else f(abs(a - c), abs(b - d) or 1), f(a + c, d) if plus else f(abs(a - c), d),
                  f(resultat + 1, d), f(resultat, b) if resultat < b else f(resultat - 1, d)]
        return Squelette(
            genre=f"{NOM}.calculer", enonce=f"Calcule {f(a, b)} {signe} {f(c, d)}.", reponse=juste,
            distracteurs=distracteurs(juste, autres),
            explication=f"{f(a, b)} = {f(a_d, d)}, donc {f(a, b)} {signe} {f(c, d)} = {f(a_d, d)} {signe} {f(c, d)} = {juste}.",
            cle=("calcul", a, b, signe, c, d))
    b = rng.choice([x for x in DENOMINATEURS[niveau] if x >= 3])
    if plus:  # une somme inférieure à 1 ; une différence positive
        a = rng.randint(1, b - 2)
        c = rng.randint(1, b - 1 - a)
    else:
        a = rng.randint(2, b - 1)
        c = rng.randint(1, a - 1)
    resultat = a + c if plus else a - c
    juste = f(resultat, b)
    signe = "+" if plus else "−"
    autres = [f(a + c, 2 * b) if plus else f(a - c, b + b), f(a + c, b) if not plus else f(abs(a - c) or 1, b),
              f(resultat + 1, b), f(resultat - 1, b) if resultat > 1 else f(resultat, b + 1)]
    autres = [x for x in autres + [f(a, b), f(c, b), f(resultat + 2, b)] if not x.startswith("0/")]
    nom = NOMS[b][1]
    return Squelette(
        genre=f"{NOM}.calculer", enonce=f"Calcule {f(a, b)} {signe} {f(c, b)}.", reponse=juste,
        distracteurs=distracteurs(juste, autres),
        explication=f"Des {nom} {'plus' if plus else 'moins'} des {nom} : {a} {signe} {c} = {resultat}, donc "
                    f"{f(a, b)} {signe} {f(c, b)} = {juste}.",
        cle=("calcul", a, b, signe, c, b))


def vocabulaire(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Dans la fraction 3/8, quel est le dénominateur ? » (8) ; le numérateur."""
    a, b = _fraction(rng, niveau)
    if a == 1 and b == 2:
        raise Retirer("trop peu de nombres")
    cherche = rng.choice(("numérateur", "dénominateur"))
    juste = a if cherche == "numérateur" else b
    autre = b if juste == a else a
    return Squelette(
        genre=f"{NOM}.vocabulaire", enonce=f"Dans la fraction {f(a, b)}, quel est le {cherche} ?", reponse=str(juste),
        distracteurs=distracteurs(str(juste), [str(autre), str(a + b), str(b - a), str(juste + 1), str(juste * 2)]),
        explication=f"Dans {f(a, b)}, le dénominateur {b} dit en combien de parts égales on partage ; le numérateur {a}, "
                    f"combien on en prend. Le {cherche} est {juste}.",
        cle=("vocabulaire", a, b, cherche))


def colorier(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Quelle fraction de la figure est coloriée ? » sous une bande ou un disque partagés en parts égales (étape 5.7 :
    une figure dessinée par le programme). Les erreurs d'élève : la part qui n'est pas coloriée, les parts coloriées
    rapportées aux autres (3/5 pour 3 parts sur 8), la fraction renversée."""
    n = rng.choice(DENOMINATEURS[niveau])
    k = rng.randint(1, n - 1)
    juste = f"{k}/{n}"
    candidats = [f"{n - k}/{n}", f"{k}/{n - k}", f"{n}/{k}", f"{k + 1}/{n}", f"{k - 1}/{n}" if k > 1 else f"{k}/{n + 1}"]
    candidats = [c for c in candidats if int(c.split("/")[1]) in DENOMINATEURS[niveau] or c == f"{n}/{k}"]
    forme = rng.choice(("bande", "disque"))
    return Squelette(
        genre=f"{NOM}.colorier", enonce="Quelle fraction de la figure est coloriée ?", reponse=juste,
        distracteurs=distracteurs(juste, candidats),
        explication=f"La figure est partagée en {n} parts égales et {k} sont coloriées : {juste}.",
        cle=("colorier", forme, n, k), figure={"genre": "parts", "forme": forme, "parts": n, "coloriees": k})


GENRES = (ecrire, parts, comparer, egalites, calculer, vocabulaire, colorier)
CLASSES_DU_GENRE = {g.__name__: NIVEAUX for g in GENRES}
_F = "maths.{}.fractions.{:02d}"
ATTENDUS = {
    "ecrire": {"CE1": (_F.format("ce1", 1), _F.format("ce1", 2))},
    "parts": {"CE1": (_F.format("ce1", 1), _F.format("ce1", 2))},
    "comparer": {"CE1": (_F.format("ce1", 4), _F.format("ce1", 5)), "CE2": (_F.format("ce2", 3),)},
    "egalites": {"CE1": (_F.format("ce1", 2),), "CE2": (_F.format("ce2", 1),)},
    "calculer": {"CE1": (_F.format("ce1", 6),), "CE2": (_F.format("ce2", 4),)},
    "vocabulaire": {"CE1": (_F.format("ce1", 3),)},
    "colorier": {"CE1": (_F.format("ce1", 1), _F.format("ce1", 2))},
}
