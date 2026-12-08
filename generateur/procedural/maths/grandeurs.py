"""Les grandeurs, du CP au CE2 (lot 5, étape 5.4 : docs/Generateur-Procedural/lot-5-maths-cycle-2.md §4) : ce qui se
calcule. Les unités et leurs relations (1 m = 100 cm, 1 kg = 1 000 g, 1 L = 100 cL), la comparaison de mesures, la
monnaie (la valeur de pièces et de billets, rendre la monnaie, les euros et les centimes, l'écriture à virgule, les
montants posés au CE2), les durées (les minutes d'une heure, l'heure qu'il sera, le temps écoulé, les heures du matin et
de l'après-midi). Le modèle n'écrit rien. L'unité adaptée et les ordres de grandeur, qui se lisent dans une table
relue : `estimer.py`.

Les unités de chaque classe (le programme) : au CP, le mètre et le centimètre ; au CE1, le kilomètre, le gramme et le
kilogramme en plus ; au CE2, le décimètre, le millimètre, la tonne, le litre, le décilitre et le centilitre.

Les mauvaises réponses sont des erreurs d'élève : un facteur 10 de trop ou de moins (3 m = 30 cm), le nombre gardé sans
convertir, la retenue oubliée dans les centimes, le nombre de pièces pris pour la somme, 15 h lu « 5 h », 100 minutes
prises pour 1 h.

Chaque énoncé est relu par N4 (validation/n4_cycle_2.py), qui refait la réponse de son côté (décision 7).
"""

import random
import re

from generateur.procedural import Precision, Retirer, Squelette, distracteurs
from generateur.procedural.maths import CYCLE_2
from generateur.procedural.maths.numeration import ecrire

NOM, TITRE, NOTION, NIVEAU = "grandeurs", "Les grandeurs et les mesures", "les grandeurs et les mesures", "CE1"
MATIERE, NIVEAUX = "maths", CYCLE_2
# (« gramme » est dans « programme », « unités » appartient aussi à la numération)
MOTS_CLES = ("longueur", "masse", "contenance", "mesure", "metre", " gramme", "kilogramme", "litre", "monnaie", "euro",
             "centime", "piece", "billet", "l'heure", "heures", "durees", "convers", "convertir")
EXCLUS = ("probleme", "fraction", "estim", "ordre de grandeur", "ordres de grandeur", "unite adaptee", "unite la mieux",
          "mieux adaptee", "reference", "perimetre", "diametre", "geometr", "figure", "solide", "angle")

# les unités, en unité de base (le millimètre, le gramme, le centilitre), et leur nom au pluriel
UNITES = {"longueur": {"mm": 1, "cm": 10, "dm": 100, "m": 1000, "km": 1_000_000},
          "masse": {"g": 1, "kg": 1000, "t": 1_000_000},
          "contenance": {"cL": 1, "dL": 10, "L": 100}}
NOMS = {"mm": "millimètres", "cm": "centimètres", "dm": "décimètres", "m": "mètres", "km": "kilomètres", "g": "grammes",
        "kg": "kilogrammes", "t": "tonnes", "cL": "centilitres", "dL": "décilitres", "L": "litres"}
PAR_CLASSE = {"CP": {"longueur": ("cm", "m")},
              "CE1": {"longueur": ("cm", "m", "km"), "masse": ("g", "kg")},
              "CE2": {"longueur": ("mm", "cm", "dm", "m", "km"), "masse": ("g", "kg", "t"), "contenance": ("cL", "dL", "L")}}
MAXIMUM = {"CP": 100, "CE1": 1000, "CE2": 10000}
MOT = {"longueur": "longueur", "masse": "masse", "contenance": "contenance"}

