"""N4 pour les questions à figure (lot 5, étape 5.7 : moteur/figures.py). La figure est faite de nombres et de noms :
N4 la relit et refait la réponse de son côté (l'heure de l'horloge, le nombre sous la flèche, la valeur des plaques, des
barres et des cubes, le nom de la forme, la fraction coloriée), sans rien prendre au générateur. Une figure d'un autre
genre que celui que l'énoncé annonce reste « à relire »."""

import re
from fractions import Fraction

from generateur.moteur.validation.n4_calcul import A_RELIRE, Verdict
from generateur.moteur.validation.n4_cycle_2 import _heure
from generateur.moteur.validation.n4_numeration import _selon, entiers


def _fraction(texte: str) -> Fraction | None:
    m = re.fullmatch(r"\s*(\d+)\s*/\s*(\d+)\s*", texte)
    return Fraction(int(m[1]), int(m[2])) if m and int(m[2]) else None


def _heure_12(f: dict) -> int:
    return int(f["heures"]) * 60 + int(f["minutes"])


ENONCES = {
    "Quelle heure indique l'horloge ?": ("horloge", lambda f: _heure_12(f),
                                          lambda q: [_heure(p) for p in q["propositions"]]),
    "Quel nombre la flèche montre-t-elle ?": ("droite", lambda f: int(f["debut"]) + int(f["fleche"]) * int(f["pas"]),
                                              entiers),
    "Quel nombre est représenté ?": ("base_dix", lambda f: 100 * f["centaines"] + 10 * f["dizaines"] + f["unites"], entiers),
    "Une barre, c'est 10 cubes. Quel nombre est représenté ?": (
        "base_dix", lambda f: 100 * f["centaines"] + 10 * f["dizaines"] + f["unites"], entiers),
    "Quelle est cette figure ?": ("forme", lambda f: f["nom"],
                                  lambda q: [p.strip().removeprefix("un ").removeprefix("une ") for p in q["propositions"]]),
    "Quelle fraction de la figure est coloriée ?": ("parts", lambda f: Fraction(int(f["coloriees"]), int(f["parts"])),
                                                    lambda q: [_fraction(p) for p in q["propositions"]]),
}


def figure(n: int, q: dict, enonce: str) -> Verdict | None:
    if enonce not in ENONCES:
        return None
    genre, calcul, lire = ENONCES[enonce]
    f = q.get("figure")
    if not isinstance(f, dict) or f.get("genre") != genre:
        return Verdict(A_RELIRE)  # l'énoncé parle d'une figure qui n'est pas là
    attendu = calcul(f)
    return _selon(n, q, lire(q), attendu, f"la figure donne {attendu}")


RECONNAISSEURS = (figure,)
