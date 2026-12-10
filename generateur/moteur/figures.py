"""Les figures dessinées par le programme (lot 5, étape 5.7 : docs/Generateur-Procedural/lot-5-maths-cycle-2.md §9.8 ;
les pastilles d'un mélange de couleurs : lot 6, étape 6.4, docs/Generateur-Procedural/lot-6-arts-plastiques.md).

Une question peut porter une figure (`figure` dans le schéma du QCM) : jamais du dessin, seulement des nombres et des
noms, décrits et bornés par le schéma (une horloge : l'heure et les minutes ; une demi-droite graduée : le début, le pas,
les graduations nommées, la flèche…). Ce module en fait le dessin, en SVG, au moment du rendu : aucune balise ne vient
des données, la page reste sûre et hors ligne. Seul le générateur procédural écrit une figure ; le modèle ne voit jamais
ce champ (generation.schema_de_sortie), et N4 la relit pour refaire la réponse (validation/n4_figures.py).

Le libellé accessible (`aria-label`) dit ce qu'est la figure sans dire la réponse (« Une horloge à aiguilles. », jamais
« 8 h 30 »).
"""

import base64
import math

from markupsafe import Markup

TRAIT, FOND, COULEUR, TEXTE = "#1f2937", "#ffffff", "#bfdbfe", "#1f2937"
LIBELLES = {"horloge": "Une horloge à aiguilles.", "droite": "Une demi-droite graduée, avec une flèche.",
            "base_dix": "Des plaques de cent, des barres de dix et des petits cubes.",
            "forme": "Une figure géométrique.", "parts": "Une figure partagée en parts égales, dont certaines sont coloriées.",
            "melange": "Un mélange de couleurs de peinture : deux pastilles de couleur et leur mélange."}
# les pastilles d'un mélange (lot 6, étape 6.4 : les arts plastiques) : les couleurs de la peinture à l'école (la source
# de la table : cyan, magenta, jaune primaire, et leurs mélanges), chacune toujours avec son nom écrit (un élève
# daltonien lit le nom) ; « ? » : la couleur à trouver, une pastille vide
TEINTES = {"jaune": "#ffe600", "rouge magenta": "#e5007e", "bleu cyan": "#009fe3", "vert": "#3aaa35",
           "orange": "#f39200", "violet": "#7b2c83"}


def _n(x: float) -> str:
    """Un nombre écrit court dans le SVG (2 décimales au plus)."""
    return f"{x:.2f}".rstrip("0").rstrip(".")


def _svg(largeur: float, hauteur: float, genre: str, contenu: list[str]) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {_n(largeur)} {_n(hauteur)}" width="{_n(largeur)}" '
            f'height="{_n(hauteur)}" role="img" aria-label="{LIBELLES[genre]}" class="figure-dessin">'
            + "".join(contenu) + "</svg>")


def _texte(x: float, y: float, texte: str, taille: int = 17) -> str:
    return (f'<text x="{_n(x)}" y="{_n(y)}" font-size="{taille}" text-anchor="middle" dominant-baseline="central" '
            f'fill="{TEXTE}" font-family="Andika, Arial, sans-serif">{texte}</text>')


def _ligne(x1: float, y1: float, x2: float, y2: float, epaisseur: float = 3) -> str:
    return (f'<line x1="{_n(x1)}" y1="{_n(y1)}" x2="{_n(x2)}" y2="{_n(y2)}" stroke="{TRAIT}" '
            f'stroke-width="{_n(epaisseur)}" stroke-linecap="round"/>')


def _ecrire(n: int) -> str:
    """1234 → « 1 234 » (espace fine insécable, comme les énoncés)."""
    return f"{int(n):,}".replace(",", " ")


# --- l'horloge --------------------------------------------------------------------------------------------------------

