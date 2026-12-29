"""La numération, du CP au CE2 (lot 5, étape 5.1 : docs/Generateur-Procedural/lot-5-maths-cycle-2.md §4).

Tout se calcule : la valeur d'un chiffre, une décomposition, une comparaison, un rangement, un encadrement, le nombre
suivant, l'écriture en lettres, la parité, un rang. Le modèle n'écrit rien (au cycle 2, jamais : décision 4 du lot 5).
Les mauvaises réponses sont des erreurs d'élève : les chiffres inversés (23 et 32), le chiffre pris pour sa valeur (4 et
40), le nombre de dizaines pris pour le chiffre des dizaines (34 et 4 dans 347), une dizaine de trop ou de moins, les
nombres écrits bout à bout (« soixante-quatorze » : 6014).

Le champ des nombres (le programme, §1) : jusqu'à 100 au CP, 1 000 au CE1, 10 000 au CE2 ; en lettres, jusqu'à 50 au
CP. L'écriture en lettres suit l'orthographe du programme (décision 3) : des traits d'union partout
(« trente-et-un », « six-cent-trente-cinq », « quatre-mille-six-cent-trente-cinq ») ; jamais l'autre écriture d'un même
nombre parmi les mauvaises réponses, qui sont toujours d'autres nombres bien écrits.

Chaque énoncé est lu par N4 (validation/n4_numeration.py), qui refait la réponse de son côté (décision 7).
"""

import random

from generateur.procedural import Precision, Retirer, Squelette, distracteurs
from generateur.procedural.maths import CYCLE_2

NOM, TITRE, NOTION, NIVEAU = "numeration", "La numération", "la numération", "CE1"
MATIERE, NIVEAUX = "maths", CYCLE_2  # NIVEAU : la classe par défaut ; NIVEAUX : celles où il s'applique
MOTS_CLES = ("numeration", "nombre", "chiffre", "dizaine", "centaine", "millier", "unites", "comparer", "compare",
             "graduee", "demi-droite", "bande numerique", "barres de dix", "plaques de cent",
             "ranger", "range ", "ordre croissant", "ordre decroissant", "encadr", "intercal", "suivant", "precedent",
             "pair", "parite", "ordinal", "ordinaux", "le rang", "en lettres", "en chiffres", "decompos", "compter de")
# ce qui relève d'un autre générateur du lot (le calcul, les fractions, les grandeurs, les problèmes, la géométrie)
EXCLUS = ("addition", "soustraction", "multipli", "division", "calcul", "table", "double", "moitie", "fraction",
          "probleme", "mesure", "longueur", "masse", "contenance", "monnaie", "euro", "heure", "duree", "solide",
          "figure", "donnees", "diagramme", "convers", "metre", " gramme", "kilogramme", "litre", "centime", "billet",
          "estim", "ordre de grandeur", "geometr", "pave", "pyramide", "face", "arete", "sommet", "cote", "angle",
          "carre", "rectangle", "triangle", "losange", "polygone", "symetr")

MAXIMUM = {"CP": 100, "CE1": 1000, "CE2": 10000}
EN_LETTRES_MAX = {"CP": 50, "CE1": 1000, "CE2": 10000}  # « à la fin du CP, … l'écriture en lettres jusqu'à cinquante »
# les limites qu'une demande peut nommer (« les nombres jusqu'à 100 ») : le plus grand nombre de l'exercice
LIMITES = (10, 20, 30, 40, 50, 59, 60, 69, 70, 79, 80, 90, 99, 100, 200, 300, 400, 500, 600, 700, 800, 900, 999, 1000,
           2000, 3000, 4000, 5000, 6000, 7000, 8000, 9000, 9999, 10000)
PRECISIONS = tuple(
    Precision(rf"\bjusqu'?(?:a|au|aux) {n}\b|\bjusqu'?a {n} ", f"jusqu'à {n}", (), (("maximum", (str(n),)),))
    for n in LIMITES
) + (
    Precision(r"chiffres? des\b|valeur des chiffres|valeur d.un chiffre|position des chiffres", "la valeur des chiffres",
              ("chiffre",)),
    Precision(r"decompos|unites de numeration|dizaines et (?:des |les )?unites|centaines, dizaines",
              "la décomposition des nombres", ("decomposition",)),
    Precision(r"compar|plus grand|plus petit|superieur|inferieur", "comparer", ("comparer",)),
    Precision(r"\branger|ordre croissant|ordre decroissant|ordonner", "ranger", ("ranger",)),
    Precision(r"encadr|intercal", "encadrer", ("encadrer",)),
    Precision(r"suivant|precedent|juste apres|juste avant|compter de|de \d+ en \d+|suite des nombres", "la suite des nombres",
              ("suite",)),
    Precision(r"en lettres|en chiffres|ecrire les nombres|ecriture des nombres|ecrire des nombres",
              "écrire les nombres", ("lettres",)),
    Precision(r"\bpairs?\b|impairs?|parite", "pair ou impair", ("parite",)),
    Precision(r"ordina|\ble rang\b|\bles rangs\b|position dans", "les nombres ordinaux", ("rang",)),
    # les figures dessinées (étape 5.7)
    Precision(r"droite graduee|demi-droite|graduations?|bande numerique", "la demi-droite graduée", ("droite",)),
    Precision(r"\bbarres?\b|\bplaques?\b|representations?|materiel", "les représentations des nombres", ("base_dix",)),
)

