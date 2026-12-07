"""N4 pour la numération du cycle 2 (lot 5, étape 5.1 ; décision 7 : N4 confirme chaque question calculée).

Des lecteurs ancrés sur des énoncés entiers (« Dans 347, quel est le chiffre des dizaines ? »), qui refont la réponse
**par un autre chemin** que le générateur (procedural/maths/numeration.py) : un nombre écrit en lettres est relu par
un analyseur des mots (« quatre-vingt-dix-neuf » : 4, × 20, + 10, + 9), qui ne partage rien avec la fabrique de
l'écriture en lettres ; une liste rangée est vérifiée paire par paire ; un rang est retrouvé dans la suite affichée.

Mêmes principes que n4_calcul : un énoncé qui n'est pas lu mot pour mot n'est pas reconnu (le lecteur suivant, ou
« à relire ») ; une proposition qu'on ne sait pas lire n'est jamais comptée juste.
"""

import re

from generateur.moteur.validation.n4_calcul import A_RELIRE, Verdict, trancher

N = r"\d{1,3}(?:[   ]\d{3})*"  # un entier, ses milliers séparés par une espace (« 2 391 »)
RANGS = {"unités": 0, "dizaines": 1, "centaines": 2, "milliers": 3}
UNITE_DE = {"unité": 0, "dizaine": 1, "centaine": 2, "millier": 3}


def entier(texte: str) -> int | None:
    texte = texte.strip()
    if not re.fullmatch(N, texte):
        return None
    return int(re.sub(r"[   ]", "", texte))


def entiers(q: dict) -> list[int | None]:
    return [entier(p) for p in q["propositions"]]


def _selon(n: int, q: dict, lues: list, juste, attendu: str) -> Verdict:
    """Les propositions lues (None : illisible) ; `juste` : la valeur attendue, ou une fonction qui dit si une
    proposition lue convient."""
    test = juste if callable(juste) else (lambda v: v == juste)
    justes = [i for i, v in enumerate(lues) if v is not None and test(v)]
    illisibles = [i for i, v in enumerate(lues) if v is None]
    return trancher(n, q, justes, illisibles, attendu)


# --- les nombres en lettres, relus mot à mot ---------------------------------------------------------------------

MOTS = {"zéro": 0, "un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6, "sept": 7, "huit": 8,
        "neuf": 9, "dix": 10, "onze": 11, "douze": 12, "treize": 13, "quatorze": 14, "quinze": 15, "seize": 16,
        "vingt": 20, "vingts": 20, "trente": 30, "quarante": 40, "cinquante": 50, "soixante": 60, "cent": 100,
        "cents": 100, "mille": 1000}


def en_nombre(mots: str) -> int | None:
    """« quatre-mille-six-cent-trente-cinq » → 4635 ; « trente et un » aussi (l'autre écriture : la valeur seule
    compte ici). None si un mot n'est pas un nom de nombre."""
    total, courant, precedent = 0, 0, None
    for mot in re.split(r"[-\s]+", mots.strip().lower()):
        if mot == "et":
            continue
        if mot not in MOTS:
            return None
        v = MOTS[mot]
        if v == 1000:
            total, courant = total + (courant or 1) * 1000, 0
        elif v == 100:
            courant = (courant or 1) * 100  # « deux-cent » : 2 × 100 ; « cent » seul : 100
        elif v == 20 and precedent == "quatre":  # quatre-vingt(s) : 4 × 20
            courant += 80 - 4
        else:
            courant += v
        precedent = mot
    return total + courant


ORDINAUX = {"premier": 1, "première": 1, "second": 2, "seconde": 2}
RACINES = {"quatr": "quatre", "cinqu": "cinq", "neuv": "neuf", "onz": "onze", "douz": "douze", "treiz": "treize",
           "quatorz": "quatorze", "quinz": "quinze", "seiz": "seize", "trent": "trente"}


def rang_de(mot: str) -> int | None:
    """« dix-neuvième » → 19 ; « premier » → 1."""
    mot = mot.lower()
    if mot in ORDINAUX:
        return ORDINAUX[mot]
    if not mot.endswith("ième"):
        return None
    racine = mot[:-4]
    morceaux = racine.split("-")
    morceaux[-1] = RACINES.get(morceaux[-1], morceaux[-1])
    return en_nombre("-".join(morceaux))


# --- les lecteurs ---------------------------------------------------------------------------------------------------

