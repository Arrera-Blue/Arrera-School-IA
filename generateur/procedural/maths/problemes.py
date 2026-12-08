"""Les problèmes, du CP au CE2 (lot 5, étape 5.5 : docs/Generateur-Procedural/lot-5-maths-cycle-2.md §9.6) : les
structures que le programme répertorie, classe par classe, avec ses exemples pour modèles.

- les problèmes additifs en une étape de type parties-tout (« Anna avait 43 cerises. Elle en a mangé 18. ») ;
- de comparaison, au CE1 et au CE2 (« Léo a 188 billes. Lucie en a 75 de plus que Léo. ») ;
- en deux étapes (au CP, jusqu'à 30 : « Il y avait 29 enfants dans un bus… ») ;
- multiplicatifs (au CP, jusqu'à 30 : « 3 paquets de biscuits, 7 dans chaque paquet ») ; au CE1 et au CE2, le partage
  équitable, la valeur d'une part ou le nombre de parts, avec ou sans reste (« 75 œufs par boites de 6 ») ;
- mixtes, au CE1 et au CE2 (« Abi achète 7 litres d'huile à 2 € le litre. Elle donne 20 €. ») ;
- au CE2, la comparaison multiplicative (« fois plus », « fois moins »), le produit cartésien (« trois pantalons et sept
  teeshirts »), les problèmes de durées (« partie à 8 h 30, rentrée à 12 h 30 »).

Des énoncés-gabarits ; les prénoms, les objets et les prix viennent de trois tables relues (décision 4 : le modèle
n'écrit rien), tirées des exemples du programme : donnees/maths/prenoms.yaml, objets.yaml, achats.yaml. Les ensembles du
produit cartésien (pantalons, teeshirts, chapeaux) sont ceux des exemples du programme. Orthographe du programme
(« coute », « boite », « portemonnaie », « teeshirt » ; décision 3).

Les mauvaises réponses sont des erreurs d'élève : l'opération inverse (« de plus » lu comme « on ajoute »), une étape
oubliée, « fois plus » confondu avec « de plus », le reste oublié (ou compté de trop) dans un partage.

N4 relit chaque gabarit (validation/n4_problemes.py) : il retrouve l'opération à partir des mots de l'énoncé (« en
reçoit », « de plus que », « fois moins », « entièrement ») et refait le calcul (décision 7).
"""

import random

from generateur.procedural import Precision, Retirer, Squelette, distracteurs, tables
from generateur.procedural.maths import CYCLE_2
from generateur.procedural.maths.grandeurs import duree, euros, heure, sans_recoupement
from generateur.procedural.maths.numeration import ecrire

NOM, TITRE, NOTION, NIVEAU = "problemes", "Résoudre des problèmes", "les problèmes", "CE1"
MATIERE, NIVEAUX = "maths", CYCLE_2
TABLES = ("prenoms", "objets", "achats")
MOTS_CLES = ("probleme", "parties-tout", "parties tout", "fois plus", "fois moins", "produit cartesien",
             "produits cartesiens")
# ce qui relève d'un autre générateur, ou que celui-ci ne fait pas (les fractions, les données d'un tableau)
EXCLUS = ("fraction", "tableau", "diagramme", "donnees", "geometr", "figure", "solide", "perimetre")
MAXIMUM = {"CP": 100, "CE1": 1000, "CE2": 10000}
PETIT = 30  # au CP, les problèmes en deux étapes et les problèmes multiplicatifs : jusqu'à 30 (le programme)
VOYELLES = "aàâeéèêiîoôuûœAÀÂEÉÈÊIÎOÔUÛŒ"
ENSEMBLES = (("pantalons", "pantalon"), ("teeshirts", "teeshirt"), ("chapeaux", "chapeau"))
BILLETS = (500, 1000, 2000, 5000, 10000)

PRECISIONS = (
    # l'argent : un critère de tous les genres ; ceux qui n'ont pas de problème d'achat se retirent
    Precision(r"monnaie|\beuros?\b|\bprix\b|achats?|acheter|depens|\brendre\b", "les achats", (),
              (("contexte", ("argent",)),)),
    Precision(r"parties?[- ]tout|transformation", "les parties et le tout", ("parties_tout",)),
    Precision(r"additifs?", "les problèmes additifs", ("parties_tout", "comparaison", "deux_etapes")),
    Precision(r"comparaison(?! multiplicative)|de plus que|de moins que", "la comparaison", ("comparaison",)),
    Precision(r"(?:deux|trois|plusieurs) etapes", "plusieurs étapes", ("deux_etapes", "mixte")),
    Precision(r"multiplicatifs?\b|multiplication|partages?\b|partager|division", "les problèmes multiplicatifs",
              ("multiplicatif",)),
    Precision(r"mixtes?", "les problèmes mixtes", ("mixte",)),
    Precision(r"comparaison multiplicative|fois plus|fois moins", "fois plus, fois moins", ("fois_plus",)),
    Precision(r"cartesiens?|combinaisons?|\bfacons\b", "le produit cartésien", ("cartesien",)),
    Precision(r"\bdurees?\b|\bheures?\b|horaires?", "les durées", ("durees",)),
)


