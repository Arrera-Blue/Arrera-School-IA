"""La géométrie sans figure, du CP au CE2 (lot 5, étape 5.6 : docs/Generateur-Procedural/lot-5-maths-cycle-2.md §9.7) :
ce que le programme fait savoir des solides, des figures planes et des positions, et qui se demande en texte seul.

- les solides : le nombre de faces (au CP, du cube et du pavé), de sommets et d'arêtes (au CE1 et au CE2) ; reconnaitre
  un solide à ce qui le distingue (« Quel solide a six faces, toutes carrées ? ») ou à un objet du quotidien (« Une
  boite de conserve a la forme de quel solide ? » : le programme) ;
- les figures : le nombre de côtés, de sommets, d'angles droits ; reconnaitre une figure à ce qui la distingue ;
- au CE2, les axes de symétrie du carré, du rectangle et du losange ;
- le vocabulaire (sommet, face, arête, angle aigu ou obtus, milieu, rayon, diamètre, diagonale, base) et le codage
  (l'angle droit, les longueurs égales) ;
- au CP et au CE1, les positions relatives : le contraire de « devant », de « au-dessus »…

Tout se lit dans quatre tables sourcées et relues (donnees/maths/solides.yaml, figures.yaml, vocabulaire.yaml,
positions.yaml). Une seule réponse possible : un cas particulier et son cas général ne sont jamais proposés ensemble (le
carré et le rectangle, le cube et le pavé : « jamais_avec ») ; deux mots de même sens non plus (« sous » et « en
dessous »). Ce qui demande une figure dessinée (reconnaitre une forme, un alignement, un déplacement sur un quadrillage)
attend l'étape 5.7 ; ce qui se trace ou se construit n'est pas un QCM.
"""

import random

from generateur.procedural import Precision, Retirer, Squelette, distracteurs, tables
from generateur.procedural.maths import CYCLE_2

NOM, TITRE, NOTION, NIVEAU = "geometrie", "La géométrie", "la géométrie", "CE1"
MATIERE, NIVEAUX = "maths", CYCLE_2
TABLES = ("solides", "figures", "vocabulaire", "positions")
# « position » avec son espace : « décomposition » est à la numération
MOTS_CLES = ("geometr", "solide", "cube", "pave", "pyramide", "cylindre", "cone", "boule", "figure", "carre", "rectangle",
             "triangle", "losange", "cercle", "disque", "polygone", "quadrilatere", "pentagone", "hexagone", "face",
             "arete", "sommet", "cote", "angle", "symetr", " position", "gauche", "droite", "dessus", "dessous",
             "devant", "derriere", "diametre", "rayon", "diagonale", "aigu", "obtus", "codage", "formes")
# ce qui se mesure, se trace, se construit, se calcule : ailleurs, ou pas en QCM
EXCLUS = ("perimetre", "probleme", "mesur", "longueur", "trac", "construi", "patron", "quadrill", "deplacement",
          "fraction", "volume",
          # la numération dessinée (étape 5.7) : la demi-droite graduée, les barres de dix et les cubes
          "graduee", "dizaine", "barre", "plaque", "colori")
VOYELLES = "aàâeéèêiîoôuûœ"

PRECISIONS = (
    Precision(r"solides?|\bcubes?\b|\bpaves?\b|pyramides?|cylindres?|\bcones?\b|\bboules?\b|\bfaces?\b|aretes?",
              "les solides", ("solides",)),
    Precision(r"figures?|\bcarres?\b|rectangles?|triangles?|losanges?|cercles?|disques?|polygones?|quadrilateres?|"
              r"pentagones?|hexagones?|\bcotes?\b|angles? droits?", "les figures planes", ("figures", "reconnaitre")),
    Precision(r"reconnaitre|nommer|formes?", "reconnaitre les formes", ("reconnaitre",)),
    Precision(r"\bsommets?\b", "les sommets", ("solides", "figures")),
    Precision(r"symetri", "les axes de symétrie", ("symetrie",)),
    Precision(r"vocabulaire|codage|\bcodes?\b|aigus?\b|obtus|\brayons?\b|diametres?|diagonales?|\bmilieux?\b",
              "le vocabulaire", ("vocabulaire",)),
    Precision(r"\bpositions?\b|gauche|droite|dessus|dessous|devant|derriere|reperage", "les positions", ("positions",)),
)


