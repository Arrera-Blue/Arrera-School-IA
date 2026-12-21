"""Le vocabulaire du son, du CP au CE2 (lot 7, étape 7.4 : docs/Generateur-Procedural/lot-7-education-musicale.md §6.5).

Le programme nomme ce vocabulaire : « fort, doux, aigu, grave, faux, juste » ; « timbre, hauteur, intensité, tempo » ;
« intensité, durée, hauteur, timbre » ; « voix parlée/chantée ». Au CP, les contraires (aigu et grave, fort et doux,
long et court, juste et faux) ; au CE1, les paramètres (la hauteur, l'intensité, la durée) et le tempo ; au CE2, le
timbre et les quatre qualités d'un son.

Tout se lit dans une table sourcée et relue (donnees/education-musicale/son.yaml : les définitions du TLFi, le
programme) : chaque ligne est une question entière ; une mauvaise réponse vient d'un autre paramètre (« fort » face à la
hauteur), jamais un synonyme de la réponse. Les sons eux-mêmes (aigu ou grave à l'oreille) viendront à l'étape 7.5.
"""

import random

from generateur.procedural.education_musicale.ecoute import MOTS_CLES as _ECOUTE
from generateur.procedural import Precision, Squelette, lecture_de_table
from generateur.procedural.education_musicale import CYCLE_2

NOM, TITRE, NOTION, NIVEAU = "son", "Le son", "le vocabulaire du son", "CE1"
MATIERE, NIVEAUX = "education-musicale", CYCLE_2
TABLES = ("son",)
MOTS_CLES = ("aigu", "grave", "fort et doux", "doux et fort", "intensite", "hauteur", "duree", "tempo", "timbre",
             "juste", "faux", "voix", "parametres du son", "qualites du son", "vocabulaire du son",
             "vocabulaire musical", "vocabulaire de la musique",
             # « son » et « lent » : des mots entiers, jamais dans « conjugaison », « chanson », « saison » ni
             # « excellent » (la demande sans matière les cherchait partout ; trouvé au lot 8)
             "le son", "un son", "du son", "des sons", "les sons", "sons ", " lent", "rapide")
# les familles d'instruments : leur générateur (« le timbre des instruments » reste ici)
# écouter des sons : le générateur `ecoute` (les sons fabriqués, étape 7.5)
EXCLUS = ("instruments de musique", "familles d'instruments", "instruments a ", "instrument a ", *_ECOUTE)

PRECISIONS = (
    Precision(r"aigue?s?|graves?|hauteur", "aigu et grave", ("hauteur",)),
    Precision(r"\bforts?\b|\bdoux\b|intensite", "fort et doux", ("intensite",)),
    Precision(r"\blongs?\b|\bcourts?\b|duree", "long et court", ("duree",)),
    Precision(r"tempo|\blents?\b|rapides?|vitesse", "le tempo", ("tempo",)),
    Precision(r"timbre|parametres|qualites", "les paramètres du son", ("parametres",)),
    Precision(r"voix|juste|faux|chant", "la voix", ("voix",)),
)


def _question(genre: str, rng: random.Random, niveau: str) -> Squelette:
    return lecture_de_table.question(MATIERE, "son", NOM, genre, rng, niveau)


def hauteur(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """Aigu et grave : haut et bas, le contraire, le haut et le bas de l'échelle ; au CE1, le mot qui dit la hauteur."""
    return _question("hauteur", rng, niveau)


def intensite(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """Fort et doux ; au CE1, le mot qui dit l'intensité."""
    return _question("intensite", rng, niveau)


def duree(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """Long et court ; au CE1, le mot qui dit la durée."""
    return _question("duree", rng, niveau)


def tempo(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """La vitesse d'une musique : rapide, lente."""
    return _question("tempo", rng, niveau)


def parametres(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """La hauteur, l'intensité, la durée ; au CE2, le timbre et les quatre qualités d'un son."""
    return _question("parametres", rng, niveau)


def voix(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """La voix parlée et chantée, juste et faux."""
    return _question("voix", rng, niveau)


GENRES = (hauteur, intensite, duree, tempo, parametres, voix)
CLASSES_DU_GENRE = {"hauteur": CYCLE_2, "intensite": CYCLE_2, "duree": CYCLE_2, "voix": CYCLE_2,
                    "tempo": ("CE1", "CE2"), "parametres": ("CE1", "CE2")}
# les objectifs du programme (education-musicale-cp.yaml…) : un programme de cycle, les mêmes libellés dans les trois
# classes ; « Éléments de vocabulaire liés aux paramètres du son », « Lexique élémentaire pour décrire la musique »
# (le tempo), « Éléments de vocabulaire concernant l'usage musical de la voix »
# (le tempo, le timbre), « Éléments de vocabulaire concernant l'usage musical de la voix : fort, doux, aigu, grave, faux,
# juste », « Les principaux registres vocaux : voix parlée/chantée, aigu, grave »
_PARAMETRES, _LEXIQUE = "explorer-imaginer-associees.04", "ecouter-comparer-associees.04"
_VOIX, _REGISTRES = "chanter-associees.09", "chanter-associees.06"
_OBJECTIFS = {"hauteur": (_PARAMETRES, _VOIX, _REGISTRES), "intensite": (_PARAMETRES, _VOIX), "duree": (_PARAMETRES,),
              "parametres": (_PARAMETRES, _LEXIQUE), "tempo": (_LEXIQUE,), "voix": (_VOIX, _REGISTRES)}
ATTENDUS = {g: {c: tuple(f"education-musicale.{c.lower()}.{o}" for o in objectifs) for c in CLASSES_DU_GENRE[g]}
            for g, objectifs in _OBJECTIFS.items()}