# la grandeur nommée est un critère de tous les genres : un genre qui ne la travaille pas se retire (« les longueurs » :
# les conversions et les comparaisons ; « comparer des durées » : les durées seules)
PRECISIONS = (
    Precision(r"longueurs?|\bmetres?\b|centimetres?|kilometres?|millimetres?|decimetres?|\bdistances?\b", "les longueurs",
              (), (("grandeur", ("longueur",)),)),
    Precision(r"\bmasses?\b|\bgrammes?\b|kilogrammes?|\btonnes?\b|\blourds?\b|\blegers?\b", "les masses", (),
              (("grandeur", ("masse",)),)),
    Precision(r"contenances?|\blitres?\b|centilitres?|decilitres?", "les contenances", (), (("grandeur", ("contenance",)),)),
    Precision(r"monnaie|\beuros?\b|centimes?|\bpieces?\b|\bbillets?\b|\bprix\b|\bachats?\b", "la monnaie", (),
              (("grandeur", ("monnaie",)),)),
    # avant les durées : « lire l'heure » est l'horloge (étape 5.7)
    Precision(r"horloges?|aiguilles?|lire l.?heure", "lire l'heure", ("horloge",), (("grandeur", ("duree",)),)),
    # « comparer des durées », « calculer des durées » : les durées seules (lues avant « comparer des mesures »)
    Precision(r"(?:compar|calcul|mesur)\w* (?:des |les |deux |une )?durees?|durees? ecoulees?|temps ecoule",
              "les durées", ("durees",), (("grandeur", ("duree",)),)),
    Precision(r"\bl'heure\b|\bheures?\b|\bminutes?\b|\bdurees?\b|\bhoraires?\b|\bmatin\b|apres-midi",
              "les heures et les durées", (), (("grandeur", ("duree",)),)),
    Precision(r"convers|convertir|relations? entre|\bunites?\b", "les conversions", ("conversions",)),
    Precision(r"compar|plus (?:grande?|petite?|longue?|courte?|lourde?|legere?)\b|\branger\b|ordonner",
              "comparer des mesures", ("comparer", "durees")),
)


def mesure(base: int, unite: str, grandeur: str) -> str:
    """En unité de base (mm, g, cL) → « 3 m », « 1 200 g » (un nombre entier de l'unité)."""
    return f"{ecrire(base // UNITES[grandeur][unite])} {unite}"


def _grandeurs(niveau: str, criteres: dict | None) -> list[str]:
    permises = list(PAR_CLASSE[niveau])
    voulues = (criteres or {}).get("grandeur")  # « la monnaie », « les durées » : aucune de ces grandeurs
    retenues = [g for g in permises if not voulues or g in voulues]
    if not retenues:
        raise Retirer("cette grandeur n'est pas au programme de la classe")
    return retenues


def _seulement(grandeur: str, criteres: dict | None) -> None:
    """La monnaie, les durées : écartées si une autre grandeur est demandée (« les longueurs »)."""
    voulues = (criteres or {}).get("grandeur")
    if voulues and grandeur not in voulues:
        raise Retirer("une autre grandeur est demandée")


# --- les unités ------------------------------------------------------------------------------------------------------

