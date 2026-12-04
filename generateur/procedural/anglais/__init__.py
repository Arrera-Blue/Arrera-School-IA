"""Les générateurs procéduraux de l'anglais, du CP au CE2 (lot 3 du générateur procédural du cycle 2 :
docs/Generateur-Procedural/lot-3-anglais.md). Le programme de langues vivantes de 2026 (BO n° 12 du 19 mars 2026), en
vigueur au CP depuis la rentrée 2026, au CE1 et au CE2 à la rentrée 2027.

La réponse se calcule (les nombres en lettres, les ordinaux, la date, l'heure ronde) ou se lit dans une **table de
référence relue par l'enseignant** (../tables.py, donnees/anglais/) ; les mauvaises réponses sont de vrais mots anglais,
fausses pour la question (jamais une forme inventée) ; l'explication sort d'une règle. Aucun énoncé n'est écrit par le
modèle. L'énoncé est en français ; **seul l'anglais y est entre guillemets** (« Que veut dire « Tuesday » ? »,
« Comment dit-on mardi en anglais ? ») : la voix anglaise (étape 3.4) saura ce qu'elle lit.

Au CP et au CE1, le programme est tout oral : l'anglais écrit n'y est pas au programme. Les générateurs y servent **à
l'écoute** (étape 3.5, décision 2 du lot 3) : « Écoute. Que veut dire ce mot ? », l'anglais entendu et jamais écrit
(`Squelette.ecoute`), ni dans l'énoncé, ni dans les propositions, ni dans l'explication ; les propositions en français,
que la page lit à voix haute. Les mêmes tables servent au CE2, à l'écrit.

Un générateur dont une table n'est pas relue n'est jamais proposé (procedural.candidats).
"""

import re

from generateur.procedural import sans_accents

MATIERE = "anglais"
CYCLE_2 = ("CP", "CE1", "CE2")
A_L_ECRIT = ("CE2",)  # les classes où l'anglais se lit
A_L_ECOUTE = ("CP", "CE1")  # celles où il s'entend, sans être écrit (étape 3.5)

# les notions de l'anglais qu'aucun générateur ne couvre encore (sans accents, en début de mot) : une demande qui en
# cite une part au modèle. Les thèmes sans table (les fruits seuls, les légumes, les repas, les jouets, la maison, les
# sports, les goûts) ; les animaux que la table ne distingue pas (sauvages, de compagnie, de la mer…) ; les consignes ; ce qui n'est pas un QCM (la prononciation, épeler, chanter) ; les repères
# culturels (décision 6) ; la grammaire du collège.
AUTRES_NOTIONS = re.compile(r"\b(?:fruits?\b|legumes?\b|repas\b|jouets?\b|toys?\b|maison\b|sports?\b|loisirs?|gouts?\b|"
                            r"sauvages?\b|compagnie\b|pets?\b|savane\b|jungle\b|zoo\b|marins?\b|de la mer\b|insectes?\b|"
                            r"consignes?|imperatif|alphabet|epel|verbes?\b|grammaire|preterit|"
                            r"present perfect|pronoms?\b|prononc|chansons?\b|comptines?|fetes?\b|noel\b|halloween|"
                            r"pays\b|drapeaux?\b)")


def _distance(a: str, b: str) -> int:
    """La distance d'édition : le nombre de lettres à ajouter, à retirer ou à changer pour passer de a à b."""
    ligne = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        diagonale, ligne[0] = ligne[0], i
        for j, y in enumerate(b, 1):
            diagonale, ligne[j] = ligne[j], min(ligne[j] + 1, ligne[j - 1] + 1, diagonale + (x != y))
    return ligne[-1]


def ecart(a: str, b: str) -> float:
    """La part des lettres à changer pour passer d'un mot à l'autre (sans accents ni majuscules) : 0 pour le même mot,
    1 pour deux mots sans rien de commun à la même place (« dog » et « chien »)."""
    a, b = sans_accents(a), sans_accents(b)
    return _distance(a, b) / max(len(a), len(b), 1)


def se_devine(anglais: str, francais: str) -> bool:
    """Règle 13 : le mot anglais se devine du mot français, la question se répondrait sans savoir l'anglais. Les trois
    mêmes premières lettres (« January » et « janvier », « grandmother » et « grand-mère ») ; ou moins de la moitié
    des lettres à changer (« April » et « avril », « cat » et « chat »). À la limite (la moitié : « blue » et
    « bleu », « June » et « juin »), la table décide, et le dit."""
    a, f = sans_accents(anglais), sans_accents(francais)
    return a[:3] == f[:3] or ecart(a, f) < 0.5


def se_confondent(a: str, b: str) -> bool:
    """Deux mots anglais qui se ressemblent assez pour que l'explication le signale (« shirt » et « skirt », « red » et
    « green ») ; « playground » et « pen », non."""
    return ecart(a, b) <= 0.6


def se_recoupent(a: str, b: str) -> bool:
    """« pencil » et « pencil case » : l'un est un mot entier de l'autre ; N3 le signalerait (bonne_reponse_contenue)."""
    court, long = sorted((a.lower(), b.lower()), key=len)
    return a.lower() != b.lower() and bool(re.search(rf"(?<!\w){re.escape(court)}(?!\w)", long))


def respecte(ligne: dict, criteres: dict | None) -> bool:
    """La ligne a-t-elle ce que la notion précise demande (« les animaux de la ferme » : ferme, oui) ?"""
    return all(ligne[colonne] in valeurs for colonne, valeurs in (criteres or {}).items())


def generateurs() -> tuple:
    """Les modules de la matière. Import local : le paquet reste léger à charger."""
    from generateur.procedural.anglais import dialogue, mots, nombres
    return (nombres, mots, dialogue)