def chiffre_des(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(rf"Dans ({N}), quel est le chiffre des (unités|dizaines|centaines|milliers) \?", enonce)
    if not m:
        return None
    texte, rang = re.sub(r"\D", "", m[1]), RANGS[m[2]]
    if rang >= len(texte):
        return Verdict(A_RELIRE)
    chiffre = int(texte[len(texte) - 1 - rang])
    return _selon(n, q, entiers(q), chiffre, f"le chiffre des {m[2]} de {m[1]} est {chiffre}")


def valeur_du_chiffre(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(rf"Dans ({N}), que vaut le chiffre (\d) \?", enonce)
    if not m:
        return None
    texte = re.sub(r"\D", "", m[1])
    if texte.count(m[2]) != 1:
        return Verdict(A_RELIRE)  # le chiffre apparaît deux fois : lequel ?
    rang = len(texte) - 1 - texte.index(m[2])
    valeur = int(m[2]) * 10 ** rang
    return _selon(n, q, entiers(q), valeur, f"dans {m[1]}, le chiffre {m[2]} vaut {valeur}")


def combien_de(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(rf"Combien de (dizaines|centaines|milliers) y a-t-il dans ({N}) \?", enonce)
    if not m:
        return None
    nombre = entier(m[2]) // 10 ** RANGS[m[1]]
    return _selon(n, q, entiers(q), nombre, f"il y a {nombre} {m[1]} dans {m[2]}")


def parts(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(r"(.+) : quel nombre est-ce \?", enonce)
    if not m:
        return None
    morceaux = re.split(r", | et ", m[1])
    total = 0
    for morceau in morceaux:
        p = re.fullmatch(r"(\d+) (unité|dizaine|centaine|millier)s?", morceau.strip(), re.IGNORECASE)
        if not p:
            return Verdict(A_RELIRE)
        total += int(p[1]) * 10 ** UNITE_DE[p[2].lower()]
    return _selon(n, q, entiers(q), total, f"{m[1]}, c'est {total}")


def _comparaison(texte: str) -> bool | None:
    m = re.fullmatch(rf"({N}) ([<>=]) ({N})", texte.strip())
    if not m:
        return None
    a, b = entier(m[1]), entier(m[3])
    return {"<": a < b, ">": a > b, "=": a == b}[m[2]]


def ecriture_juste(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(rf"Compare ({N}) et ({N}) : quelle écriture est juste \?", enonce)
    if not m:
        return None
    lues = [_comparaison(p) for p in q["propositions"]]
    return _selon(n, q, lues, True, "une seule de ces écritures est vraie")


def _cites(texte: str, lien: str) -> list[int] | None:
    """« 327, 372, 371 ou 362 » (lien : « ou », « et ») → [327, 372, 371, 362]."""
    debut, _, dernier = texte.rpartition(f" {lien} ")
    return _liste(f"{debut}, {dernier}") if debut else None


def extreme(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(rf"Quel est le plus (grand|petit) : ((?:{N}, )*{N} ou {N}) \?", enonce)
    if not m:
        return None
    cites = _cites(m[2], "ou")
    if cites is None or len(set(cites)) != len(cites):
        return Verdict(A_RELIRE)
    cible = max(cites) if m[1] == "grand" else min(cites)
    lues = entiers(q)
    return _selon(n, q, lues, cible, f"le plus {m[1]} est {cible}")


def _liste(texte: str) -> list[int] | None:
    nombres = [entier(t) for t in texte.split(", ")]
    return None if None in nombres or len(nombres) < 2 else nombres


def liste_rangee(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(rf"Range ((?:{N}, )*{N} et {N}) dans l'ordre (croissant|décroissant)\.", enonce)
    if not m:
        return None
    cites = _cites(m[1], "et")
    if cites is None or len(set(cites)) != len(cites):
        return Verdict(A_RELIRE)
    croissant = m[2] == "croissant"
    # les mêmes nombres, chacun une fois, et rangés paire par paire
    rangee = lambda l: sorted(l) == sorted(cites) and all(a < b if croissant else a > b for a, b in zip(l, l[1:]))  # noqa: E731
    lues = [_liste(p) for p in q["propositions"]]
    return _selon(n, q, lues, rangee, f"une seule liste doit ranger {m[1]} dans l'ordre {m[2]}")


def entre(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(rf"Quel nombre est entre ({N}) et ({N}) \?", enonce)
    if not m:
        return None
    a, b = entier(m[1]), entier(m[2])
    return _selon(n, q, entiers(q), lambda v: a < v < b, f"le nombre doit être entre {m[1]} et {m[2]}")


def encadre(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(rf"Encadre ({N}) entre deux (dizaines|centaines|milliers) qui se suivent\.", enonce)
    if not m:
        return None
    x, pas = entier(m[1]), 10 ** RANGS[m[2]]

    def paire(texte: str):
        p = re.fullmatch(rf"({N}) et ({N})", texte.strip())
        return (entier(p[1]), entier(p[2])) if p else None

    lues = [paire(p) for p in q["propositions"]]
    return _selon(n, q, lues, lambda ab: ab[0] % pas == 0 and ab[1] - ab[0] == pas and ab[0] < x < ab[1],
                  f"{m[1]} est entre deux {m[2]} qui se suivent")


def juste_apres_avant(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(rf"Quel nombre vient juste (après|avant) ({N}) \?", enonce)
    if not m:
        return None
    cible = entier(m[2]) + (1 if m[1] == "après" else -1)
    return _selon(n, q, entiers(q), cible, f"juste {m[1]} {m[2]} vient {cible}")


def compte(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(rf"Compte de ({N}) en ({N}) : ((?:{N}, )+{N})… Quel nombre vient ensuite \?", enonce)
    if not m or m[1] != m[2]:
        return None if not m else Verdict(A_RELIRE)
    pas, termes = entier(m[1]), _liste(m[3])
    if termes is None or any(b - a != pas for a, b in zip(termes, termes[1:])):
        return Verdict(A_RELIRE)
    cible = termes[-1] + pas
    return _selon(n, q, entiers(q), cible, f"après {termes[-1]}, en comptant de {pas} en {pas}, vient {cible}")


def en_lettres(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(rf"Comment s'écrit ({N}) en lettres \?", enonce)
    if not m:
        return None
    lues = [en_nombre(p) for p in q["propositions"]]
    return _selon(n, q, lues, entier(m[1]), f"{m[1]} en lettres")


def en_chiffres(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(r"Écris en chiffres : ([a-zàâçéèêëîïôûù-]+)\.", enonce)
    if not m:
        return None
    nombre = en_nombre(m[1])
    if nombre is None:
        return Verdict(A_RELIRE)
    return _selon(n, q, entiers(q), nombre, f"« {m[1]} », c'est {nombre}")


def pair_impair(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(rf"Quel nombre est (pair|impair) : ((?:{N}, )*{N} ou {N}) \?", enonce)
    if not m:
        return None
    cites = _cites(m[2], "ou")
    if cites is None:
        return Verdict(A_RELIRE)
    reste = 0 if m[1] == "pair" else 1
    return _selon(n, q, entiers(q), lambda v: v in cites and v % 2 == reste, f"un seul nombre doit être {m[1]}")


def rang_dans_la_suite(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(rf"Dans la suite ((?:{N}, )+{N}), quel est le ([a-zéè-]+) nombre \?", enonce)
    if not m:
        return None
    termes, r = _liste(m[1]), rang_de(m[2])
    if termes is None or r is None or not 1 <= r <= len(termes):
        return Verdict(A_RELIRE)
    return _selon(n, q, entiers(q), termes[r - 1], f"le {m[2]} nombre de la suite est {termes[r - 1]}")


def file(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(r"Je suis ([a-zéè-]+) dans la file\. Combien de personnes devant moi \?", enonce)
    if not m:
        return None
    r = rang_de(m[1])
    if r is None:
        return Verdict(A_RELIRE)
    return _selon(n, q, entiers(q), r - 1, f"devant le {m[1]}, il y a {r - 1} personnes")


def lettre_du_motif(n: int, q: dict, enonce: str) -> Verdict | None:
    m = re.fullmatch(r"Dans la suite ((?:[A-Z], )+[A-Z])…, quelle est la ([a-zéè-]+) lettre \?", enonce)
    if not m:
        return None
    suite, r = m[1].split(", "), rang_de(m[2])
    periode = next((p for p in range(1, len(suite)) if len(suite) % p == 0 and suite == suite[:p] * (len(suite) // p)
                    and len(suite) // p >= 2), None)
    if r is None or periode is None:
        return Verdict(A_RELIRE)
    cible = suite[(r - 1) % periode]
    lues = [p.strip() if re.fullmatch(r"[A-Z]", p.strip()) else None for p in q["propositions"]]
    return _selon(n, q, lues, cible, f"la {m[2]} lettre est {cible}")


RECONNAISSEURS = (chiffre_des, valeur_du_chiffre, combien_de, parts, ecriture_juste, extreme, liste_rangee, entre,
                  encadre, juste_apres_avant, compte, en_lettres, en_chiffres, pair_impair, rang_dans_la_suite, file,
                  lettre_du_motif)