def conversions(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Combien de centimètres font 3 m ? » (300) ; « Combien de mètres font 400 cm ? » (4) ; « Combien de
    centimètres manque-t-il à 70 cm pour faire 1 m ? » (30) ; au CE2, « Combien de centimètres font 2 m 35 cm ? »
    (235)."""
    grandeur = rng.choice(_grandeurs(niveau, criteres))
    unites = PAR_CLASSE[niveau][grandeur]
    grande, petite = sorted(rng.sample(unites, 2), key=lambda u: -UNITES[grandeur][u])
    facteur = UNITES[grandeur][grande] // UNITES[grandeur][petite]
    plafond = MAXIMUM[niveau]
    if facteur > plafond:
        raise Retirer("hors du champ")
    n = rng.randint(1, max(1, min(10, plafond // facteur)))  # des quantités réalistes : jusqu'à 10 de la grande unité
    forme = rng.choice(("vers petite", "vers grande", "complement")
                       + (("mixte",) if niveau == "CE2" and facteur <= 100 else ()))
    if forme == "vers petite":
        juste = n * facteur
        enonce = f"Combien de {NOMS[petite]} font {ecrire(n)} {grande} ?"
        # 3 m = 30 cm, 3 m = 3 000 cm, 3 m = 3 cm, 1 km = 10 m, 1 m = 90 cm
        erreurs = [n * facteur // 10, n * facteur * 10, n, n + facteur, juste + facteur, juste // 100,
                   juste - facteur // 10]
        explication = f"1 {grande} = {ecrire(facteur)} {petite}, donc {ecrire(n)} {grande} = {ecrire(n)} × {ecrire(facteur)} = {ecrire(juste)} {petite}."
        cle = ("conversion", n, grande, petite)
    elif forme == "vers grande":
        juste = n
        enonce = f"Combien de {NOMS[grande]} font {ecrire(n * facteur)} {petite} ?"
        erreurs = [n * 10, n * facteur, max(1, n * facteur // 100) if facteur > 100 else n + 10, n + 1, n * 100]
        explication = f"{ecrire(facteur)} {petite} = 1 {grande}, donc {ecrire(n * facteur)} {petite} = {ecrire(n)} {grande}."
        cle = ("conversion", n * facteur, petite, grande)
    elif forme == "complement":  # « Combien de centimètres manque-t-il à 70 cm pour faire 1 m ? » (30)
        pas = max(1, facteur // 20)
        donne = rng.randint(1, facteur // pas - 1) * pas
        juste = facteur - donne
        enonce = f"Combien de {NOMS[petite]} manque-t-il à {ecrire(donne)} {petite} pour faire 1 {grande} ?"
        erreurs = [donne, juste + facteur // 10, juste - facteur // 10, juste + pas, juste - pas, 100 - donne % 100]
        explication = f"1 {grande} = {ecrire(facteur)} {petite}, et {ecrire(donne)} + {ecrire(juste)} = {ecrire(facteur)}."
        cle = ("complement", donne, petite, grande)
    else:
        reste = rng.randint(1, facteur - 1)
        n = rng.randint(1, 9)
        juste = n * facteur + reste
        enonce = f"Combien de {NOMS[petite]} font {n} {grande} {reste} {petite} ?"
        erreurs = [n + reste, n * 10 + reste, int(f"{n}{reste}") if int(f"{n}{reste}") != juste else juste + 10,
                   juste + facteur, n * facteur]
        explication = f"{n} {grande} = {ecrire(n * facteur)} {petite}, et {ecrire(n * facteur)} + {reste} = {ecrire(juste)} {petite}."
        cle = ("mixte", n, reste, grande, petite)
    return Squelette(
        genre=f"{NOM}.conversions", enonce=enonce, reponse=ecrire(juste),
        distracteurs=distracteurs(ecrire(juste), [ecrire(e) for e in erreurs if 0 < e <= plafond and e != juste]),
        explication=explication, cle=cle)


def comparer(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Quelle est la plus grande longueur : 1 m, 90 cm, 120 cm ou 2 m ? » : des mesures écrites dans des unités
    différentes ; la plus grande, ou la plus petite. Au CP : le mètre et des centimètres jusqu'à 100."""
    grandeur = rng.choice(_grandeurs(niveau, criteres))
    unites = PAR_CLASSE[niveau][grandeur]
    grande, petite = sorted(rng.sample(unites, 2), key=lambda u: -UNITES[grandeur][u])
    facteur = UNITES[grandeur][grande] // UNITES[grandeur][petite]
    plafond = MAXIMUM[niveau]  # le plus grand nombre de la petite unité
    if facteur > plafond:
        raise Retirer("hors du champ")
    centre = rng.randint(1, max(1, min(5, plafond // facteur))) * facteur  # « 2 m » : 200 cm ; au plus 5 de la grande unité
    ecarts = [facteur // 10, facteur // 4, facteur // 2, facteur // 5, 3 * facteur // 10]
    candidats = {centre}
    for e in rng.sample(ecarts, len(ecarts)):
        for v in (centre - e, centre + e):
            if 0 < v <= plafond and e:
                candidats.add(v)
    valeurs = rng.sample(sorted(candidats), 4) if len(candidats) >= 4 else None
    if valeurs is None or centre not in valeurs and rng.random() < 0.7:
        valeurs = ([centre] + rng.sample(sorted(candidats - {centre}), 3)) if len(candidats) >= 4 else None
    if valeurs is None:
        raise Retirer("pas assez de mesures")
    base = UNITES[grandeur][petite]
    ecrites = [mesure(v * base, grande if v % facteur == 0 else petite, grandeur) for v in valeurs]
    plus = rng.random() < 0.5
    cible = max(valeurs) if plus else min(valeurs)
    juste = ecrites[valeurs.index(cible)]
    mot = "grande" if plus else "petite"
    ordre = list(range(4))
    rng.shuffle(ordre)
    cites = [ecrites[i] for i in ordre]
    return Squelette(
        genre=f"{NOM}.comparer",
        enonce=f"Quelle est la plus {mot} {MOT[grandeur]} : {', '.join(cites[:-1])} ou {cites[-1]} ?",
        reponse=juste, distracteurs=tuple(e for e in ecrites if e != juste),
        explication=f"On écrit toutes les mesures dans la même unité ({petite}) : la plus {mot} est {juste}, soit "
                    f"{ecrire(cible)} {petite}.",
        cle=("comparer", grandeur, tuple(sorted(valeurs)), petite, plus))


# --- la monnaie ------------------------------------------------------------------------------------------------------

def euros(centimes: int) -> str:
    """260 → « 2,60 € » ; 1600 → « 16 € »."""
    e, c = divmod(centimes, 100)
    return f"{ecrire(e)} €" if c == 0 else f"{ecrire(e)},{c:02d} €"


BILLETS, PIECES_EUROS, PIECES_CENTIMES = (5, 10, 20, 50), (1, 2), (10, 20, 50)


def _objet(nombre: int, nom: str, valeur: str) -> str:
    return f"{nombre} {nom}{'s' if nombre > 1 else ''} de {valeur}"


def monnaie(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """La valeur de pièces et de billets ; rendre la monnaie ; au CE1 et au CE2, les centimes et l'écriture à virgule ;
    au CE2, les montants posés."""
    _seulement("monnaie", criteres)
    formes = ["somme", "rendre"] + (["centimes", "virgule"] if niveau != "CP" else []) + (["posee"] if niveau == "CE2" else [])
    forme = rng.choice(formes)
    if forme == "somme":
        billet = rng.choice([x for x in BILLETS if x < MAXIMUM[niveau]])
        n_b = rng.randint(1, max(1, min(3, (MAXIMUM[niveau] - 10) // billet)))
        piece, n_p = rng.choice(PIECES_EUROS), rng.randint(2, 4)
        objets = [_objet(n_b, "billet", f"{billet} €"), _objet(n_p, "pièce", f"{piece} €")]
        total = (billet * n_b + piece * n_p) * 100
        erreurs = [(billet + piece) * 100, (n_b + n_p) * 100, (billet * n_b + piece) * 100, (billet + piece * n_p) * 100,
                   total + 100, total - 100, total + billet * 100]
        if niveau != "CP" and rng.random() < 0.5:  # des centimes en plus
            c, n_c = rng.choice(PIECES_CENTIMES), rng.randint(2, 4)
            objets.append(_objet(n_c, "pièce", f"{c} centimes"))
            total += c * n_c
            erreurs = [e + c * n_c for e in erreurs] + [total + c, total - c * n_c + c, total + 100]
        if total > MAXIMUM[niveau] * 100:
            raise Retirer("hors du champ")
        enonce = "Combien font " + ", ".join(objets[:-1]) + f" et {objets[-1]} ?"
        return Squelette(
            genre=f"{NOM}.monnaie", enonce=enonce, reponse=euros(total),
            distracteurs=distracteurs(euros(total), [euros(e) for e in erreurs if e > 0 and e != total]),
            explication=f"On ajoute la valeur de chaque billet et de chaque pièce : cela fait {euros(total)}.",
            cle=("somme", tuple(objets)))
    if forme == "rendre":
        paye = rng.choice((5, 10, 20, 50)) * 100
        prix = rng.randint(1, paye // 100 - 1) * 100 + (rng.choice((0, 0, 10, 20, 50, 60, 80)) if niveau != "CP" else 0)
        if prix >= paye:
            raise Retirer("prix trop élevé")
        juste = paye - prix
        erreurs = [paye + prix, juste + 100, juste - 100, juste + 10 if prix % 100 else juste + 200,
                   (paye // 100 - prix // 100) * 100 + prix % 100]
        return Squelette(
            genre=f"{NOM}.monnaie", enonce=f"Tu paies {euros(paye)} un objet à {euros(prix)}. Combien te rend-on ?",
            reponse=euros(juste), distracteurs=distracteurs(euros(juste), [euros(e) for e in erreurs if e > 0]),
            explication=f"On cherche ce qui manque à {euros(prix)} pour aller jusqu'à {euros(paye)} : "
                        f"{euros(paye)} − {euros(prix)} = {euros(juste)}.",
            cle=("rendre", paye, prix))
    if forme == "centimes":
        e = rng.randint(1, 9)
        return Squelette(
            genre=f"{NOM}.monnaie", enonce=f"Combien de centimes font {e} € ?", reponse=ecrire(e * 100),
            distracteurs=distracteurs(ecrire(e * 100), [ecrire(x) for x in (e * 10, e * 1000, e, e * 100 + 10, e * 100 - 10)
                                                        if x <= MAXIMUM[niveau]]),
            explication=f"1 € = 100 centimes, donc {e} € = {ecrire(e * 100)} centimes.", cle=("centimes", e))
    if forme == "virgule":
        # au CE1, « 9,90 € » au plus : la virgule oubliée (« 990 € ») reste dans le champ
        e, c = rng.randint(1, 9 if niveau == "CE1" else 20), rng.choice((5, 10, 20, 25, 40, 50, 60, 75, 80, 90))
        juste = euros(e * 100 + c)
        # 50 centimes écrits « ,05 », 5 centimes « ,5 », 25 centimes « ,2 » ; la virgule oubliée ; euros et centimes inversés
        fausses = [f"{e},{c} €" if c < 10 else f"{e},0{c // 10} €" if c % 10 == 0 else f"{e},{c // 10} €",
                   f"{e * 100 + c} €", f"{c},{e:02d} €", f"{e + c} €"]
        return Squelette(
            genre=f"{NOM}.monnaie", enonce=f"Comment écrit-on {e} € et {c} centimes ?", reponse=juste,
            distracteurs=distracteurs(juste, [x for x in fausses if x != juste]),
            explication=f"Avant la virgule, les euros ; après, les centimes, sur deux chiffres : {juste}.",
            cle=("virgule", e, c))
    # posée (CE2)
    plus = rng.random() < 0.5
    a, b = (rng.randint(100, 5000) * 10 + rng.choice((0, 5)) for _ in range(2))  # en centimes : de 10 € à 500 €
    if not plus and a < b:
        a, b = b, a
    if a == b:
        raise Retirer("différence nulle")
    juste = a + b if plus else a - b
    if juste > MAXIMUM[niveau] * 100:
        raise Retirer("hors du champ")
    signe = "+" if plus else "−"
    sans_retenue = (a // 100 + b // 100) * 100 + (a % 100 + b % 100) % 100 if plus else \
        (a // 100 - b // 100) * 100 + abs(a % 100 - b % 100)
    erreurs = [sans_retenue, juste + 100, juste - 100, juste + 10, juste - 10]
    return Squelette(
        genre=f"{NOM}.monnaie", enonce=f"Pose et calcule {euros(a)} {signe} {euros(b)}.", reponse=euros(juste),
        distracteurs=distracteurs(euros(juste), [euros(e) for e in erreurs if e > 0 and e != juste]),
        explication=f"On pose les centimes sous les centimes et les euros sous les euros, virgule sous virgule : "
                    f"{euros(a)} {signe} {euros(b)} = {euros(juste)}.",
        cle=("posee", a, signe, b))


# --- les durées ------------------------------------------------------------------------------------------------------

def heure(minutes: int) -> str:
    """510 → « 8 h 30 » ; 540 → « 9 h »."""
    h, m = divmod(minutes, 60)
    return f"{h} h" if m == 0 else f"{h} h {m:02d}"


def duree(minutes: int) -> str:
    """45 → « 45 min » ; 75 → « 1 h 15 min » ; 120 → « 2 h »."""
    h, m = divmod(minutes, 60)
    return f"{m} min" if h == 0 else f"{h} h" if m == 0 else f"{h} h {m} min"


def _recoupe(a: str, b: str) -> bool:
    """« 45 min » se lit dans « 1 h 45 min », « 9 h » dans « 9 h 30 » : N3 le signale (deux réponses peut-être justes)."""
    court, long = sorted((a, b), key=len)
    return a != b and re.search(rf"(?<![\w,]){re.escape(court)}(?![\w,])", long) is not None


def sans_recoupement(reponse: str, candidats: list[str]) -> list[str]:
    """Les mauvaises réponses, dans l'ordre, dont aucune ne se lit dans la bonne ni dans une autre gardée (« 10 h » et
    « 10 h 45 » : le même piège de lecture)."""
    gardes: list[str] = []
    for c in candidats:
        if not any(_recoupe(c, x) for x in (reponse, *gardes)):
            gardes.append(c)
    return gardes


DUREES_CE1 = {15: "un quart d'heure", 30: "une demi-heure", 45: "trois quarts d'heure", 60: "une heure",
              120: "deux heures"}


def durees(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """Les minutes d'une durée ; l'heure qu'il sera ; le temps écoulé entre deux heures ; au CE1, l'heure de
    l'après-midi ; au CE2, comparer des durées."""
    _seulement("duree", criteres)
    formes = ["minutes", "plus tard", "ecoule"] + (["apres-midi"] if niveau == "CE1" else ["comparer"])
    forme = rng.choice(formes)
    pas = 15 if niveau == "CE1" else 5
    if forme == "minutes":
        if niveau == "CE1":
            m, mots = rng.choice([(k, v) for k, v in DUREES_CE1.items() if k < 120])
            enonce = f"Combien de minutes y a-t-il dans {mots} ?"
        else:
            m = rng.randint(1, 3) * 60 + rng.choice((0, 15, 30, 45, 10, 20))
            enonce = f"Combien de minutes font {duree(m)} ?"
        erreurs = [m + 40 if m >= 60 else m + 10, m // 60 * 100 + m % 60 if m >= 60 else m * 2, m - 15, m + 15, 100]
        return Squelette(
            genre=f"{NOM}.durees", enonce=enonce, reponse=str(m),
            distracteurs=distracteurs(str(m), [str(e) for e in erreurs if e > 0 and e != m]),
            explication=f"1 h = 60 min : {duree(m)}, c'est {m} minutes.", cle=("minutes", m))
    if forme == "plus tard":
        depart = rng.randint(7 * 60 // pas, 17 * 60 // pas) * pas
        if niveau == "CE1":
            ajout, mots = rng.choice(list(DUREES_CE1.items()))
        else:
            ajout = rng.randint(1, 23) * 5
            mots = duree(ajout)
        juste = depart + ajout
        erreurs = [depart - ajout, juste + 60, juste - 60 if ajout > 60 else juste + 15, juste + 5, juste - 15, juste + 30]
        return Squelette(
            genre=f"{NOM}.durees", enonce=f"Il est {heure(depart)}. Quelle heure sera-t-il dans {mots} ?",
            reponse=heure(juste),
            distracteurs=distracteurs(heure(juste), sans_recoupement(heure(juste), [heure(e) for e in erreurs
                                                                                    if 0 < e < 24 * 60 and e != juste])),
            explication=f"{heure(depart)} + {duree(ajout)} = {heure(juste)}.", cle=("plus tard", depart, ajout))
    if forme == "ecoule":
        debut = rng.randint(7 * 60 // pas, 16 * 60 // pas) * pas
        juste = rng.randint(1, (120 if niveau == "CE1" else 180) // pas) * pas
        fin = debut + juste
        erreurs = [juste + 60, juste + 15, juste - 15, juste + 30, juste + 40 if juste >= 60 else juste + 45]
        return Squelette(
            genre=f"{NOM}.durees", enonce=f"Combien de temps s'écoule entre {heure(debut)} et {heure(fin)} ?",
            reponse=duree(juste),
            distracteurs=distracteurs(duree(juste), sans_recoupement(duree(juste), [duree(e) for e in erreurs
                                                                                    if e > 0 and e != juste])),
            explication=f"De {heure(debut)} à {heure(fin)}, il s'écoule {duree(juste)}.", cle=("ecoule", debut, fin))
    if forme == "apres-midi":
        h = rng.randint(13, 23)
        juste = h - 12
        erreurs = [h % 10, h - 10, juste + 1, juste - 1, 12]
        return Squelette(
            genre=f"{NOM}.durees", enonce=f"{h} h, c'est quelle heure de l'après-midi ou du soir ?",
            reponse=f"{juste} h", distracteurs=distracteurs(f"{juste} h", [f"{e} h" for e in erreurs if 0 < e != juste]),
            explication=f"Après midi, on compte de nouveau à partir de 1 : {h} − 12 = {juste}, donc {h} h, c'est {juste} h.",
            cle=("apres-midi", h))
    # comparer des durées (CE2)
    choix = rng.sample([60, 75, 90, 100, 110, 120, 130, 135, 150, 165, 180, 200], 4)
    ecrites = [duree(c) if rng.random() < 0.5 else f"{c} min" for c in choix]
    if len(set(ecrites)) < 4 or any(_recoupe(a, b) for a in ecrites for b in ecrites):
        raise Retirer("doublon, ou une durée qui se lit dans une autre (« 1 h » et « 1 h 30 min »)")
    plus = rng.random() < 0.5
    cible = max(choix) if plus else min(choix)
    juste = ecrites[choix.index(cible)]
    mot = "longue" if plus else "courte"
    return Squelette(
        genre=f"{NOM}.durees", enonce=f"Quelle est la plus {mot} durée : {', '.join(ecrites[:-1])} ou {ecrites[-1]} ?",
        reponse=juste, distracteurs=tuple(e for e in ecrites if e != juste),
        explication=f"Tout en minutes (1 h = 60 min) : la plus {mot} est {juste}, soit {cible} minutes.",
        cle=("comparer durees", tuple(sorted(choix)), plus))


# --- l'horloge (étape 5.7 : une figure dessinée par le programme) ------------------------------------------------------

def _douze(h: int) -> int:
    return (h - 1) % 12 + 1


def horloge(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Quelle heure indique l'horloge ? » sous une horloge à aiguilles : au CP, des heures entières ; au CE1, des heures,
    des demi-heures et des quarts d'heure ; au CE2, de 5 en 5 minutes. Les erreurs d'élève : les aiguilles inversées, la
    petite aiguille lue sur l'heure d'après (8 h 45 : « 9 h 45 »), le nombre que montre la grande aiguille pris pour les
    minutes (« 8 h 06 »), une heure de plus ou de moins."""
    _seulement("duree", criteres)
    h = rng.randint(1, 12)
    m = 0 if niveau == "CP" else rng.choice((0, 15, 30, 45)) if niveau == "CE1" else rng.randrange(0, 60, 5)
    juste = h * 60 + m
    if niveau == "CP":  # des heures entières seulement : la grande aiguille, sur le 12, lue comme l'heure (« 12 h »)
        erreurs = [12 * 60 if h != 12 else 6 * 60, _douze(h + 1) * 60, _douze(h - 1) * 60, _douze(h + 2) * 60,
                   _douze(h + 6) * 60]
    else:
        erreurs = [(m // 5 or 12) * 60 + (h * 5) % 60]                   # les aiguilles inversées
        if m >= 30:
            erreurs.append(_douze(h + 1) * 60 + m)                       # 8 h 45 lu « 9 h 45 »
        if m:
            erreurs.append(h * 60 + m // 5)                              # « 8 h 06 » : le 6 lu comme des minutes
        erreurs += [_douze(h + 1) * 60 + m, _douze(h - 1) * 60 + m,      # une heure de trop ou de moins
                    h * 60 + (m + 30) % 60, h * 60 + (m + 15) % 60]
    reponse = heure(juste)
    grande = m // 5 or 12
    petite = f"sur le {h}" if m == 0 else f"entre le {h} et le {_douze(h + 1)}"
    return Squelette(
        genre=f"{NOM}.horloge", enonce="Quelle heure indique l'horloge ?", reponse=reponse,
        distracteurs=distracteurs(reponse, sans_recoupement(reponse, [heure(e) for e in erreurs if e != juste])),
        explication=f"La petite aiguille (les heures) est {petite} ; la grande (les minutes) est sur le {grande}"
                    f"{'' if m == 0 else f', soit {m} minutes'} : il est {reponse}.",
        cle=("horloge", h, m), figure={"genre": "horloge", "heures": h, "minutes": m})


GENRES = (conversions, comparer, monnaie, durees, horloge)
CLASSES_DU_GENRE = {"conversions": CYCLE_2, "comparer": CYCLE_2, "monnaie": CYCLE_2, "durees": ("CE1", "CE2"),
                    "horloge": CYCLE_2}
_G = {"CP": "maths.cp.longueurs-masses.{:02d}", "CE1": "maths.ce1.longueurs-masses.{:02d}",
      "CE2": "maths.ce2.longueurs-masses-contenances.{:02d}"}
_M, _D = "maths.{}.monnaie.{:02d}", "maths.{}.durees.{:02d}"
ATTENDUS = {
    "conversions": {"CP": (_G["CP"].format(5), _G["CP"].format(7)),
                    "CE1": (_G["CE1"].format(1), _G["CE1"].format(3), _G["CE1"].format(9), _G["CE1"].format(10)),
                    "CE2": tuple(_G["CE2"].format(i) for i in (1, 2, 11, 13, 18, 19))},
    "comparer": {"CP": (_G["CP"].format(5),), "CE1": (_G["CE1"].format(5), _G["CE1"].format(11)),
                 "CE2": tuple(_G["CE2"].format(i) for i in (4, 14, 17))},
    "monnaie": {"CP": tuple(_M.format("cp", i) for i in (2, 3, 5)), "CE1": tuple(_M.format("ce1", i) for i in (1, 3, 5, 6)),
                "CE2": tuple(_M.format("ce2", i) for i in (1, 2, 3))},
    # « Résoudre des problèmes […] impliquant des durées » (durees.04) : problemes.py
    "durees": {"CE1": tuple(_D.format("ce1", i) for i in (3, 4, 5)), "CE2": (_D.format("ce2", 3),)},
    "horloge": {"CP": (_D.format("cp", 1),), "CE1": (_D.format("ce1", 1),), "CE2": (_D.format("ce2", 1),)},
}
