"""Estimer, du CP au CE2 (lot 5, étape 5.4 : docs/Generateur-Procedural/lot-5-maths-cycle-2.md §9.5) : l'ordre de
grandeur d'une longueur, d'une masse ou d'une contenance du quotidien (« la longueur d'une trousse est plutôt 2 cm,
20 cm ou 2 m » : l'exemple du programme), et l'unité la mieux adaptée pour l'exprimer. Les objets et leurs mesures se
lisent dans une table sourcée (donnees/maths/ordres-de-grandeur.yaml) : tant qu'elle n'est pas relue, le générateur
n'est jamais proposé. Ce qui se calcule (les conversions, comparer des mesures, la monnaie, les durées) : `grandeurs.py`.

Une seule réponse possible : les mauvaises mesures sont au moins 10 fois trop grandes ou trop petites ; une unité n'est
proposée comme mauvaise que si la mesure y serait au moins 100 fois plus grande ou plus petite, et ne s'y écrirait pas
avec un nombre entre 1 et 1 000 (« 400 cm » pour une girafe, « 1 000 g » pour un paquet de sucre : on le dit aussi).
Les autres mauvaises unités sont celles d'une autre grandeur (« le gramme » pour une longueur).
"""

import random

from generateur.procedural import Precision, Retirer, Squelette, distracteurs, tables
from generateur.procedural.maths import CYCLE_2
from generateur.procedural.maths.grandeurs import MAXIMUM, NOMS, PAR_CLASSE, UNITES
from generateur.procedural.maths.numeration import ecrire

NOM, TITRE, NOTION, NIVEAU = "estimer", "Estimer des mesures", "estimer des mesures", "CE1"
MATIERE, NIVEAUX = "maths", CYCLE_2
TABLES = ("ordres-de-grandeur",)
MOTS_CLES = ("estim", "ordre de grandeur", "ordres de grandeur", "unite adaptee", "unites adaptees", "unite la mieux",
             "mieux adaptee", "de reference", "plutot")
EXCLUS = ("calcul", "resultat", "addition", "soustraction", "multipli", "division", "somme", "produit", "probleme",
          "convers", "convertir", "monnaie", "euro", "heure", "duree", "perimetre")
LE = {"mm": "le millimètre", "cm": "le centimètre", "dm": "le décimètre", "m": "le mètre", "km": "le kilomètre",
      "g": "le gramme", "kg": "le kilogramme", "t": "la tonne", "cL": "le centilitre", "dL": "le décilitre",
      "L": "le litre"}

PRECISIONS = (
    Precision(r"longueurs?|distances?|hauteurs?", "les longueurs", (), (("grandeur", ("longueur",)),)),
    Precision(r"\bmasses?\b|\bpese", "les masses", (), (("grandeur", ("masse",)),)),
    Precision(r"contenances?", "les contenances", (), (("grandeur", ("contenance",)),)),
    Precision(r"\bunites?\b", "l'unité adaptée", ("unite",)),
)


def _lignes(niveau: str, criteres: dict | None, grandeurs: tuple[str, ...] = ("longueur", "masse", "contenance")) -> list[dict]:
    """Les objets de la classe : à partir de leur classe, dans une unité du programme, un nombre dans le champ."""
    voulues = (criteres or {}).get("grandeur")
    rang = CYCLE_2.index(niveau)
    lignes = [l for l in tables.charger(MATIERE, "ordres-de-grandeur").lignes
              if CYCLE_2.index(l["classe"]) <= rang and l["grandeur"] in grandeurs
              and (not voulues or l["grandeur"] in voulues)
              and l["unite"] in PAR_CLASSE[niveau].get(l["grandeur"], ()) and l["valeur"] <= MAXIMUM[niveau]]
    if not lignes:
        raise Retirer("aucun objet pour cette grandeur dans cette classe")
    return lignes


def plutot(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« La longueur d'une trousse, c'est environ combien ? » (20 cm ; 20 m, 2 cm, 200 cm)."""
    ligne = rng.choice(_lignes(niveau, criteres))
    g, v, u = ligne["grandeur"], ligne["valeur"], ligne["unite"]
    base = v * UNITES[g][u]
    meme_nombre, autres = [], []
    for u2 in PAR_CLASSE[niveau][g]:
        for n in (v, v * 10, v // 10):  # 25 m : « 2 m » (12 fois trop petit) aussi
            b = n * UNITES[g][u2]
            if 1 <= n <= MAXIMUM[niveau] and max(b, base) >= 10 * min(b, base):
                (meme_nombre if n == v else autres).append(f"{ecrire(n)} {u2}")
    rng.shuffle(meme_nombre)
    rng.shuffle(autres)
    reponse = f"{ecrire(v)} {u}"
    return Squelette(
        genre=f"{NOM}.plutot", enonce=f"{ligne['phrase']}, c'est environ combien ?", reponse=reponse,
        distracteurs=distracteurs(reponse, meme_nombre + autres),
        explication=f"{ligne['phrase']} est d'environ {reponse} ; les autres mesures sont au moins 10 fois trop "
                    f"grandes ou trop petites.",
        cle=("objet", ligne["phrase"]))


def unite(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Quelle unité choisir pour la masse d'un chat ? » (le kilogramme ; le gramme, le mètre, le centimètre)."""
    ligne = rng.choice(_lignes(niveau, criteres, ("longueur", "masse")))  # le programme : longueurs et masses
    g, v, u = ligne["grandeur"], ligne["valeur"], ligne["unite"]
    base = v * UNITES[g][u]
    loin = [LE[u2] for u2 in PAR_CLASSE[niveau][g]
            if max(UNITES[g][u2], UNITES[g][u]) >= 100 * min(UNITES[g][u2], UNITES[g][u])
            and not 1 <= base / UNITES[g][u2] <= 1000]
    ailleurs = [LE[u2] for g2, unites in PAR_CLASSE[niveau].items() if g2 != g for u2 in unites]
    rng.shuffle(loin)
    rng.shuffle(ailleurs)
    phrase = ligne["phrase"][0].lower() + ligne["phrase"][1:]
    return Squelette(
        genre=f"{NOM}.unite", enonce=f"Quelle unité choisir pour {phrase} ?", reponse=LE[u],
        distracteurs=distracteurs(LE[u], loin + ailleurs),
        explication=f"{ligne['phrase']} s'exprime en {NOMS[u]} : environ {ecrire(v)} {u}.",
        cle=("objet", ligne["phrase"]))


GENRES = (plutot, unite)
CLASSES_DU_GENRE = {"plutot": CYCLE_2, "unite": ("CE1", "CE2")}
_G = {"CP": "maths.cp.longueurs-masses.{:02d}", "CE1": "maths.ce1.longueurs-masses.{:02d}",
      "CE2": "maths.ce2.longueurs-masses-contenances.{:02d}"}
ATTENDUS = {
    "plutot": {"CP": (_G["CP"].format(6),), "CE1": tuple(_G["CE1"].format(i) for i in (6, 7, 12)),
               "CE2": tuple(_G["CE2"].format(i) for i in (6, 7, 15, 16, 18))},
    "unite": {"CE1": (_G["CE1"].format(2),), "CE2": tuple(_G["CE2"].format(i) for i in (3, 12))},
}