def de(mot: str) -> str:
    return f"d'{mot}" if mot[0] in VOYELLES else f"de {mot}"


def _lignes(nom: str, niveau: str) -> list[dict]:
    """Les lignes de la table, de la classe et des classes d'avant."""
    rang = CYCLE_2.index(niveau)
    return [l for l in tables.charger(MATIERE, nom).lignes if CYCLE_2.index(l["classe"]) <= rang]


def _jamais(ligne: dict) -> set[str]:
    return set() if ligne["jamais_avec"] == "aucun" else {x.strip() for x in ligne["jamais_avec"].split(",")}


def _lies(a: dict, b: dict) -> bool:
    return b["nom"] in _jamais(a) or a["nom"] in _jamais(b)


def _compatibles(rng: random.Random, juste: dict, autres: list[dict]) -> list[dict]:
    """Les autres, dans le désordre, sauf un cas particulier ou le cas général de la réponse ; et jamais deux qui se
    confondent entre eux (le cercle et le disque)."""
    candidats = [a for a in autres if a["nom"] != juste["nom"] and not _lies(juste, a)]
    rng.shuffle(candidats)
    gardes: list[dict] = []
    for c in candidats:
        if not any(_lies(c, g) for g in gardes):
            gardes.append(c)
    return gardes


def _choix(reponse: str, candidats: list[str]) -> tuple[str, ...]:
    """Trois mauvaises réponses, ou deux s'il n'y en a pas trois de sûres (le schéma admet trois propositions)."""
    try:
        return distracteurs(reponse, candidats)
    except Retirer:
        return distracteurs(reponse, candidats, nombre=2)


def _compter(rng: random.Random, n: int, voisins: list[int]) -> list[str]:
    """Les autres nombres de la même figure (6 faces, mais 8 sommets et 12 arêtes) d'abord, puis ± 1, ± 2."""
    proches = [n + 1, n - 1, n + 2, n - 2, 2 * n, n + 3]
    rng.shuffle(proches)
    return [str(v) for v in [*voisins, *proches] if v > 0 and v != n]


# --- les solides ------------------------------------------------------------------------------------------------------