POSITIONS = ("unités", "dizaines", "centaines", "milliers")
UNITE = ("unité", "dizaine", "centaine", "millier")
ORDINAUX = ("premier", "deuxième", "troisième", "quatrième", "cinquième", "sixième", "septième", "huitième", "neuvième",
            "dixième", "onzième", "douzième", "treizième", "quatorzième", "quinzième", "seizième", "dix-septième",
            "dix-huitième", "dix-neuvième", "vingtième")


# --- les nombres ---------------------------------------------------------------------------------------------------

def ecrire(n: int) -> str:
    """2391 → « 2 391 » (une espace fine insécable entre les milliers, comme le programme)."""
    return f"{n:,}".replace(",", " ")


UNITES = ("zéro", "un", "deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf", "dix", "onze", "douze", "treize",
          "quatorze", "quinze", "seize")
DIZAINES = {2: "vingt", 3: "trente", 4: "quarante", 5: "cinquante", 6: "soixante"}


def _moins_de_cent(n: int) -> str:
    if n < 17:
        return UNITES[n]
    if n < 20:
        return "dix-" + UNITES[n - 10]
    d, u = divmod(n, 10)
    if d in (7, 9):  # soixante-dix… soixante-dix-neuf ; quatre-vingt-dix…
        base = "soixante" if d == 7 else "quatre-vingt"
        reste = n - (60 if d == 7 else 80)
        return base + ("-et-" if base == "soixante" and reste == 11 else "-") + _moins_de_cent(reste)
    if d == 8:
        return "quatre-vingts" if u == 0 else "quatre-vingt-" + UNITES[u]
    if u == 0:
        return DIZAINES[d]
    return DIZAINES[d] + ("-et-un" if u == 1 else "-" + UNITES[u])


def en_lettres(n: int) -> str:
    """L'orthographe du programme (rectifiée en 1990) : des traits d'union partout ; « cent » prend un s s'il est
    multiplié et termine le nombre (« deux-cents », mais « deux-cent-un ») ; « mille » ne change pas.
    31 → « trente-et-un » ; 635 → « six-cent-trente-cinq » ; 4635 → « quatre-mille-six-cent-trente-cinq »."""
    if not 0 <= n <= 10000:
        raise ValueError(n)
    milliers, reste = divmod(n, 1000)
    centaines, reste = divmod(reste, 100)
    mots = []
    if milliers:
        mots.append("mille" if milliers == 1 else f"{_moins_de_cent(milliers)}-mille")
    if centaines:
        if centaines == 1:
            mots.append("cent")
        else:
            mots.append(f"{UNITES[centaines]}-cent" + ("s" if reste == 0 else ""))
    if reste or not mots:
        mots.append(_moins_de_cent(reste))
    return "-".join(mots)


def _plus_grand(niveau: str, criteres: dict | None) -> int:
    """Le plus grand nombre permis : celui de la classe, ou la limite demandée (« jusqu'à 50 »), si elle est plus basse."""
    limite = (criteres or {}).get("maximum", (None,))[0]
    return min(MAXIMUM[niveau], int(limite)) if limite else MAXIMUM[niveau]


def _chiffres(niveau: str, maximum: int) -> int:
    """Le nombre de chiffres des nombres tirés : 2 au CP, 3 au CE1, 4 au CE2 (moins, si la limite le demande)."""
    return min({"CP": 2, "CE1": 3, "CE2": 4}[niveau], len(str(maximum - 1)))


def _tirer(rng: random.Random, chiffres: int, maximum: int, distincts: bool = False, sans_zero: bool = False) -> int:
    """Un nombre de `chiffres` chiffres, au plus `maximum` ; chiffres tous différents, ou sans zéro, si demandé."""
    bas, haut = 10 ** (chiffres - 1) if chiffres > 1 else 1, min(10 ** chiffres - 1, maximum)
    if haut < bas:  # « jusqu'à 20 » au CE2 : un nombre de deux chiffres au plus 0 (la liste des notions du lot A1)
        raise Retirer("aucun nombre de ce nombre de chiffres sous le maximum")
    for _ in range(100):
        n = rng.randint(bas, haut)
        texte = str(n)
        if distincts and len(set(texte)) != len(texte):
            continue
        if sans_zero and "0" in texte:
            continue
        return n
    raise Retirer("pas de nombre qui convienne")


def _pluriel(nombre: int, mot: str) -> str:
    return f"{nombre} {mot}{'s' if nombre > 1 else ''}"


# --- les genres ----------------------------------------------------------------------------------------------------

