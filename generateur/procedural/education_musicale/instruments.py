"""Les familles d'instruments, au CE1 et au CE2 (lot 7, étape 7.4 : docs/Generateur-Procedural/lot-7-education-musicale.md
§6.5).

Le programme ne nomme pas les familles d'instruments ; il parle de « Diversité des matériaux sonores » et de « petites
percussions » (décision 2 du 11/12 : avec une source). Au CE1, les familles (à cordes, à vent, à percussion) et comment
on joue de quelques instruments (souffler, frotter un archet, pincer, frapper avec des baguettes) ; au CE2, d'autres
instruments, la matière, le rôle des percussions.

Tout se lit dans une table sourcée et relue (donnees/education-musicale/instruments.yaml : les définitions du TLFi) ;
jamais le piano (à cordes et frappé : sa famille se discute), jamais « on frappe toujours une percussion » (les maracas
s'agitent).
"""

import random

from generateur.procedural import Precision, Squelette, lecture_de_table

NOM, TITRE, NOTION, NIVEAU = "instruments", "Les instruments de musique", "les familles d'instruments", "CE1"
MATIERE, NIVEAUX = "education-musicale", ("CE1", "CE2")
TABLES = ("instruments",)
MOTS_CLES = ("instrument", "violon", "guitare", "flute", "trompette", "tambour", "harpe", "clarinette", "xylophone",
             "violoncelle", "cymbale", "maracas", "percussion", "orchestre")
# le timbre : le vocabulaire du son (« le timbre des instruments »)
EXCLUS = ("timbre",)

PRECISIONS = (
    Precision(r"familles?|cordes|\bvent\b|percussions?", "les familles d'instruments", ("familles",)),
    Precision(r"comment (?:on )?(?:en )?joue|jouer d|archet|baguettes?|souffle", "comment on en joue", ("jeu",)),
)


def _question(genre: str, rng: random.Random, niveau: str) -> Squelette:
    return lecture_de_table.question(MATIERE, "instruments", NOM, genre, rng, niveau)


def familles(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """À cordes, à vent, à percussion : la famille d'un instrument, l'instrument d'une famille."""
    return _question("familles", rng, niveau)


def jeu(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """Souffler, frotter un archet, pincer, frapper avec des baguettes, agiter ; la matière ; le rôle des percussions."""
    return _question("jeu", rng, niveau)


GENRES = (familles, jeu)
# « Diversité des matériaux sonores » (décision 8 du 11/12)
ATTENDUS = {g.__name__: {c: (f"education-musicale.{c.lower()}.explorer-imaginer-associees.06",) for c in NIVEAUX}
            for g in GENRES}