# --- les mots ---------------------------------------------------------------------------------------------------------

def de(mot: str) -> str:
    """« de billes », « d'images »."""
    return f"d'{mot}" if mot[0] in VOYELLES else f"de {mot}"


def que(nom: str) -> str:
    """« que Léa », « qu'Anna »."""
    return f"qu'{nom}" if nom[0] in VOYELLES else f"que {nom}"


def un(article: dict) -> str:
    return "une" if article["genre"] == "f" else "un"


def _personnes(rng: random.Random, nombre: int) -> list[dict]:
    return rng.sample(list(tables.charger(MATIERE, "prenoms").lignes), nombre)


def _objet(rng: random.Random) -> dict:
    return rng.choice(tables.charger(MATIERE, "objets").lignes)


def _articles(entiers: bool = False) -> list[dict]:
    """Les articles ; `entiers` : un prix en euros entiers (les multiplications, le CP)."""
    return [a for a in tables.charger(MATIERE, "achats").lignes if not entiers or a["prix"] % 100 == 0]


def _paire(rng: random.Random, entiers: bool = False) -> tuple[dict, dict]:
    """Deux articles du même rayon (la tarte et le gâteau ; le cahier et le protège-cahier)."""
    rayon = rng.choice(("ecole", "boulangerie"))
    articles = [a for a in _articles(entiers) if a["rayon"] == rayon]
    if len(articles) < 2:
        raise Retirer("pas deux articles dans ce rayon")
    return tuple(rng.sample(articles, 2))


def ils(*personnes: dict) -> str:
    return "elles" if all(p["pronom"] == "elle" for p in personnes) else "ils"


def _retirer(objet: dict, rng: random.Random) -> tuple[str, str]:
    """« mange » (ce qui se mange, le plus souvent) ou « donne », et leur participe."""
    return ("mange", "mangé") if objet["mange"] == "oui" and rng.random() < 0.6 else ("donne", "donné")


def _argent(criteres: dict | None) -> bool:
    return "argent" in (criteres or {}).get("contexte", ())


def _sans_argent(criteres: dict | None) -> None:
    if _argent(criteres):
        raise Retirer("pas de problème d'achat dans ce genre")