def horloge(f: dict) -> str:
    h, m = int(f["heures"]), int(f["minutes"])
    c = [f'<circle cx="100" cy="100" r="92" fill="{FOND}" stroke="{TRAIT}" stroke-width="4"/>']
    for i in range(60):  # les graduations des minutes, plus longues aux heures
        a = math.radians(i * 6)
        r1 = 80 if i % 5 == 0 else 85
        c.append(_ligne(100 + r1 * math.sin(a), 100 - r1 * math.cos(a), 100 + 89 * math.sin(a), 100 - 89 * math.cos(a),
                        3 if i % 5 == 0 else 1.2))
    for heure in range(1, 13):
        a = math.radians(heure * 30)
        c.append(_texte(100 + 66 * math.sin(a), 100 - 66 * math.cos(a), str(heure)))
    # la petite aiguille avance avec les minutes (8 h 30 : entre le 8 et le 9) ; la grande montre les minutes
    for angle, longueur, epaisseur in (((h % 12 + m / 60) * 30, 44, 8), (m * 6, 72, 4)):
        a = math.radians(angle)
        c.append(_ligne(100, 100, 100 + longueur * math.sin(a), 100 - longueur * math.cos(a), epaisseur))
    c.append(f'<circle cx="100" cy="100" r="6" fill="{TRAIT}"/>')
    return _svg(200, 200, "horloge", c)


# --- la demi-droite graduée -------------------------------------------------------------------------------------------

def droite(f: dict) -> str:
    debut, pas, n, fleche = int(f["debut"]), int(f["pas"]), int(f["graduations"]), int(f["fleche"])
    ecart, gauche, y = 56, 34, 70
    largeur = gauche + ecart * n + 44
    c = [_ligne(gauche - (14 if debut else 0), y, gauche + ecart * n + 26, y, 3),
         # la pointe : la demi-droite continue
         f'<path d="M{_n(gauche + ecart * n + 34)} {y} l-12 -7 v14 z" fill="{TRAIT}"/>']
    for i in range(n + 1):
        x = gauche + ecart * i
        c.append(_ligne(x, y - 10, x, y + 10, 3))
        if i in f["etiquettes"]:
            c.append(_texte(x, y + 32, _ecrire(debut + i * pas), 21))
    x = gauche + ecart * fleche  # la flèche, au-dessus de la graduation cherchée
    c.append(_ligne(x, 12, x, y - 22, 3))
    c.append(f'<path d="M{_n(x)} {y - 13} l-8 -13 h16 z" fill="{TRAIT}"/>')
    return _svg(largeur, 116, "droite", c)


# --- les plaques, les barres et les cubes -----------------------------------------------------------------------------

