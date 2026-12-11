"""Écouter et comparer trois sons fabriqués par le programme, du CP au CE2 (lot 7, étape 7.5 :
docs/Generateur-Procedural/lot-7-education-musicale.md §6.6).

Le programme : « Expérimenter les paramètres du son : intensité, hauteur, timbre, durée » ; « Décrire et comparer des
éléments sonores ». Trois sons sont fabriqués par le programme (moteur/sons.py : des nombres, jamais un enregistrement),
l'élève les écoute et dit lequel est le plus aigu ou le plus grave, le plus fort ou le plus doux, le plus long ou le
plus court ; au CE1, lequel est le plus rapide ou le plus lent (six battements, plus ou moins rapprochés).

Aucune table : la réponse se calcule, et N4 la refait (validation/n4_sons.py). Les sons sont toujours nettement
différents pour une oreille d'enfant (une quinte entre deux hauteurs, un volume triplé, une durée doublée, un écart
entre les battements plus que doublé) ; le timbre, qu'il faudrait comparer entre deux vrais instruments, n'est pas
demandé. Les propositions sont toujours les trois mêmes, dans l'ordre où on entend les sons : le premier, le deuxième,
le troisième son ; la bonne réponse est à chaque place aussi souvent que possible.
"""

import random

from generateur.procedural import Precision, Squelette

NOM, TITRE, NOTION, NIVEAU = "ecoute", "Écouter les sons", "écouter et comparer des sons", "CE1"
MATIERE, NIVEAUX = "education-musicale", ("CP", "CE1", "CE2")
# écouter des sons, jamais « écouter » seul (« écouter une histoire », « bien s'entendre ») ; le générateur `son` les exclut.
# Seulement quand l'enseignant le demande : « le tempo » seul reste au vocabulaire du son, en texte
SUR_DEMANDE = True
MOTS_CLES = ("ecouter des sons", "ecouter les sons", "ecouter un son", "ecouter deux sons", "ecouter trois sons",
             "ecoute des sons", "ecoute les sons", "ecoute musicale", "ecouter le tempo", "ecouter la hauteur",
             "ecouter l'intensite", "ecouter la duree", "a l'oreille", "comparer des sons", "comparer les sons",
             "comparer deux sons", "comparer trois sons", "reconnaitre des sons", "reconnaitre les sons",
             "entendre des sons", "entendre les sons", "sons a ecouter", "sons a comparer")
# les sons d'un mot (la phonologie du CP), l'anglais à l'écoute
EXCLUS = ("dans les mots", "des mots", "du mot", "dans un mot", "syllabe", "lettre", "phonem", "phonolog", "[",
          "anglais", "de la langue", "du francais")

PRECISIONS = (
    Precision(r"aigue?s?|graves?|hauteur", "aigu et grave", ("hauteur",)),
    Precision(r"\bforts?\b|\bdoux\b|intensite", "fort et doux", ("intensite",)),
    Precision(r"\blongs?\b|\bcourts?\b|duree", "long et court", ("duree",)),
    Precision(r"tempo|\blents?\b|rapides?|vitesse", "rapide et lent", ("tempo",)),
)

ORDINAUX = ("le premier son", "le deuxième son", "le troisième son")
# les échelles : trois valeurs nettement différentes (des quintes, un volume triplé, une durée doublée, un écart doublé)
HAUTEURS = (220, 330, 494, 740)
VOLUMES = (0.1, 0.3, 0.9)
DUREES = (0.3, 0.8, 1.8)
ECARTS = (0.15, 0.4, 0.9)
LA, VOLUME, DUREE = 440, 0.7, 0.8
POURQUOI = {"aigu": "c'est le plus haut des trois", "grave": "c'est le plus bas des trois",
            "fort": "c'est celui qu'on entend le plus", "doux": "c'est celui qu'on entend le moins",
            "long": "c'est celui qui dure le plus longtemps", "court": "c'est celui qui dure le moins longtemps",
            "rapide": "ses battements sont les plus rapprochés", "lent": "ses battements sont les plus espacés"}


def _son(frequence=LA, volume=VOLUME, duree=DUREE, battements=1, ecart=0.0) -> dict:
    return {"frequence": frequence, "volume": volume, "duree": duree, "battements": battements, "ecart": ecart}


def _question(genre: str, sons: list[dict], valeurs: list, cible: str, plus_grand: bool) -> Squelette:
    bonne = valeurs.index(max(valeurs) if plus_grand else min(valeurs))
    return Squelette(
        genre=f"{NOM}.{genre}", enonce=f"Écoute les trois sons. Lequel est le plus {cible} ?",
        reponse=ORDINAUX[bonne], distracteurs=tuple(o for i, o in enumerate(ORDINAUX) if i != bonne),
        explication=f"{ORDINAUX[bonne].capitalize()} est le plus {cible} : {POURQUOI[cible]}.",
        cle=(NOM, genre, cible, tuple(valeurs)), sons=tuple(sons),
        equilibre=(ORDINAUX[bonne], ORDINAUX), ordre=ORDINAUX)


def hauteur(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """Le plus aigu ou le plus grave de trois sons (trois hauteurs à une quinte au moins l'une de l'autre)."""
    valeurs = rng.sample(HAUTEURS, 3)
    aigu = rng.random() < 0.5
    return _question("hauteur", [_son(frequence=v) for v in valeurs], valeurs, "aigu" if aigu else "grave", aigu)


def intensite(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """Le plus fort ou le plus doux (la même hauteur, trois volumes)."""
    valeurs = rng.sample(VOLUMES, 3)
    fort = rng.random() < 0.5
    return _question("intensite", [_son(volume=v) for v in valeurs], valeurs, "fort" if fort else "doux", fort)


def duree(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """Le plus long ou le plus court (la même hauteur, trois durées)."""
    valeurs = rng.sample(DUREES, 3)
    long_ = rng.random() < 0.5
    return _question("duree", [_son(duree=v) for v in valeurs], valeurs, "long" if long_ else "court", long_)


def tempo(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """Le plus rapide ou le plus lent : six battements, plus ou moins rapprochés (au CE1, avec le tempo)."""
    valeurs = rng.sample(ECARTS, 3)
    rapide = rng.random() < 0.5
    return _question("tempo", [_son(duree=0.1, battements=6, ecart=v) for v in valeurs], valeurs,
                     "rapide" if rapide else "lent", not rapide)


GENRES = (hauteur, intensite, duree, tempo)
CLASSES_DU_GENRE = {"hauteur": NIVEAUX, "intensite": NIVEAUX, "duree": NIVEAUX, "tempo": ("CE1", "CE2")}
# « Expérimenter les paramètres du son : intensité, hauteur, timbre, durée » (décision 8 du 11/12), et « Lexique
# élémentaire pour décrire la musique : timbre, hauteur, formes simples, intensité, tempo » (écouter, comparer)
ATTENDUS = {g: {c: tuple(f"education-musicale.{c.lower()}.{o}"
                         for o in ("explorer-imaginer-associees.01", "ecouter-comparer-associees.04"))
                for c in CLASSES_DU_GENRE[g]} for g in CLASSES_DU_GENRE}