def _depart(rng: random.Random, niveau: str, plafond: int) -> int:
    """Une quantité de départ, à la mesure de la classe et de l'objet (au CE2, des nombres au-delà de 1 000 pour ce qui
    se compte par milliers : le programme)."""
    bas = min({"CP": 12, "CE1": 30, "CE2": 150}[niveau], plafond // 3)
    return rng.randint(bas, max(bas, plafond - plafond // 20))


def _plafond(niveau: str, objet: dict, petit: bool = False) -> int:
    """Le champ de la classe (au CP, 30 pour deux étapes et le multiplicatif), et le maximum plausible de l'objet."""
    return min(PETIT if petit and niveau == "CP" else MAXIMUM[niveau], objet["maximum"])


def _scinder(rng: random.Random, total: int) -> tuple[int, int]:
    """Deux parties d'un tout, ni trop petites ni égales."""
    marge = max(2, total // 10)
    if total - 2 * marge < 1:
        raise Retirer("tout trop petit")
    b = rng.randint(marge, total - marge)
    if b * 2 == total:
        raise Retirer("parties égales")
    return total - b, b


def _squelette(genre: str, enonce: str, juste: int, erreurs: list[int], plafond: int, explication: str, cle: tuple,
               argent: bool = False) -> Squelette:
    """La réponse et les mauvaises réponses : des nombres (ou des montants, en centimes), dans le champ de la classe."""
    ecrit, limite = (euros, plafond * 100) if argent else (ecrire, plafond)
    if not 0 < juste <= limite:
        raise Retirer("hors du champ")
    reponse = ecrit(juste)
    return Squelette(genre=f"{NOM}.{genre}", enonce=enonce, reponse=reponse,
                     distracteurs=distracteurs(reponse, [ecrit(e) for e in erreurs if 0 < e <= limite and e != juste]),
                     explication=explication, cle=cle)


# --- les problèmes additifs en une étape ------------------------------------------------------------------------------

def _achat(rng: random.Random, niveau: str) -> Squelette:
    """« Léa a 53 € dans son portemonnaie. Elle achète un livre à 7 €. Combien lui reste-t-il ? » (le programme, CP)."""
    p = _personnes(rng, 1)[0]
    a = rng.choice(_articles(entiers=niveau == "CP"))
    prix, haut = a["prix"], {"CP": 95, "CE1": 99, "CE2": 500}[niveau]
    if prix // 100 + 2 > haut:
        raise Retirer("article trop cher")
    avoir = rng.randint(prix // 100 + 2, haut) * 100
    juste = avoir - prix
    return _squelette(
        "parties_tout",
        f"{p['prenom']} a {euros(avoir)} dans son portemonnaie. {p['pronom'].capitalize()} achète {un(a)} "
        f"{a['article']} à {euros(prix)}. Combien lui reste-t-il ?",
        juste, [avoir + prix, juste + 100, juste - 100, juste + 10, juste - 10, prix], MAXIMUM[niveau],
        f"On enlève le prix de ce qu'on a : {euros(avoir)} − {euros(prix)} = {euros(juste)}.",
        ("achat", avoir, prix), argent=True)


def parties_tout(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """Un ajout, un retrait (ce qui reste, ce qui a été retiré, ce qu'il y avait au début), deux parties et le tout ;
    un achat."""
    if _argent(criteres) or rng.random() < 0.15:
        return _achat(rng, niveau)
    p, q = _personnes(rng, 2)
    o = _objet(rng)
    plafond = _plafond(niveau, o)
    P, Il, il, Q, ilq = p["prenom"], p["pronom"].capitalize(), p["pronom"], q["prenom"], q["pronom"]
    O, dO = o["objets"], de(o["objets"])
    verbe, participe = _retirer(o, rng)
    t = _depart(rng, niveau, plafond)
    c, b = _scinder(rng, t)  # t = c + b
    T, B, C = ecrire(t), ecrire(b), ecrire(c)
    forme = rng.choice(["ajout", "retrait", "retire", "debut", "reunion", "partie"] + (["avant"] if niveau != "CP" else []))
    if forme == "ajout":
        return _squelette("parties_tout", f"{P} a {C} {O}. {Il} en reçoit {B}. Combien {dO} a-t-{il} maintenant ?",
                          t, [abs(c - b), t + 1, t - 1, t + 10, t - 10], plafond,
                          f"{P} en reçoit : on ajoute. {C} + {B} = {T}.", ("ajout", c, b))
    if forme == "retrait":
        return _squelette("parties_tout", f"{P} a {T} {O}. {Il} en {verbe} {B}. Combien {dO} lui reste-t-il ?",
                          c, [t + b, c + 1, c - 1, c + 10, c - 10, b], plafond,
                          f"{P} en {verbe} : on enlève. {T} − {B} = {C}.", ("retrait", t, b))
    if forme == "retire":
        return _squelette("parties_tout",
                          f"{P} avait {T} {O}. {Il} en a {participe} et il lui en reste {C}. "
                          f"Combien en a-t-{il} {participe} ?",
                          b, [t + c, b + 1, b - 1, b + 10, b - 10, c], plafond,
                          f"De {C} à {T}, il manque ce qui a été {participe} : {T} − {C} = {B}.", ("retire", t, c))
    if forme == "debut":
        return _squelette("parties_tout",
                          f"{P} a {participe} {B} {O}. Il lui en reste {C}. Combien {dO} avait-{il} au début ?",
                          t, [abs(c - b), t + 1, t - 1, t + 10, t - 10], plafond,
                          f"Au début, il y avait ce qui reste et ce qui a été {participe} : {C} + {B} = {T}.",
                          ("debut", b, c))
    if forme == "reunion":
        return _squelette("parties_tout", f"{P} a {C} {O} et {Q} en a {B}. Combien {dO} ont-{ils(p, q)} en tout ?",
                          t, [abs(c - b), t + 1, t - 1, t + 10, t - 10], plafond,
                          f"On réunit les deux parties : {C} + {B} = {T}.", ("reunion", c, b))
    if forme == "partie":
        return _squelette("parties_tout", f"{P} et {Q} ont {T} {O} en tout. {P} en a {C}. Combien {dO} {Q} a-t-{ilq} ?",
                          b, [t + c, b + 1, b - 1, b + 10, b - 10], plafond,
                          f"Le tout moins la partie de {P} : {T} − {C} = {B}.", ("partie", t, c))
    return _squelette("parties_tout", f"{P} a reçu {B} {O}. {Il} en a maintenant {T}. Combien {dO} avait-{il} avant ?",
                      c, [t + b, c + 1, c - 1, c + 10, c - 10], plafond,
                      f"Avant d'en recevoir {B}, {il} en avait {B} de moins : {T} − {B} = {C}.", ("avant", b, t))


def comparaison(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« de plus que », « de moins que » : la quantité cherchée, l'écart, la quantité de référence."""
    _sans_argent(criteres)
    p, q = _personnes(rng, 2)
    o = _objet(rng)
    plafond = _plafond(niveau, o)
    P, il, Q, Ilq, ilq = p["prenom"], p["pronom"], q["prenom"], q["pronom"].capitalize(), q["pronom"]
    O, dO = o["objets"], de(o["objets"])
    grand = _depart(rng, niveau, plafond)
    petit, d = _scinder(rng, grand)  # grand = petit + d
    G, Pe, D = ecrire(grand), ecrire(petit), ecrire(d)
    forme = rng.choice(("plus", "moins", "ecart", "reference"))
    if forme == "plus":
        return _squelette("comparaison", f"{P} a {Pe} {O}. {Q} en a {D} de plus {que(P)}. Combien {dO} {Q} a-t-{ilq} ?",
                          grand, [abs(petit - d), d, grand + 1, grand - 1, grand + 10, grand - 10], plafond,
                          f"{Q} en a autant que {P}, et {D} de plus : {Pe} + {D} = {G}.", ("plus", petit, d))
    if forme == "moins":
        return _squelette("comparaison", f"{P} a {G} {O}. {Q} en a {D} de moins {que(P)}. Combien {dO} {Q} a-t-{ilq} ?",
                          petit, [grand + d, d, petit + 1, petit - 1, petit + 10, petit - 10], plafond,
                          f"{Q} en a {D} de moins que {P} : {G} − {D} = {Pe}.", ("moins", grand, d))
    if forme == "ecart":
        return _squelette("comparaison",
                          f"{P} a {Pe} {O} et {Q} en a {G}. Combien {dO} {Q} a-t-{ilq} de plus {que(P)} ?",
                          d, [grand + petit, grand, d + 1, d - 1, d + 10, d - 10], plafond,
                          f"L'écart entre les deux : {G} − {Pe} = {D}.", ("ecart", petit, grand))
    return _squelette("comparaison",
                      f"{Q} a {G} {O}. {Ilq} en a {D} de plus {que(P)}. Combien {dO} {P} a-t-{il} ?",
                      petit, [grand + d, d, petit + 1, petit - 1, petit + 10, petit - 10], plafond,
                      f"{P} en a {D} de moins que {Q} : {G} − {D} = {Pe}.", ("reference", grand, d))


# --- en deux étapes ---------------------------------------------------------------------------------------------------

def _rendre_deux_achats(rng: random.Random, niveau: str, plafond: int) -> Squelette:
    """« monsieur Milack achète une baguette à 1,15 € et un pain aux raisins à 95 centimes. Il donne un billet de 5 €.
    Combien le vendeur va-t-il lui rendre ? » (le programme, CE1)."""
    p = _personnes(rng, 1)[0]
    a1, a2 = _paire(rng, entiers=niveau == "CP")
    p1, p2 = a1["prix"], a2["prix"]
    billets = [x for x in BILLETS if p1 + p2 < x <= plafond * 100]
    if not billets:
        raise Retirer("aucun billet ne convient")
    billet = rng.choice(billets[:2])
    juste = billet - p1 - p2
    return _squelette(
        "deux_etapes",
        f"{p['prenom']} achète {un(a1)} {a1['article']} à {euros(p1)} et {un(a2)} {a2['article']} à {euros(p2)}. "
        f"{p['pronom'].capitalize()} paie avec un billet de {euros(billet)}. Combien lui rend-on ?",
        juste, [p1 + p2, billet - p1, billet - p2, juste + 100, juste - 100, juste + 10], plafond,
        f"Les achats coutent {euros(p1)} + {euros(p2)} = {euros(p1 + p2)} ; on rend "
        f"{euros(billet)} − {euros(p1 + p2)} = {euros(juste)}.",
        ("rendre deux", p1, p2, billet), argent=True)


def deux_etapes(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """Un ajout puis un retrait ; deux retraits ; au CE2, une comparaison puis le tout ; un achat de deux articles et la
    monnaie rendue. Au CP, jusqu'à 30."""
    plafond = PETIT if niveau == "CP" else MAXIMUM[niveau]
    if _argent(criteres) or rng.random() < 0.2:
        return _rendre_deux_achats(rng, niveau, plafond)
    p, q, r = _personnes(rng, 3)
    o = _objet(rng)
    plafond = _plafond(niveau, o, petit=True)
    P, Il, il, Q, R = p["prenom"], p["pronom"].capitalize(), p["pronom"], q["prenom"], r["prenom"]
    O, dO = o["objets"], de(o["objets"])
    forme = rng.choice(("puis", "deux dons") + (("comparaison",) if niveau == "CE2" else ()))
    if forme == "puis":
        verbe, _ = _retirer(o, rng)
        haut = _depart(rng, niveau, plafond)  # le plus haut atteint : a + b
        a, b = _scinder(rng, haut)
        c = rng.randint(2, haut - 2)
        juste = haut - c
        return _squelette("deux_etapes",
                          f"{P} a {ecrire(a)} {O}. {Il} en reçoit {ecrire(b)}, puis en {verbe} {ecrire(c)}. "
                          f"Combien {dO} a-t-{il} maintenant ?",
                          juste, [haut + c, a - b - c, haut, a - c, juste + 1, juste - 1], plafond,
                          f"D'abord {ecrire(a)} + {ecrire(b)} = {ecrire(haut)}, puis {ecrire(haut)} − {ecrire(c)} = "
                          f"{ecrire(juste)}.", ("puis", a, b, c))
    if forme == "deux dons":
        t = _depart(rng, niveau, plafond)
        reste, donne = _scinder(rng, t)
        a, b = _scinder(rng, donne) if donne >= 5 else (None, None)
        if a is None:
            raise Retirer("trop peu à donner")
        return _squelette("deux_etapes",
                          f"{P} a {ecrire(t)} {O}. {Il} en donne {ecrire(a)} à {Q} et {ecrire(b)} à {R}. "
                          f"Combien {dO} lui reste-t-il ?",
                          reste, [t - a, t - b, donne, t + donne, reste + 1, reste - 1], plafond,
                          f"{Il} en donne {ecrire(a)} + {ecrire(b)} = {ecrire(donne)} ; il lui en reste "
                          f"{ecrire(t)} − {ecrire(donne)} = {ecrire(reste)}.", ("deux dons", t, a, b))
    # au CE2 : « Léo a 188 billes. Lucie en a 75 de plus que Léo. Combien les deux enfants ont-ils de billes en tout ? »
    if plafond < 60:
        raise Retirer("trop peu pour cet objet")
    a = rng.randint(plafond // 10, plafond // 3)
    d = rng.randint(max(2, a // 10), a - max(2, a // 10))
    juste = 2 * a + d
    return _squelette("deux_etapes",
                      f"{P} a {ecrire(a)} {O}. {Q} en a {ecrire(d)} de plus {que(P)}. Combien {dO} ont-{ils(p, q)} en tout ?",
                      juste, [a + d, 2 * a, a + d + d, juste + 10, juste - 10], plafond,
                      f"{Q} en a {ecrire(a)} + {ecrire(d)} = {ecrire(a + d)} ; en tout, {ecrire(a)} + {ecrire(a + d)} = "
                      f"{ecrire(juste)}.", ("comparaison tout", a, d))


# --- les problèmes multiplicatifs ---------------------------------------------------------------------------------------

def _facteurs(rng: random.Random, niveau: str, plafond: int) -> tuple[int, int]:
    """Le nombre de groupes et ce que chacun contient : au CP, un produit jusqu'à 30 ; au CE1, les tables, ou 10, 20,
    25 ; au CE2, des groupes plus grands."""
    n = rng.randint(2, 5 if niveau == "CP" else 10)
    if niveau == "CP":
        k = rng.randint(2, max(2, plafond // n))
    elif niveau == "CE1":
        k = rng.choice((*range(2, 11), 10, 20, 25))
    else:
        k = rng.randint(2, 30)
    if n * k > plafond or n == k:
        raise Retirer("produit hors du champ")
    return n, k


def multiplicatif(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """La valeur du tout ; au CE1 et au CE2, le nombre de parts, la valeur d'une part, un partage avec reste ; des
    achats. Au CP, jusqu'à 30."""
    p = _personnes(rng, 1)[0]
    o = _objet(rng)
    plafond = _plafond(niveau, o, petit=True)
    P, Il, il = p["prenom"], p["pronom"].capitalize(), p["pronom"]
    O, dO, G, g, dG = o["objets"], de(o["objets"]), o["groupes"], o["groupe"], de(o["groupes"])
    achats = ["prix total"] + (["prix d'un"] if niveau != "CP" else [])
    formes = achats if _argent(criteres) else ["tout"] + (["parts", "partage", "reste", "il faut"] if niveau != "CP" else [])
    if not _argent(criteres) and rng.random() < 0.15:
        formes = achats
    forme = rng.choice(formes)
    if forme in ("prix total", "prix d'un"):
        a = rng.choice(_articles(entiers=True))
        prix = a["prix"]
        n = rng.randint(2, 10)
        total = n * prix
        plafond = PETIT if niveau == "CP" else MAXIMUM[niveau]
        if forme == "prix total":
            return _squelette("multiplicatif",
                              f"{P} achète {n} {a['articles']}. {un(a).capitalize()} {a['article']} coute {euros(prix)}. "
                              f"Combien paie-t-{il} ?",
                              total, [n * 100 + prix, total - prix, total + prix, prix, total + 100 * n], plafond,
                              f"{n} fois {euros(prix)} : {n} × {euros(prix)} = {euros(total)}.", ("prix total", n, prix),
                              argent=True)
        return _squelette("multiplicatif",
                          f"{P} achète {n} {a['articles']} et paie {euros(total)} en tout. "
                          f"Combien coute {un(a)} {a['article']} ?",
                          prix, [total - n * 100, prix + 100, prix - 100, 2 * prix, total], plafond,
                          f"On partage {euros(total)} en {n} : {euros(total)} ÷ {n} = {euros(prix)}.",
                          ("prix d'un", n, total), argent=True)
    if forme == "tout":
        n, k = _facteurs(rng, niveau, plafond)
        juste = n * k
        return _squelette("multiplicatif",
                          f"{P} a {n} {G} {dO}. Chaque {g} contient {ecrire(k)} {O}. Combien {dO} a-t-{il} en tout ?",
                          juste, [n + k, juste - k, juste + k, juste + n, juste - n], plafond,
                          f"{n} fois {ecrire(k)} : {n} × {ecrire(k)} = {ecrire(juste)}.", ("tout", n, k))
    if forme == "parts":
        n, k = _facteurs(rng, niveau, min(plafond, 100))
        t = n * k
        return _squelette("multiplicatif",
                          f"{P} a {t} {O}. {Il} les range par {G} de {k}. Combien {dG} remplit-{il} ?",
                          n, [t - k, n + 1, n - 1, k, t + k], plafond,
                          f"Combien de fois {k} dans {t} ? {t} ÷ {k} = {n}.", ("parts", t, k))
    if forme == "partage":
        n, k = _facteurs(rng, niveau, min(plafond, 100))
        t = n * k
        return _squelette("multiplicatif",
                          f"{n} enfants se partagent {t} {O}. Chaque enfant doit avoir le même nombre {dO}. "
                          f"Combien {dO} aura chaque enfant ?",
                          k, [t - n, k + 1, k - 1, n, t + n], plafond,
                          f"On partage {t} en {n} parts égales : {t} ÷ {n} = {k}.", ("partage", t, n))
    # un partage avec reste : « 75 œufs par boites de 6 » (les boites remplies) ; « 189 photos, 10 par page » (les pages
    # qu'il faut)
    k = rng.randint(3, 10)
    t = rng.randint(2 * k + 1, min(plafond, 100 if k < 10 else 200))
    if t % k == 0:
        raise Retirer("pas de reste")
    q, reste = divmod(t, k)
    if forme == "reste":
        return _squelette("multiplicatif",
                          f"{P} a {t} {O}. {Il} les range par {G} de {k}. Combien {dG} peut-{il} remplir entièrement ?",
                          q, [q + 1, reste, q - 1, t - k], plafond,
                          f"{q} × {k} = {q * k} ; il en reste {reste}, moins que {k} : {il} remplit {q} {G} "
                          f"entièrement.", ("reste", t, k))
    return _squelette("multiplicatif",
                      f"{P} veut ranger {t} {O} par {G} de {k}. Combien {dG} lui faut-il pour tout ranger ?",
                      q + 1, [q, reste, q + 2, t - k], plafond,
                      f"{q} × {k} = {q * k} ; il en reste {reste} à ranger : il faut {q + 1} {G} en tout.",
                      ("il faut", t, k))


# --- les problèmes mixtes ---------------------------------------------------------------------------------------------

def mixte(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """Une étape additive et une étape multiplicative (au CE2, jusqu'à trois étapes) : des achats et la monnaie rendue,
    une facture, des groupes reçus, deux sortes de groupes."""
    plafond = MAXIMUM[niveau]
    p = _personnes(rng, 1)[0]
    P, Il, il = p["prenom"], p["pronom"].capitalize(), p["pronom"]
    achats = ["rendre", "facture"]
    formes = achats if _argent(criteres) else achats + ["recoit"] + (["deux groupes"] if niveau == "CE2" else [])
    forme = rng.choice(formes)
    if forme == "rendre":  # Abi et ses sept litres d'huile
        a = rng.choice(_articles(entiers=True))
        n = rng.randint(2, 9)
        cout = n * a["prix"]
        billets = [x for x in BILLETS if cout < x <= plafond * 100]
        if not billets:
            raise Retirer("aucun billet ne convient")
        billet = billets[0]
        juste = billet - cout
        return _squelette("mixte",
                          f"{P} achète {n} {a['articles']}. {un(a).capitalize()} {a['article']} coute {euros(a['prix'])}. "
                          f"{Il} donne {euros(billet)}. Combien lui rend-on ?",
                          juste, [cout, billet - a["prix"], juste + a["prix"], juste - a["prix"], juste + 100], plafond,
                          f"Les achats coutent {n} × {euros(a['prix'])} = {euros(cout)} ; on rend {euros(billet)} − "
                          f"{euros(cout)} = {euros(juste)}.", ("rendre", n, a["prix"], billet), argent=True)
    if forme == "facture":  # Jérôme, ses cahiers et autant de protège-cahiers
        a1, a2 = _paire(rng, entiers=True)
        p1, p2 = a1["prix"], a2["prix"]
        n = rng.randint(2, 20 if niveau == "CE2" else 10)
        juste = n * (p1 + p2)
        return _squelette("mixte",
                          f"{un(a1).capitalize()} {a1['article']} coute {euros(p1)} et {un(a2)} {a2['article']} coute "
                          f"{euros(p2)}. {P} achète {n} {a1['articles']} et autant de {a2['articles']}. "
                          f"Combien paie-t-{il} ?",
                          juste, [n * p1 + p2, p1 + p2, n * p1, n * p2, juste + 100], plafond,
                          f"{un(a1).capitalize()} {a1['article']} et {un(a2)} {a2['article']} : {euros(p1 + p2)} ; "
                          f"{n} fois : {n} × "
                          f"{euros(p1 + p2)} = {euros(juste)}.", ("facture", p1, p2, n), argent=True)
    o = _objet(rng)
    O, dO, G = o["objets"], de(o["objets"]), o["groupes"]
    plafond = _plafond(niveau, o)
    if forme == "recoit":
        n, k = rng.randint(2, 9), rng.randint(2, 10 if niveau == "CE1" else 25)
        a = rng.randint(5, max(6, plafond // 4))
        juste = a + n * k
        return _squelette("mixte",
                          f"{P} a {ecrire(a)} {O}. {Il} reçoit {n} {G} de {k} {O}. Combien {dO} a-t-{il} maintenant ?",
                          juste, [a + n + k, n * k, a + k, juste + k, juste - k], plafond,
                          f"{Il} reçoit {n} × {k} = {n * k} {O} ; {ecrire(a)} + {n * k} = {ecrire(juste)}.",
                          ("recoit", a, n, k))
    # au CE2 : « Dans un restaurant, il y a 4 tables de 6 personnes et 7 tables de 4 personnes. »
    n1, n2 = rng.sample(range(2, 10), 2)
    k1, k2 = rng.sample(range(2, 13), 2)
    juste = n1 * k1 + n2 * k2
    return _squelette("mixte",
                      f"{P} a {n1} {G} de {k1} {O} et {n2} {G} de {k2} {O}. Combien {dO} a-t-{il} en tout ?",
                      juste, [n1 + k1 + n2 + k2, n1 * k1 + k2, (n1 + n2) * k1, juste + k1, juste - k2], plafond,
                      f"{n1} × {k1} = {n1 * k1} et {n2} × {k2} = {n2 * k2} ; en tout, {n1 * k1} + {n2 * k2} = {juste}.",
                      ("deux groupes", n1, k1, n2, k2))


# --- au CE2 -----------------------------------------------------------------------------------------------------------

def fois_plus(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« fois plus », « fois moins », et le piège de « de plus » (Lucie en a 4 de plus ?)."""
    _sans_argent(criteres)
    p, q = _personnes(rng, 2)
    o = _objet(rng)
    plafond = _plafond(niveau, o)
    P, Q, ilq = p["prenom"], q["prenom"], q["pronom"]
    O, dO = o["objets"], de(o["objets"])
    k = rng.randint(2, 10)
    if plafond // k < 3:
        raise Retirer("trop peu pour cet objet")
    x = rng.randint(3, min(500, plafond // k))
    if rng.random() < 0.5:
        a, juste, mot = x, k * x, "plus"
        erreurs = [a + k, juste + a, juste - a, a, juste + k]
        explication = f"{k} fois plus : {k} × {ecrire(a)} = {ecrire(juste)} (pas {ecrire(a)} + {k})."
    else:
        a, juste, mot = k * x, x, "moins"
        erreurs = [a - k, juste + 1, juste - 1, k, a + k]
        explication = f"{k} fois moins : {ecrire(a)} ÷ {k} = {ecrire(juste)} (pas {ecrire(a)} − {k})."
    return _squelette("fois_plus", f"{P} a {ecrire(a)} {O}. {Q} en a {k} fois {mot}. Combien {dO} {Q} a-t-{ilq} ?",
                      juste, erreurs, plafond, explication, (mot, a, k))


def cartesien(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Une poupée est livrée avec trois pantalons et sept teeshirts. De combien de façons est-il possible d'habiller
    la poupée ? » ; avec trois ensembles, le clown et ses chapeaux, ses teeshirts et ses pantalons."""
    _sans_argent(criteres)
    p = _personnes(rng, 1)[0]
    P, il = p["prenom"], p["pronom"]
    if rng.random() < 0.6:
        (xs, x), (ys, y) = rng.sample(ENSEMBLES, 2)
        a, b = rng.randint(2, 9), rng.randint(2, 9)
        juste = a * b
        return _squelette("cartesien",
                          f"{P} a {a} {xs} et {b} {ys}. Combien de tenues différentes peut-{il} composer avec un {x} "
                          f"et un {y} ?",
                          juste, [a + b, juste + a, juste - b, 2 * (a + b)], MAXIMUM[niveau],
                          f"Pour chacun des {a} {xs}, {b} {ys} possibles : {a} × {b} = {juste}.", ("deux", a, b))
    a, b, c = (rng.randint(2, 5) for _ in range(3))
    juste = a * b * c
    return _squelette("cartesien",
                      f"Pour se déguiser, {P} a {a} chapeaux, {b} teeshirts et {c} pantalons. Combien de costumes "
                      f"différents peut-{il} composer ?",
                      juste, [a + b + c, a * b + c, a * b, a * c + b], MAXIMUM[niveau],
                      f"{a} × {b} = {a * b} façons d'assortir un chapeau et un teeshirt, et pour chacune {c} pantalons : "
                      f"{a * b} × {c} = {juste}.", ("trois", a, b, c))


def durees(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Lucie est partie de chez elle à 8 h 30. Elle est rentrée à 12 h 30. Combien de temps est-elle sortie ? » ;
    l'heure d'arrivée, l'heure de départ."""
    _sans_argent(criteres)
    p = _personnes(rng, 1)[0]
    P, Il, il = p["prenom"], p["pronom"].capitalize(), p["pronom"]
    chez = "lui" if il == "il" else "elle"
    depart = rng.randint(7 * 12, 16 * 12) * 5
    d = rng.randint(3, 48) * 5
    arrivee = depart + d
    forme = rng.choice(("sortie", "arrivee", "depart"))
    if forme == "sortie":
        # l'erreur classique : les heures d'un côté, les minutes de l'autre (8 h 45 → 10 h 15 : « 2 h 30 »)
        naif = (arrivee // 60 - depart // 60) * 60 + abs(arrivee % 60 - depart % 60)
        candidats = [naif, d + 60, d - 60, d + 30, d - 30, d + 15, d - 15]
        reponse = duree(d)
        return Squelette(
            genre=f"{NOM}.durees",
            enonce=f"{P} part de chez {chez} à {heure(depart)}. {Il} rentre à {heure(arrivee)}. "
                   f"Combien de temps dure sa sortie ?",
            reponse=reponse,
            distracteurs=distracteurs(reponse, sans_recoupement(reponse, [duree(c) for c in candidats if c > 0 and c != d])),
            explication=f"De {heure(depart)} à {heure(arrivee)}, il s'écoule {reponse}.", cle=("sortie", depart, d))
    trajet = duree(d)
    if forme == "arrivee":
        reponse = heure(arrivee)
        candidats = [arrivee + 60, arrivee - 60, arrivee + 15, arrivee - 15, depart - d, arrivee + 30]
        return Squelette(
            genre=f"{NOM}.durees",
            enonce=f"{P} part à {heure(depart)}. Le trajet dure {trajet}. À quelle heure arrive-t-{il} ?",
            reponse=reponse,
            distracteurs=distracteurs(reponse, sans_recoupement(reponse, [heure(c) for c in candidats
                                                                          if 0 < c < 24 * 60 and c != arrivee])),
            explication=f"{heure(depart)} + {trajet} = {reponse}.", cle=("arrivee", depart, d))
    reponse = heure(depart)
    candidats = [arrivee + d, depart + 60, depart - 60, depart + 15, depart - 15, depart + 30]
    return Squelette(
        genre=f"{NOM}.durees",
        enonce=f"{P} doit arriver à {heure(arrivee)}. Le trajet dure {trajet}. À quelle heure doit-{il} partir ?",
        reponse=reponse,
        distracteurs=distracteurs(reponse, sans_recoupement(reponse, [heure(c) for c in candidats
                                                                      if 0 < c < 24 * 60 and c != depart])),
        explication=f"On remonte le temps : {heure(arrivee)} − {trajet} = {reponse}.", cle=("depart", arrivee, d))


GENRES = (parties_tout, comparaison, deux_etapes, multiplicatif, mixte, fois_plus, cartesien, durees)
CLASSES_DU_GENRE = {"parties_tout": CYCLE_2, "comparaison": ("CE1", "CE2"), "deux_etapes": CYCLE_2,
                    "multiplicatif": CYCLE_2, "mixte": ("CE1", "CE2"), "fois_plus": ("CE2",), "cartesien": ("CE2",),
                    "durees": ("CE2",)}
_P = "maths.{}.problemes.{:02d}"
ATTENDUS = {
    "parties_tout": {"CP": (_P.format("cp", 1),), "CE1": (_P.format("ce1", 1),), "CE2": (_P.format("ce2", 1),)},
    "comparaison": {"CE1": (_P.format("ce1", 2),), "CE2": (_P.format("ce2", 1),)},
    "deux_etapes": {"CP": (_P.format("cp", 2),), "CE1": (_P.format("ce1", 3),), "CE2": (_P.format("ce2", 2),)},
    "multiplicatif": {"CP": (_P.format("cp", 3),), "CE1": (_P.format("ce1", 4),), "CE2": (_P.format("ce2", 3),)},
    "mixte": {"CE1": (_P.format("ce1", 5),), "CE2": (_P.format("ce2", 4),)},
    "fois_plus": {"CE2": (_P.format("ce2", 5),)},
    "cartesien": {"CE2": (_P.format("ce2", 6),)},
    "durees": {"CE2": ("maths.ce2.durees.04",)},
}
