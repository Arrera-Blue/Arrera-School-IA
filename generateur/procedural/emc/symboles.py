"""Les symboles de la République, du CP au CE2 (lot 4, étape 4.4 : docs/Generateur-Procedural/lot-4-emc.md §6.4).

Au CP, le drapeau et La Marseillaise (« Identifier le drapeau français ; reconnaitre La Marseillaise ») ; au CE1, les
symboles républicains et la devise (« Identifier les symboles républicains ; comprendre la devise… ») : Marianne, la
fête nationale, qui a écrit La Marseillaise, l'ordre des couleurs ; au CE2, le programme n'y revient que par la devise :
les mêmes questions, en révision, et deux dates (1792, 1880).

Tout se lit dans une table sourcée et relue (donnees/emc/symboles.yaml) : chaque ligne est une question entière, sa
réponse, ses mauvaises réponses (trois sont tirées) et son explication, qui cite la source. Un fait discuté n'est
jamais demandé (le coq, la date où La Marseillaise devint l'hymne national, ce que commémore le 14 juillet) ; une
mauvaise réponse n'est jamais les mêmes couleurs dans un autre ordre. La Marseillaise se reconnait en texte (son nom),
pas à l'écoute (ses enregistrements ont des droits ; la voix de synthèse ne chante pas).
"""

import random

from generateur.procedural import Precision, Retirer, Squelette, distracteurs, tables
from generateur.procedural.emc import CYCLE_2

NOM, TITRE, NOTION, NIVEAU = "symboles", "Les symboles de la République", "les symboles de la République", "CE1"
MATIERE, NIVEAUX = "emc", CYCLE_2
TABLES = ("symboles",)
MOTS_CLES = ("symbole", "drapeau", "tricolore", "marseillaise", "hymne", "devise", "marianne", "14 juillet",
             "fete nationale", "liberte, egalite")
# le drapeau européen, ceux des autres pays ; le sens de la devise, un jugement (décision 2 du 08/12) : au modèle
EXCLUS = ("europe", "drapeaux du monde", "drapeaux des pays", "sens de la devise", "que veut dire", "signifi")

PRECISIONS = (
    Precision(r"drapeaux?|tricolore|bleu,? blanc,? rouge", "le drapeau", ("drapeau",)),
    Precision(r"marseillaise|hymne", "La Marseillaise", ("hymne",)),
    Precision(r"\bdevise\b|liberte,? egalite", "la devise", ("devise",)),
    Precision(r"marianne", "Marianne", ("marianne",)),
    Precision(r"14 juillet|fete nationale", "la fête nationale", ("fete",)),
)


def _lignes(genre: str, niveau: str) -> list[dict]:
    rang = CYCLE_2.index(niveau)
    lignes = [l for l in tables.charger(MATIERE, "symboles").filtrer(genre=genre)
              if CYCLE_2.index(l["classe"]) <= rang]
    if not lignes:
        raise Retirer("pas de question de ce genre dans cette classe")
    return lignes


def _question(genre: str, rng: random.Random, niveau: str) -> Squelette:
    ligne = rng.choice(_lignes(genre, niveau))
    mauvaises = [x.strip() for x in ligne["mauvaises"].split("|")]
    rng.shuffle(mauvaises)
    return Squelette(
        genre=f"{NOM}.{genre}", enonce=ligne["question"], reponse=ligne["reponse"],
        distracteurs=distracteurs(ligne["reponse"], mauvaises),
        explication=ligne["explication"], cle=("symboles", ligne["question"]))  # chaque énoncé est unique (N3)


def drapeau(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """Ses couleurs, son nom (tricolore), le nombre de ses couleurs ; au CE1, la couleur du milieu et celle du mât."""
    return _question("drapeau", rng, niveau)


def hymne(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """Son nom, ce qu'il est ; au CE1, qui l'a écrit ; au CE2, en quelle année."""
    return _question("hymne", rng, niveau)


def symbole(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """De quoi le drapeau et La Marseillaise sont les symboles ; au CE1, reconnaitre un symbole de la République."""
    return _question("symbole", rng, niveau)


def devise(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """Les trois mots, le premier, celui qui manque, où elle est inscrite."""
    return _question("devise", rng, niveau)


def marianne(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """Ce qu'elle représente, son bonnet phrygien, où on la voit."""
    return _question("marianne", rng, niveau)


def fete(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """Le jour de la fête nationale ; au CE2, depuis quelle année."""
    return _question("fete", rng, niveau)


GENRES = (drapeau, hymne, symbole, devise, marianne, fete)
CLASSES_DU_GENRE = {"drapeau": CYCLE_2, "hymne": CYCLE_2, "symbole": CYCLE_2, "devise": ("CE1", "CE2"),
                    "marianne": ("CE1", "CE2"), "fete": ("CE1", "CE2")}
# les objectifs du programme (emc-cp.yaml…) ; au CE2, le programme ne nomme plus les symboles : une révision
_CP, _CE1 = "emc.cp.eleve-republique.{:02d}", "emc.ce1.principes-symboles.{:02d}"
ATTENDUS = {
    "drapeau": {"CP": (_CP.format(1),), "CE1": (_CE1.format(1),)},
    "hymne": {"CP": (_CP.format(2),), "CE1": (_CE1.format(1),)},
    "symbole": {"CP": (_CP.format(1), _CP.format(2)), "CE1": (_CE1.format(1),)},
    "devise": {"CE1": (_CE1.format(3),)},
    "marianne": {"CE1": (_CE1.format(1),)},
    "fete": {"CE1": (_CE1.format(1),)},
}