def base_dix(f: dict) -> str:
    """Les plaques par rangées de cinq (la figure reste lisible jusqu'à 9 plaques), puis les barres, puis les cubes."""
    cote, haut = 9, 10 * 9  # un petit cube ; la hauteur d'une plaque et d'une barre
    c, teintes = [], ("#fde68a", "#bfdbfe", "#bbf7d0")
    centaines, dizaines, unites = int(f["centaines"]), int(f["dizaines"]), int(f["unites"])
    for k in range(centaines):  # une plaque : 10 × 10 cubes
        rangee, rang = divmod(k, 5)
        x, y = 6 + rang * (haut + 10), 6 + rangee * (haut + 10)
        c.append(f'<rect x="{x}" y="{y}" width="{haut}" height="{haut}" fill="{teintes[0]}" stroke="{TRAIT}" stroke-width="1.5"/>')
        for i in range(1, 10):
            c.append(f'<line x1="{x + i * cote}" y1="{y}" x2="{x + i * cote}" y2="{y + haut}" stroke="{TRAIT}" stroke-width="0.6"/>')
            c.append(f'<line x1="{x}" y1="{y + i * cote}" x2="{x + haut}" y2="{y + i * cote}" stroke="{TRAIT}" stroke-width="0.6"/>')
    x = 6 + (min(centaines, 5) * (haut + 10) + 10 if centaines else 0)
    for _ in range(dizaines):  # une barre : 10 cubes
        c.append(f'<rect x="{x}" y="6" width="{cote}" height="{haut}" fill="{teintes[1]}" stroke="{TRAIT}" stroke-width="1.5"/>')
        for i in range(1, 10):
            c.append(f'<line x1="{x}" y1="{6 + i * cote}" x2="{x + cote}" y2="{6 + i * cote}" stroke="{TRAIT}" stroke-width="0.6"/>')
        x += cote + 7
    if dizaines:
        x += 12
    for k in range(unites):  # les cubes, en colonnes de cinq, posés en bas de la première rangée
        colonne, rang = divmod(k, 5)
        c.append(f'<rect x="{x + colonne * (cote + 5)}" y="{6 + haut - (rang + 1) * (cote + 4) + 4}" width="{cote}" '
                 f'height="{cote}" fill="{teintes[2]}" stroke="{TRAIT}" stroke-width="1.5"/>')
    x += 2 * (cote + 5) if unites else 0
    rangees = max(1, -(-centaines // 5))
    return _svg(max(x + 6, 40), rangees * (haut + 10) + 2, "base_dix", c)


# --- les formes planes ------------------------------------------------------------------------------------------------

# les sommets, autour du centre (0, 0), avant la rotation ; chaque forme a trois variantes de proportions
FORMES = {
    "carré": [[(-50, -50), (50, -50), (50, 50), (-50, 50)]] * 3,
    "rectangle": [[(-x, -y), (x, -y), (x, y), (-x, y)] for x, y in ((72, 36), (64, 30), (75, 42))],
    "triangle": [[(-70, 45), (62, 52), (8, -60)], [(-60, 50), (70, 30), (-20, -62)], [(-72, 30), (55, 55), (40, -58)]],
    "triangle rectangle": [[(-60, 45), (65, 45), (-60, -45)], [(-55, 50), (55, 50), (-55, -60)], [(-70, 40), (60, 40), (-70, -35)]],
    # des diagonales bien différentes : jamais un losange qui passe pour un carré penché
    "losange": [[(0, -y), (x, 0), (0, y), (-x, 0)] for x, y in ((72, 40), (38, 70), (40, 75))],
    # un quadrilatère quelconque : aucun angle à moins de 14° d'un angle droit (il ne passe pas pour un rectangle)
    "quadrilatère": [[(-45, -34), (68, -50), (44, 30), (-60, 60)], [(-41, -60), (40, -33), (72, 60), (-40, 33)],
                     [(-69, -48), (44, -36), (62, 67), (-43, 31)]],
    "pentagone": [[(65 * math.sin(math.radians(72 * k)), -65 * math.cos(math.radians(72 * k))) for k in range(5)]] * 3,
    "hexagone": [[(65 * math.sin(math.radians(60 * k)), -65 * math.cos(math.radians(60 * k))) for k in range(6)]] * 3,
}


def _tourner(points: list[tuple[float, float]], degres: int) -> list[tuple[float, float]]:
    a = math.radians(degres)
    return [(100 + x * math.cos(a) - y * math.sin(a), 100 + x * math.sin(a) + y * math.cos(a)) for x, y in points]


def forme(f: dict) -> str:
    nom = f["nom"]
    if nom in ("disque", "cercle"):  # le disque est plein ; le cercle n'est que le trait
        plein = COULEUR if nom == "disque" else "none"
        return _svg(200, 200, "forme", [f'<circle cx="100" cy="100" r="62" fill="{plein}" stroke="{TRAIT}" stroke-width="4"/>'])
    sommets = _tourner(FORMES[nom][int(f["variante"])], int(f["rotation"]))
    c = [f'<polygon points="{" ".join(f"{_n(x)},{_n(y)}" for x, y in sommets)}" fill="{COULEUR}" stroke="{TRAIT}" '
         f'stroke-width="4" stroke-linejoin="round"/>']
    if nom == "triangle rectangle":  # le code de l'angle droit, au premier sommet
        (ax, ay), (bx, by), (cx, cy) = sommets
        u = ((bx - ax) / math.dist((ax, ay), (bx, by)) * 14, (by - ay) / math.dist((ax, ay), (bx, by)) * 14)
        v = ((cx - ax) / math.dist((ax, ay), (cx, cy)) * 14, (cy - ay) / math.dist((ax, ay), (cx, cy)) * 14)
        coin = [(ax + u[0], ay + u[1]), (ax + u[0] + v[0], ay + u[1] + v[1]), (ax + v[0], ay + v[1])]
        c.append(f'<polyline points="{" ".join(f"{_n(x)},{_n(y)}" for x, y in coin)}" fill="none" stroke="{TRAIT}" stroke-width="2"/>')
    return _svg(200, 200, "forme", c)


# --- les parts coloriées ----------------------------------------------------------------------------------------------

def parts(f: dict) -> str:
    n, k = int(f["parts"]), int(f["coloriees"])
    if f["forme"] == "bande":
        largeur = 300
        pas = largeur / n
        c = [f'<rect x="{_n(10 + i * pas)}" y="10" width="{_n(pas)}" height="60" fill="{COULEUR if i < k else FOND}" '
             f'stroke="{TRAIT}" stroke-width="3"/>' for i in range(n)]
        return _svg(largeur + 20, 80, "parts", c)
    c = []
    for i in range(n):  # un disque, en secteurs égaux à partir du haut
        a1, a2 = math.radians(360 * i / n), math.radians(360 * (i + 1) / n)
        x1, y1 = 100 + 80 * math.sin(a1), 100 - 80 * math.cos(a1)
        x2, y2 = 100 + 80 * math.sin(a2), 100 - 80 * math.cos(a2)
        grand = 1 if a2 - a1 > math.pi else 0
        c.append(f'<path d="M100 100 L{_n(x1)} {_n(y1)} A80 80 0 {grand} 1 {_n(x2)} {_n(y2)} Z" '
                 f'fill="{COULEUR if i < k else FOND}" stroke="{TRAIT}" stroke-width="3" stroke-linejoin="round"/>')
    return _svg(200, 200, "parts", c)


# --- les pastilles d'un mélange de couleurs ----------------------------------------------------------------------

def melange(f: dict) -> str:
    """« jaune + bleu cyan = ? » : trois pastilles, leurs noms dessous, « + » et « = » entre elles."""
    c, pas = [], 150
    for i, nom in enumerate(f["couleurs"]):
        x = 75 + i * pas
        if nom == "?":
            c.append(f'<circle cx="{x}" cy="55" r="40" fill="{FOND}" stroke="{TRAIT}" stroke-width="3" stroke-dasharray="8 6"/>')
            c.append(_texte(x, 55, "?", 34))
        else:
            c.append(f'<circle cx="{x}" cy="55" r="40" fill="{TEINTES[nom]}" stroke="{TRAIT}" stroke-width="3"/>')
            c.append(_texte(x, 120, nom, 17))
        if i < 2:
            c.append(_texte(x + pas / 2, 55, "+" if i == 0 else "=", 34))
    return _svg(450, 140, "melange", c)


DESSINS = {"horloge": horloge, "droite": droite, "base_dix": base_dix, "forme": forme, "parts": parts, "melange": melange}


def svg(figure: dict) -> Markup:
    """Le dessin, à ranger tel quel dans la page : il ne contient que des nombres, des noms fixes et nos balises."""
    return Markup(DESSINS[figure["genre"]](figure))


def libelle(figure: dict) -> str:
    return LIBELLES[figure["genre"]]


def data_uri(figure: dict) -> str:
    """Pour une balise <img> (l'interface de l'enseignant) : une image ne lance aucun script."""
    return "data:image/svg+xml;base64," + base64.b64encode(svg(figure).encode("utf-8")).decode("ascii")