def solides(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    lignes = _lignes("solides", niveau)
    forme = rng.choice(("compter", "compter", "decrire", "exemple"))
    if forme == "compter":  # au CP, les faces du cube et du pavé ; ensuite, les sommets et les arêtes aussi
        polyedres = [l for l in lignes if l["faces"].isdigit()]
        s = rng.choice(polyedres)
        quoi = rng.choice(("faces",) if niveau == "CP" else ("faces", "sommets", "aretes"))
        mot = {"faces": "faces", "sommets": "sommets", "aretes": "arêtes"}[quoi]
        n = int(s[quoi])
        voisins = [] if niveau == "CP" else [int(s[x]) for x in ("faces", "sommets", "aretes") if x != quoi]
        compte = (f"{s['faces']} faces" if niveau == "CP"
                  else f"{s['faces']} faces, {s['sommets']} sommets et {s['aretes']} arêtes")
        return Squelette(
            genre=f"{NOM}.solides", enonce=f"Combien {de(mot)} a {s['article']} {s['nom']} ?", reponse=str(n),
            distracteurs=distracteurs(str(n), _compter(rng, n, voisins)),
            explication=f"{s['article'].capitalize()} {s['nom']} a {compte}.", cle=("compter", s["nom"], quoi))
    if forme == "decrire":
        s = rng.choice([l for l in lignes if l["description"] != "non demandé"])
        reponse = f"{s['article']} {s['nom']}"
        autres = [f"{a['article']} {a['nom']}" for a in _compatibles(rng, s, lignes)]
        return Squelette(
            genre=f"{NOM}.solides", enonce=f"Quel solide {s['description']} ?", reponse=reponse,
            distracteurs=_choix(reponse, autres),
            explication=f"La réponse est {reponse} : c'est le seul de ces solides qui {s['description']}.",
            cle=("decrire", s["nom"]))
    s = rng.choice([l for l in lignes if l["exemple"] != "aucun"])
    reponse = f"{s['article']} {s['nom']}"
    autres = [f"{a['article']} {a['nom']}" for a in _compatibles(rng, s, lignes)]
    objet = s["exemple"][0].upper() + s["exemple"][1:]
    return Squelette(
        genre=f"{NOM}.solides", enonce=f"{objet} a la forme de quel solide ?", reponse=reponse,
        distracteurs=_choix(reponse, autres),
        explication=f"{objet} a la forme d'{reponse}.", cle=("exemple", s["nom"]))


# --- les figures planes -------------------------------------------------------------------------------------------------

def figures(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    lignes = _lignes("figures", niveau)
    if rng.random() < 0.6:  # compter les côtés, les sommets, les angles droits (au CE1 et au CE2)
        quoi = rng.choice(("cotes", "sommets") + (("angles_droits",) if niveau != "CP" else ()))
        f = rng.choice([l for l in lignes if l[quoi].isdigit()])
        mot = {"cotes": "côtés", "sommets": "sommets", "angles_droits": "angles droits"}[quoi]
        n = int(f[quoi])
        return Squelette(
            genre=f"{NOM}.figures", enonce=f"Combien {de(mot)} a un {f['nom']} ?", reponse=str(n),
            distracteurs=distracteurs(str(n), _compter(rng, n, [])),
            explication=f"Un {f['nom']} a {n} {mot}.", cle=("compter", f["nom"], quoi))
    f = rng.choice([l for l in lignes if l["description"] != "non demandé"])
    reponse = f"un {f['nom']}"
    autres = [f"un {a['nom']}" for a in _compatibles(rng, f, lignes)]
    return Squelette(
        genre=f"{NOM}.figures", enonce=f"Quelle figure {f['description']} ?", reponse=reponse,
        distracteurs=_choix(reponse, autres),
        explication=f"La réponse est {reponse} : c'est la seule de ces figures qui {f['description']}.",
        cle=("decrire", f["nom"]))


def symetrie(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Combien d'axes de symétrie a un rectangle qui n'est pas un carré ? » (2)."""
    f = rng.choice([l for l in _lignes("figures", niveau) if l["axes"].isdigit()])
    n = int(f["axes"])
    nom = f["nom"] if f["precision"] == "aucune" else f"{f['nom']} {f['precision']}"
    return Squelette(
        genre=f"{NOM}.symetrie", enonce=f"Combien d'axes de symétrie a un {nom} ?", reponse=str(n),
        distracteurs=distracteurs(str(n), _compter(rng, n, [])),
        explication=f"Un {nom} a {n} axes de symétrie : on le plie en deux, et les deux moitiés se superposent.",
        cle=("axes", f["nom"]))


# --- le vocabulaire, les positions ------------------------------------------------------------------------------------

def vocabulaire(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """Une question de la table, ses trois mauvaises réponses relues."""
    v = rng.choice(_lignes("vocabulaire", niveau))
    mauvaises = [x.strip() for x in v["mauvaises"].split("|")]
    return Squelette(
        genre=f"{NOM}.vocabulaire", enonce=v["question"], reponse=v["reponse"],
        distracteurs=distracteurs(v["reponse"], mauvaises),
        explication=v["explication"], cle=("vocabulaire", v["question"]))


def positions(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Quel est le contraire de « devant » ? » (derrière) ; jamais un mot de même sens que la réponse."""
    lignes = _lignes("positions", niveau)
    p = rng.choice(lignes)
    juste = next(l for l in lignes if l["mot"] == p["contraire"])
    autres = [l["mot"] for l in lignes if l["sens"] != juste["sens"]]
    rng.shuffle(autres)
    return Squelette(
        genre=f"{NOM}.positions", enonce=f"Quel est le contraire de « {p['mot']} » ?", reponse=juste["mot"],
        distracteurs=distracteurs(juste["mot"], autres),
        explication=f"Le contraire de « {p['mot']} », c'est « {juste['mot']} ».", cle=("contraire", p["mot"]))


# --- reconnaitre une forme dessinée (étape 5.7) ------------------------------------------------------------------------

def reconnaitre(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Quelle est cette figure ? » sous une forme dessinée par le programme, tournée (« les côtés peuvent être
    obliques » : le programme) : jamais un cas particulier ni le cas général de la réponse parmi les propositions (un
    carré dessiné n'a pas « un rectangle » à côté) ; le triangle rectangle porte le code de l'angle droit."""
    lignes = _lignes("figures", niveau)
    f = rng.choice(lignes)
    rond = f["nom"] in ("disque", "cercle")
    rotation, variante = (0, 0) if rond else (rng.randrange(0, 360, 15), rng.randint(0, 2))
    reponse = f"un {f['nom']}"
    autres = [f"un {a['nom']}" for a in _compatibles(rng, f, lignes)]
    trait = f" : il {f['description']}" if f["description"] != "non demandé" else ""
    return Squelette(
        genre=f"{NOM}.reconnaitre", enonce="Quelle est cette figure ?", reponse=reponse,
        distracteurs=_choix(reponse, autres),
        explication=f"La figure dessinée est {reponse}{trait}.",
        cle=("reconnaitre", f["nom"], rotation, variante), sujet=("figure", f["nom"]),
        figure={"genre": "forme", "nom": f["nom"], "rotation": rotation, "variante": variante})


GENRES = (solides, figures, symetrie, vocabulaire, positions, reconnaitre)
CLASSES_DU_GENRE = {"solides": CYCLE_2, "figures": CYCLE_2, "symetrie": ("CE2",), "vocabulaire": CYCLE_2,
                    "positions": ("CP", "CE1"), "reconnaitre": CYCLE_2}
_S, _G = "maths.{}.solides.{:02d}", "maths.{}.geometrie-plane.{:02d}"
ATTENDUS = {
    "solides": {"CP": tuple(_S.format("cp", i) for i in (1, 2, 3)), "CE1": tuple(_S.format("ce1", i) for i in (1, 2, 3, 4)),
                "CE2": tuple(_S.format("ce2", i) for i in (1, 2, 3, 4))},
    "figures": {"CP": tuple(_G.format("cp", i) for i in (1, 2, 3)), "CE1": tuple(_G.format("ce1", i) for i in (1, 2, 3)),
                "CE2": tuple(_G.format("ce2", i) for i in (1, 2, 3))},
    "symetrie": {"CE2": (_G.format("ce2", 6),)},
    "vocabulaire": {"CP": (_G.format("cp", 3), _S.format("cp", 3)),
                    "CE1": (_G.format("ce1", 1), _G.format("ce1", 7), _S.format("ce1", 3)),
                    "CE2": (_G.format("ce2", 1), _G.format("ce2", 5), _S.format("ce2", 2), _S.format("ce2", 4))},
    "positions": {"CP": ("maths.cp.reperage-espace.01",), "CE1": ("maths.ce1.reperage-espace.01",)},
    "reconnaitre": {"CP": (_G.format("cp", 1), _G.format("cp", 2)), "CE1": (_G.format("ce1", 2),),
                    "CE2": (_G.format("ce2", 2),)},
}