def chiffre(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Dans 347, quel est le chiffre des dizaines ? » (4) ; « Dans 347, que vaut le chiffre 4 ? » (40)."""
    maximum = _plus_grand(niveau, criteres)
    k = _chiffres(niveau, maximum)
    if k < 2:
        raise Retirer("un seul chiffre")
    n = _tirer(rng, k, maximum, distincts=True, sans_zero=True)
    texte = str(n)
    pos = rng.randrange(1, k) if rng.random() < 0.5 else rng.randrange(k)  # du chiffre des unités (0) aux milliers
    d = int(texte[k - 1 - pos])
    autres = [c for c in texte if c != str(d)]
    decrit = ", ".join(f"{texte[i]} est le chiffre des {POSITIONS[k - 1 - i]}" for i in range(k))
    if pos >= 1 and rng.random() < 0.5:  # la valeur du chiffre
        valeur = d * 10 ** pos
        return Squelette(
            genre=f"{NOM}.chiffre", enonce=f"Dans {ecrire(n)}, que vaut le chiffre {d} ?", reponse=ecrire(valeur),
            distracteurs=distracteurs(ecrire(valeur), [str(d), ecrire(d * 10 ** (pos + 1)), ecrire(d * 10 ** (pos - 1)),
                                                       ecrire(n // 10 ** pos), ecrire(n)]),
            explication=f"Dans {ecrire(n)}, {d} est le chiffre des {POSITIONS[pos]} : il vaut "
                        f"{_pluriel(d, UNITE[pos])}, c'est-à-dire {ecrire(valeur)}.",
            cle=("valeur", n, pos))
    # le chiffre : les autres chiffres du nombre, le chiffre pris pour sa valeur, le nombre de dizaines (ou centaines) ;
    # le chiffre des unités pris pour celui des dizaines (7 → 70), le nombre aux chiffres inversés
    candidats = autres + ([ecrire(d * 10 ** pos)] if pos else []) + ([ecrire(n // 10 ** pos)] if pos else []) + \
        ([ecrire(d * 10), texte[::-1]] if not pos else []) + [ecrire(n)]
    return Squelette(
        genre=f"{NOM}.chiffre", enonce=f"Dans {ecrire(n)}, quel est le chiffre des {POSITIONS[pos]} ?", reponse=str(d),
        distracteurs=distracteurs(str(d), candidats),
        explication=f"Dans {ecrire(n)}, {decrit} : le chiffre des {POSITIONS[pos]} est {d}.",
        cle=("chiffre", n, pos))


def decomposition(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« 3 dizaines et 5 unités, quel nombre est-ce ? » (35) ; au CE1 et au CE2, aussi « Combien de dizaines y a-t-il
    dans 470 ? » (47 : la relation entre les unités de numération)."""
    maximum = _plus_grand(niveau, criteres)
    k = _chiffres(niveau, maximum)
    if k < 2:
        raise Retirer("un seul chiffre")
    if niveau != "CP" and k >= 3 and rng.random() < 0.35:  # le nombre de dizaines ou de centaines
        pos = rng.randrange(1, k - 1)
        n = _tirer(rng, k, maximum) // 10 ** pos * 10 ** pos  # un nombre rond : 470, 3 600
        if n == 0:
            raise Retirer("zéro")
        nombre = n // 10 ** pos
        chiffre_de = int(str(n)[len(str(n)) - 1 - pos])
        return Squelette(
            genre=f"{NOM}.decomposition", enonce=f"Combien de {POSITIONS[pos]} y a-t-il dans {ecrire(n)} ?",
            reponse=ecrire(nombre),
            distracteurs=distracteurs(ecrire(nombre), [str(chiffre_de), ecrire(n), ecrire(nombre * 10),
                                                       ecrire(nombre // 10), ecrire(nombre + 1)]),
            explication=f"1 {UNITE[pos]}, c'est {ecrire(10 ** pos)} : dans {ecrire(n)}, il y a {ecrire(n)} ÷ "
                        f"{ecrire(10 ** pos)} = {ecrire(nombre)} {POSITIONS[pos]}.",
            cle=("combien", n, pos))
    n = _tirer(rng, k, maximum)
    parts = [(int(c), k - 1 - i) for i, c in enumerate(str(n)) if c != "0"]
    if len(parts) < 2:
        raise Retirer("une seule partie")
    rng.shuffle(parts) if niveau != "CP" and rng.random() < 0.3 else None  # au CE1 et au CE2, parfois dans le désordre
    morceaux = [_pluriel(c, UNITE[p]) for c, p in parts]
    enonce_parts = ", ".join(morceaux[:-1]) + " et " + morceaux[-1]
    chiffres_dans_l_ordre = "".join(str(c) for c, _ in parts)
    bout_a_bout = "".join(str(c * 10 ** p) for c, p in parts)  # 300 et 47 → 30047 ; 30 et 5 → 305
    candidats = [chiffres_dans_l_ordre, chiffres_dans_l_ordre[::-1], bout_a_bout, str(sum(c for c, _ in parts)),
                 str(n + 10), str(n - 10), str(n + 1)]
    candidats = [ecrire(int(c)) for c in candidats if c.isdigit() and int(c) <= 10 * MAXIMUM[niveau]]
    calcul = " + ".join(ecrire(c * 10 ** p) for c, p in parts)
    return Squelette(
        genre=f"{NOM}.decomposition", enonce=f"{enonce_parts[0].upper()}{enonce_parts[1:]} : quel nombre est-ce ?",
        reponse=ecrire(n), distracteurs=distracteurs(ecrire(n), candidats),
        explication=f"{calcul} = {ecrire(n)}.", cle=("parts", n, tuple(parts)))


def _melange_de(rng: random.Random, n: int) -> list[int]:
    """Des nombres faits des mêmes chiffres que n (2 391 : 2 319, 2 931…), ou à une dizaine près."""
    texte, vus = str(n), set()
    for _ in range(30):
        l = list(texte)
        i, j = rng.sample(range(len(l)), 2)
        l[i], l[j] = l[j], l[i]
        if l[0] != "0" and (m := int("".join(l))) != n:
            vus.add(m)
    return sorted(vus) + [n + 10, n - 10, n + 100, n - 1]


def comparer(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Quel est le plus grand nombre ? » parmi des nombres faits des mêmes chiffres ; « Quelle écriture est juste ? »
    (49 < 53, 49 > 53…)."""
    maximum = _plus_grand(niveau, criteres)
    k = _chiffres(niveau, maximum)
    if k < 2:
        raise Retirer("un seul chiffre")
    if rng.random() < 0.5:
        a = _tirer(rng, k, maximum)
        b = rng.choice([m for m in _melange_de(rng, a) if 0 < m <= maximum and m != a] or [a + 1])
        if not 0 < b <= maximum or a == b:
            raise Retirer("comparaison impossible")
        petit, grand = min(a, b), max(a, b)
        juste = f"{ecrire(petit)} < {ecrire(grand)}" if rng.random() < 0.5 else f"{ecrire(grand)} > {ecrire(petit)}"
        fausses = [f"{ecrire(petit)} > {ecrire(grand)}", f"{ecrire(grand)} < {ecrire(petit)}", f"{ecrire(petit)} = {ecrire(grand)}"]
        return Squelette(
            genre=f"{NOM}.comparer", enonce=f"Compare {ecrire(a)} et {ecrire(b)} : quelle écriture est juste ?", reponse=juste,
            distracteurs=distracteurs(juste, fausses),
            explication=f"{ecrire(petit)} est plus petit que {ecrire(grand)} : on écrit {juste}.",
            cle=("ecriture", petit, grand))
    n = _tirer(rng, k, maximum, distincts=True, sans_zero=True)
    voisins = [m for m in _melange_de(rng, n) if 0 < m <= maximum]
    rng.shuffle(voisins)
    groupe = [n, *voisins[:3]]
    if len(set(groupe)) < 4:
        raise Retirer("pas assez de nombres")
    plus = rng.random() < 0.5
    juste = max(groupe) if plus else min(groupe)
    autres = [m for m in groupe if m != juste]
    mot = "grand" if plus else "petit"
    rng.shuffle(groupe)
    cites = ", ".join(ecrire(x) for x in groupe[:-1]) + f" ou {ecrire(groupe[-1])}"
    return Squelette(
        genre=f"{NOM}.comparer", enonce=f"Quel est le plus {mot} : {cites} ?", reponse=ecrire(juste),
        distracteurs=distracteurs(ecrire(juste), [ecrire(m) for m in autres]),
        explication=f"On compare les nombres chiffre par chiffre, en partant de la gauche : le plus {mot} est "
                    f"{ecrire(juste)}.",
        cle=("extreme", tuple(sorted(groupe)), plus))


def ranger(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Quelle liste est rangée dans l'ordre croissant ? » (du plus petit au plus grand), ou décroissant."""
    maximum = _plus_grand(niveau, criteres)
    k = _chiffres(niveau, maximum)
    if k < 2:
        raise Retirer("un seul chiffre")
    taille = 3 if niveau == "CP" else 4
    n = _tirer(rng, k, maximum, distincts=True, sans_zero=True)
    voisins = [m for m in _melange_de(rng, n) if 0 < m <= maximum]
    rng.shuffle(voisins)
    nombres = list(dict.fromkeys([n, *voisins]))[:taille]
    if len(nombres) < taille:
        raise Retirer("pas assez de nombres")
    croissant = rng.random() < 0.5
    juste = sorted(nombres, reverse=not croissant)
    inverse = juste[::-1]
    echanges = []
    for i in range(taille - 1):  # deux voisins échangés : l'erreur d'une seule comparaison
        l = juste[:]
        l[i], l[i + 1] = l[i + 1], l[i]
        echanges.append(l)
    liste = lambda l: ", ".join(ecrire(m) for m in l)  # noqa: E731
    sens = "croissant" if croissant else "décroissant"
    explication = (f"Dans l'ordre {sens}, du plus {'petit' if croissant else 'grand'} au plus "
                   f"{'grand' if croissant else 'petit'} : {liste(juste)}.")
    melanges = nombres[:]
    rng.shuffle(melanges)
    cites = ", ".join(ecrire(x) for x in melanges[:-1]) + f" et {ecrire(melanges[-1])}"
    return Squelette(
        genre=f"{NOM}.ranger", enonce=f"Range {cites} dans l'ordre {sens}.", reponse=liste(juste),
        distracteurs=distracteurs(liste(juste), [liste(inverse), *(liste(l) for l in echanges)]),
        explication=explication, cle=("ranger", tuple(sorted(nombres)), croissant))


def encadrer(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Quel nombre est entre 47 et 52 ? » ; « Encadre 347 entre deux dizaines qui se suivent. » (340 et 350)."""
    maximum = _plus_grand(niveau, criteres)
    k = _chiffres(niveau, maximum)
    if k < 2:
        raise Retirer("un seul chiffre")
    if rng.random() < 0.5:  # intercaler
        ecart = {"CP": 6, "CE1": 10, "CE2": 20}[niveau]
        a = _tirer(rng, k, maximum - ecart)
        b = a + rng.randint(3, ecart)
        x = rng.randint(a + 1, b - 1)
        dehors = [b + 1, a - 1, b + rng.randint(2, 5), a - rng.randint(2, 5), int(str(x)[::-1])]
        dehors = [m for m in dehors if 0 < m <= maximum and not a <= m <= b]
        return Squelette(
            genre=f"{NOM}.encadrer", enonce=f"Quel nombre est entre {ecrire(a)} et {ecrire(b)} ?", reponse=ecrire(x),
            distracteurs=distracteurs(ecrire(x), [ecrire(m) for m in dehors]),
            explication=f"{ecrire(a)} < {ecrire(x)} < {ecrire(b)} : {ecrire(x)} est entre {ecrire(a)} et {ecrire(b)}.",
            cle=("entre", a, b))  # le même énoncé : la même question, quel que soit le nombre retenu
    pos = 1 if k == 2 else rng.randrange(1, k)  # la dizaine, la centaine, le millier
    pas = 10 ** pos
    n = _tirer(rng, k, maximum - pas)
    if n % pas == 0:
        raise Retirer("déjà un nombre rond")
    bas = n // pas * pas
    paire = lambda d: f"{ecrire(d)} et {ecrire(d + pas)}"  # noqa: E731
    candidats = [paire(bas + pas), paire(bas - pas)] + ([paire(n // (pas // 10) * (pas // 10))] if pos > 1 else []) + \
                [paire(bas + 2 * pas)]
    candidats = [c for c in candidats if not c.startswith("-")]
    return Squelette(
        genre=f"{NOM}.encadrer", enonce=f"Encadre {ecrire(n)} entre deux {POSITIONS[pos]} qui se suivent.",
        reponse=paire(bas), distracteurs=distracteurs(paire(bas), candidats),
        explication=f"{ecrire(bas)} < {ecrire(n)} < {ecrire(bas + pas)} : {ecrire(n)} est entre {paire(bas)}.",
        cle=("encadrer", n, pos))


def suite(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Quel nombre vient juste après 399 ? » ; « juste avant 300 » ; « Compte de 10 en 10 : 70, 80, 90… »."""
    maximum = _plus_grand(niveau, criteres)
    k = _chiffres(niveau, maximum)
    forme = rng.choice(("apres", "avant", "compter"))
    if forme == "compter":
        pas = rng.choice({"CP": (2, 10), "CE1": (10, 100), "CE2": (10, 100, 1000)}[niveau])
        depart = rng.randint(0, max(0, (maximum - 4 * pas) // pas)) * pas + (rng.randint(1, 9) if pas >= 10 and rng.random() < 0.3 else 0)
        termes = [depart + i * pas for i in range(3)]
        suivant = depart + 3 * pas
        if suivant > maximum or termes[0] <= 0:
            raise Retirer("hors du champ")
        texte = ", ".join(ecrire(t) for t in termes)
        return Squelette(
            genre=f"{NOM}.suite", enonce=f"Compte de {ecrire(pas)} en {ecrire(pas)} : {texte}… Quel nombre vient ensuite ?",
            reponse=ecrire(suivant),
            distracteurs=distracteurs(ecrire(suivant), [ecrire(termes[-1] + 1), ecrire(suivant + pas), ecrire(suivant + 1),
                                                        ecrire(termes[-1] + 10), ecrire(suivant - 1)]),
            explication=f"On ajoute {ecrire(pas)} à chaque fois : {ecrire(termes[-1])} + {ecrire(pas)} = {ecrire(suivant)}.",
            cle=("compter", depart, pas))
    # un passage de dizaine, de centaine ou de millier, le plus souvent : 39 → 40, 399 → 400, 300 → 299
    n = _tirer(rng, k, maximum - 1)
    # un nombre d'un chiffre n'a pas de passage de dizaine (randrange(1, 1) : la liste des notions du lot A1 l'a montré)
    if rng.random() < 0.7 and k > 1:
        pas = 10 ** rng.randrange(1, k)
        n = n // pas * pas + (pas - 1 if forme == "apres" else 0)
        if not 1 < n < maximum:
            raise Retirer("hors du champ")
    juste = n + 1 if forme == "apres" else n - 1
    if juste <= 0:
        raise Retirer("zéro")
    if forme == "apres":
        candidats = [n - 1, n + 10, juste + 1, n + 11, juste - 10 if juste > 10 else juste + 100]
        enonce, lien = f"Quel nombre vient juste après {ecrire(n)} ?", f"{ecrire(n)} + 1 = {ecrire(juste)}"
    else:
        candidats = [n + 1, n - 10, juste - 1, juste - 9, juste + 10]
        enonce, lien = f"Quel nombre vient juste avant {ecrire(n)} ?", f"{ecrire(n)} − 1 = {ecrire(juste)}"
    return Squelette(
        genre=f"{NOM}.suite", enonce=enonce, reponse=ecrire(juste),
        distracteurs=distracteurs(ecrire(juste), [ecrire(m) for m in candidats if 0 < m]),
        explication=f"{lien}.", cle=(forme, n))


def _voisins_en_lettres(n: int, plafond: int) -> list[int]:
    """Des nombres proches à l'écrit : les chiffres inversés, une dizaine d'écart, les soixante et quatre-vingt voisins."""
    texte = str(n)
    candidats = [int(texte[::-1])] if len(texte) > 1 and texte[-1] != "0" else []
    candidats += [n + 10, n - 10, n + 1, n - 1, n + 100, n - 100]
    if 70 <= n % 100 <= 79 or 90 <= n % 100 <= 99:  # 74 et 64 ; 92 et 82
        candidats.insert(0, n - 10)
    return [m for m in dict.fromkeys(candidats) if 0 < m <= plafond and m != n]


def lettres(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Comment s'écrit 31 en lettres ? » (trente-et-un) ; « Écris en chiffres : soixante-quatorze. » (74)."""
    plafond = min(EN_LETTRES_MAX[niveau], _plus_grand(niveau, criteres))
    bas = {"CP": 11, "CE1": 21, "CE2": 101}[niveau]
    if plafond <= bas:
        raise Retirer("champ trop petit")
    # les nombres les plus difficiles à écrire, plus souvent : de 17 à 19, de 70 à 99, les centaines, les milliers
    n = rng.randint(bas, plafond)
    if rng.random() < 0.4 and plafond >= 70:
        n = rng.randint(70, 99) + (rng.randint(1, plafond // 100) * 100 if plafond >= 200 and rng.random() < 0.5 else 0)
        n = min(n, plafond)
    mots = en_lettres(n)
    if rng.random() < 0.5:
        voisins = _voisins_en_lettres(n, plafond)
        return Squelette(
            genre=f"{NOM}.lettres", enonce=f"Comment s'écrit {ecrire(n)} en lettres ?", reponse=mots,
            distracteurs=distracteurs(mots, [en_lettres(m) for m in voisins]),
            explication=f"{ecrire(n)} s'écrit {mots}.", cle=("en lettres", n))
    # écrire en chiffres : les nombres écrits bout à bout (« soixante-quatorze » : 6014), les chiffres inversés
    centaines, petit = divmod(n, 100)
    bouts = []  # seulement les erreurs d'élève : 74 → 6014, 92 → 8012 ; 347 → 30047
    if n < 100 and 70 <= petit <= 79:
        bouts.append(f"60{petit - 60}")
    if n < 100 and 90 <= petit <= 99:
        bouts.append(f"80{petit - 80}")
    if 100 <= n < 1000 and petit:
        bouts.append(f"{centaines}00{petit}")
    candidats = [int(b) for b in bouts] + _voisins_en_lettres(n, 10 * plafond)
    return Squelette(
        genre=f"{NOM}.lettres", enonce=f"Écris en chiffres : {mots}.", reponse=ecrire(n),
        distracteurs=distracteurs(ecrire(n), [ecrire(m) for m in candidats if m != n]),
        explication=f"{mots[0].upper()}{mots[1:]}, c'est {ecrire(n)}.", cle=("en chiffres", n))


def parite(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Quel nombre est pair ? » (un seul parmi quatre) ; ou impair."""
    maximum = _plus_grand(niveau, criteres)
    k = _chiffres(niveau, maximum)
    pair = rng.random() < 0.5
    nombres = set()
    for _ in range(200):  # « jusqu'à 10 » au CE1 : un seul nombre de deux chiffres (10), la boucle ne finissait pas
        if len(nombres) == 4:
            break
        nombres.add(_tirer(rng, max(k, 2), maximum))
    else:
        raise Retirer("pas quatre nombres différents dans le champ")
    nombres = list(nombres)
    juste = nombres[0]
    if (juste % 2 == 0) != pair:
        juste += 1
    autres = []
    for m in nombres[1:]:
        if (m % 2 == 0) == pair:
            m += 1
        if 0 < m <= maximum + 1 and m != juste:
            autres.append(m)
    if juste > maximum:
        raise Retirer("hors du champ")
    mot = "pair" if pair else "impair"
    unites = "0, 2, 4, 6 ou 8" if pair else "1, 3, 5, 7 ou 9"
    fausses = distracteurs(ecrire(juste), [ecrire(m) for m in autres if m <= maximum])
    cites = [ecrire(juste), *fausses]
    rng.shuffle(cites)
    return Squelette(
        genre=f"{NOM}.parite", enonce=f"Quel nombre est {mot} : {', '.join(cites[:-1])} ou {cites[-1]} ?",
        reponse=ecrire(juste), distracteurs=fausses,
        explication=f"Un nombre {mot} a pour chiffre des unités {unites} : {ecrire(juste)} est {mot}.",
        cle=("parite", tuple(sorted(cites)), pair))


def rang(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Dans la suite 2, 6, 10, 14, 18, 22, quel est le quatrième nombre ? » ; « Je suis troisième dans la file.
    Combien de personnes devant moi ? » ; « Dans la suite A, B, C, A, B, C…, quelle est la dix-neuvième lettre ? »."""
    forme = rng.choice(("suite", "file", "motif"))
    if forme == "suite":
        pas, depart = rng.choice((2, 3, 4, 5, 10)), rng.randint(1, 20)  # pas de 1 : le rang serait la réponse
        termes = [depart + i * pas for i in range(6)]
        if termes[-1] > _plus_grand(niveau, criteres):
            raise Retirer("hors du champ")
        r = rng.randint(2, 6)
        juste = termes[r - 1]
        candidats = [termes[r - 2], termes[r] if r < 6 else termes[r - 3], r, juste + pas, juste + 1, termes[0]]
        return Squelette(
            genre=f"{NOM}.rang",
            enonce=f"Dans la suite {', '.join(map(str, termes))}, quel est le {ORDINAUX[r - 1]} nombre ?",
            reponse=str(juste), distracteurs=distracteurs(str(juste), [str(c) for c in candidats]),
            explication=f"On compte depuis le premier nombre, {termes[0]} : le {ORDINAUX[r - 1]} est {juste}.",
            cle=("suite", depart, pas, r))
    if forme == "file":
        r = rng.randint(2, 10)
        devant = r - 1
        return Squelette(
            genre=f"{NOM}.rang", enonce=f"Je suis {ORDINAUX[r - 1]} dans la file. Combien de personnes devant moi ?",
            reponse=str(devant), distracteurs=distracteurs(str(devant), [str(r), str(r + 1), str(r - 2) if r > 2 else "11"]),
            explication=f"Le {ORDINAUX[r - 1]} a devant lui toutes les personnes qui le précèdent : {r} − 1 = {devant}.",
            cle=("file", r))
    motif = rng.choice(("ABC", "ABCD", "AB"))
    r = rng.randint(len(motif) + 2, 20)
    juste = motif[(r - 1) % len(motif)]
    lettres_ = list(dict.fromkeys(motif + "CDE"))[:4]  # toujours quatre lettres : celles du motif, puis C, D
    repete = ", ".join(motif * 2)
    return Squelette(
        genre=f"{NOM}.rang",
        enonce=f"Dans la suite {repete}…, quelle est la {ORDINAUX[r - 1].replace('premier', 'première')} lettre ?",
        reponse=juste, distracteurs=distracteurs(juste, [l for l in lettres_ if l != juste]),
        explication=f"La suite répète {', '.join(motif)} : tous les {len(motif)} rangs, elle recommence. "
                    f"La {ORDINAUX[r - 1]} lettre est {juste}.",
        cle=("motif", motif, r))


# --- les figures dessinées par le programme (étape 5.7) --------------------------------------------------------------

PAS = {"CP": (1,), "CE1": (1, 10, 100), "CE2": (1, 10, 100, 1000)}  # « de un en un, de dix en dix… » (le programme)


def droite(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Quel nombre la flèche montre-t-elle ? » sous une demi-droite graduée : deux graduations sont nommées (au CP,
    deux voisines ; ensuite, à 1, 2 ou 5 graduations d'écart : le pas se déduit). Les erreurs d'élève : les graduations
    comptées de un en un quel que soit le pas, une graduation de trop ou de moins, le début oublié."""
    plafond = _plus_grand(niveau, criteres)  # « les nombres jusqu'à 50 »
    pas = rng.choice(PAS[niveau])
    n = rng.randint(8, 10)
    if n * pas > plafond:
        raise Retirer("hors du champ")
    debut = rng.randint(0, (plafond - n * pas) // pas) * pas
    i = rng.randint(0, n - 2)
    j = i + 1 if niveau == "CP" else min(n, i + rng.choice((1, 2, 5)))
    fleche = rng.choice([k for k in range(n + 1) if k not in (i, j)])
    juste = debut + fleche * pas
    erreurs = [debut + fleche, juste + pas, juste - pas, fleche * pas, juste + 10 * pas, juste + 2 * pas]
    if pas > 1:  # les graduations lues de un en un à partir de la graduation nommée la plus proche
        proche = i if abs(fleche - i) <= abs(fleche - j) else j
        erreurs.insert(0, debut + proche * pas + (fleche - proche))
    return Squelette(
        genre=f"{NOM}.droite", enonce="Quel nombre la flèche montre-t-elle ?", reponse=ecrire(juste),
        distracteurs=distracteurs(ecrire(juste), [ecrire(e) for e in erreurs if 0 <= e <= plafond and e != juste]),
        explication=f"De {ecrire(debut + i * pas)} à {ecrire(debut + j * pas)}, il y a {j - i} graduation{'s' if j - i > 1 else ''} : "
                    f"on avance de {ecrire(pas)} à chaque graduation. La flèche montre {ecrire(juste)}.",
        cle=("droite", debut, pas, fleche),
        figure={"genre": "droite", "debut": debut, "pas": pas, "graduations": n, "etiquettes": [i, j], "fleche": fleche})


def base_dix(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Quel nombre est représenté ? » sous des plaques de cent, des barres de dix et des petits cubes (au CP, des
    barres et des cubes, avec le rappel « une barre, c'est 10 cubes »). Les erreurs d'élève : chaque pièce comptée pour
    un, les dizaines et les unités inversées, les plaques comptées comme des barres."""
    plafond = _plus_grand(niveau, criteres)  # « les nombres jusqu'à 50 »
    c = 0 if niveau == "CP" or plafond < 100 else rng.randint(1, min(9, plafond // 100))
    d, u = rng.randint(1, 9), rng.randint(0, 9)
    if d == u:
        raise Retirer("dizaines et unités égales : l'inversion ne se voit pas")
    juste = 100 * c + 10 * d + u
    if juste > plafond:
        raise Retirer("au-delà de la limite demandée")
    erreurs = [c + d + u, 100 * c + 10 * u + d, 10 * (c + d) + u, juste + 10, juste - 10, juste + 1, juste - 1, juste + 100]
    enonce = "Une barre, c'est 10 cubes. Quel nombre est représenté ?" if niveau == "CP" else "Quel nombre est représenté ?"
    morceaux = (([f"{c} plaque{'s' if c > 1 else ''} de 100"] if c else []) + [f"{d} barre{'s' if d > 1 else ''} de 10"]
                + ([f"{u} cube{'s' if u > 1 else ''}"] if u else []))
    valeurs = [x for x in (100 * c, 10 * d, u) if x]
    return Squelette(
        genre=f"{NOM}.base_dix", enonce=enonce, reponse=ecrire(juste),
        distracteurs=distracteurs(ecrire(juste), [ecrire(e) for e in erreurs if 0 < e <= plafond and e != juste]),
        explication=(f"{', '.join(morceaux[:-1])} et {morceaux[-1]}" if len(morceaux) > 1 else morceaux[0])
                    + (f" : {' + '.join(str(x) for x in valeurs)} = {ecrire(juste)}." if len(valeurs) > 1
                       else f" : {ecrire(juste)}."),
        cle=("base_dix", c, d, u), figure={"genre": "base_dix", "centaines": c, "dizaines": d, "unites": u})


GENRES = (chiffre, decomposition, comparer, ranger, encadrer, suite, lettres, parite, rang, droite, base_dix)
CLASSES_DU_GENRE = {"chiffre": CYCLE_2, "decomposition": CYCLE_2, "comparer": CYCLE_2, "ranger": CYCLE_2,
                    "encadrer": CYCLE_2, "suite": CYCLE_2, "lettres": CYCLE_2, "parite": ("CE1", "CE2"),
                    "rang": ("CP", "CE1"), "droite": CYCLE_2, "base_dix": CYCLE_2}
# les objectifs du programme (maths-cp.yaml…) que chaque genre travaille
_E = "maths.{}.nombres-entiers.{:02d}"
ATTENDUS = {
    "chiffre": {"CP": (_E.format("cp", 5),), "CE1": (_E.format("ce1", 6),), "CE2": (_E.format("ce2", 6),)},
    "decomposition": {"CP": (_E.format("cp", 4),), "CE1": (_E.format("ce1", 3), _E.format("ce1", 5)),
                      "CE2": (_E.format("ce2", 3), _E.format("ce2", 5))},
    "comparer": {"CP": (_E.format("cp", 6),), "CE1": (_E.format("ce1", 7), _E.format("ce1", 9)),
                 "CE2": (_E.format("ce2", 7), _E.format("ce2", 9))},
    "ranger": {"CP": (_E.format("cp", 7),), "CE1": (_E.format("ce1", 8),), "CE2": (_E.format("ce2", 8),)},
    "encadrer": {"CP": (_E.format("cp", 6),), "CE1": (_E.format("ce1", 7), _E.format("ce1", 9)),
                 "CE2": (_E.format("ce2", 7), _E.format("ce2", 9))},
    "suite": {"CP": (_E.format("cp", 3),), "CE1": (_E.format("ce1", 4),), "CE2": (_E.format("ce2", 4),)},
    "lettres": {"CP": (_E.format("cp", 3), _E.format("cp", 4)), "CE1": (_E.format("ce1", 4), _E.format("ce1", 5)),
                "CE2": (_E.format("ce2", 4), _E.format("ce2", 5))},
    "parite": {"CE1": ("maths.ce1.operations.04",)},
    "rang": {"CP": tuple(_E.format("cp", i) for i in (9, 10, 11, 12, 13)),
             "CE1": tuple(_E.format("ce1", i) for i in (11, 12, 13, 14, 15))},
    "droite": {"CP": (_E.format("cp", 8),), "CE1": (_E.format("ce1", 10),), "CE2": (_E.format("ce2", 10),)},
    "base_dix": {"CP": (_E.format("cp", 1), _E.format("cp", 4)), "CE1": (_E.format("ce1", 1), _E.format("ce1", 3)),
                 "CE2": (_E.format("ce2", 1), _E.format("ce2", 5))},
}
