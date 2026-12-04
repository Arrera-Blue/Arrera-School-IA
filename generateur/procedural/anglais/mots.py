"""Les mots familiers en anglais (lot 3, étape 3.2 : docs/Generateur-Procedural/lot-3-anglais.md §5). Le programme de
langues vivantes de 2026 : reconnaître des mots familiers, « (A1) progressivement sans supports visuels » ; il ne
donne pas de liste de mots, mais des thèmes (« l'enfant et son univers quotidien ») et des exemples (« Head,
shoulders, knees and toes », « My favourite colour is green », « a scarf, mittens and two pairs of socks »).

Une table bilingue par thème, relue par l'enseignant (donnees/anglais/) : les mots du programme d'abord, puis
d'autres mots familiers du thème, le sens en français lu dans le Wiktionnaire. Chaque mot dans les deux sens : « Que
veut dire « dog » ? » → chien ; « Comment dit-on chien en anglais ? » → dog. Les mauvaises réponses viennent de la
même table : d'abord le mot anglais **qui ressemble le plus** à la réponse (shirt et skirt, head et hand, mouse et
horse), la confusion que l'explication signale, si les deux mots se ressemblent vraiment ; puis deux autres mots du thème.

Ce qui n'est jamais demandé (dit dans chaque table : « Écartés ») : un mot qui se devine du français (règle 13 :
orange, cat, chocolate) ; un mot à deux sens (chicken, desk) ; deux mots pour un même sens (scared et afraid) ; un mot
dont le sens change d'un pays à l'autre (rubber, jumper, pants) ; un mot au pluriel d'un côté seulement (scissors et
ciseaux, hair et cheveux) ; deux propositions dont l'une est un mot de l'autre (pencil et pencil case).

Au CP et au CE1, à l'écoute (étape 3.5) : « Écoute. Que veut dire ce mot ? », le mot entendu, jamais écrit → chien.
"""

import random

from generateur.procedural import Precision, Squelette, distracteurs, tables
from generateur.procedural.anglais import A_L_ECOUTE, A_L_ECRIT, CYCLE_2, ecart, respecte, se_confondent, se_recoupent

NOM, TITRE, NOTION, NIVEAU = "mots", "Les mots familiers en anglais", "les mots familiers en anglais", "CE2"
MATIERE, NIVEAUX = "anglais", CYCLE_2  # NIVEAU : la classe par défaut ; NIVEAUX : celles où il s'applique
# un genre par thème, une table par genre (son nom)
TABLES = ("couleurs", "corps", "emotions", "famille", "animaux", "nourriture", "ecole", "meteo", "vetements")
MOTS_CLES = ("vocabulaire", "mots familiers", "lexique", "couleur", "colour", "color", "corps", "body", "emotion",
             "sentiment", "humeur", "feeling", "famille", "family", "animaux", "animal", "la ferme", "farm",
             "nourriture", "aliment", "food", "l'ecole", "materiel", "affaires d'ecole", "affaires de classe",
             "affaires scolaires", "fournitures", "school", "meteo", "temps qu'il fait", "weather",
             "vetement", "habits", "clothes")
# les notions précises (texte sans accents) : un thème chacune
PRECISIONS = (
    Precision(r"\bcouleurs?\b|\bcolou?rs?\b", "les couleurs", ("couleurs",)),
    Precision(r"\bcorps\b|\bbody\b", "le corps", ("corps",)),
    Precision(r"\bemotions?\b|\bsentiments?\b|\bhumeur\b|\bfeelings?\b", "les émotions", ("emotions",)),
    Precision(r"\bfamille\b|\bfamily\b", "la famille", ("famille",)),
    Precision(r"\b(?:animaux|animal)? ?(?:de )?la ferme\b|\bfarm(?: animals?)?\b", "les animaux de la ferme", ("animaux",),
              (("ferme", ("oui",)),)),
    Precision(r"\banimaux\b|\banimals?\b", "les animaux", ("animaux",)),
    Precision(r"\bnourriture\b|\baliments?\b|\balimentation\b|\bfood\b", "la nourriture", ("nourriture",)),
    Precision(r"\bl'ecole\b|\b(?:materiel|affaires|fournitures?)\b(?: scolaires?| de (?:la )?classe| d'ecole)?|\bschool\b",
              "l'école", ("ecole",)),
    Precision(r"\bmeteo\b|\btemps qu'il fait\b|\bweather\b", "la météo", ("meteo",)),
    Precision(r"\bvetements?\b|\bhabits\b|\bclothes\b", "les vêtements", ("vetements",)),
)


def _mot(rng: random.Random, theme: str, niveau: str, criteres: dict | None = None) -> Squelette:
    """« Que veut dire « dog » ? » → chien ; « Comment dit-on chien en anglais ? » → dog ; au CP et au CE1 : « Écoute.
    Que veut dire ce mot ? » → chien. La première mauvaise réponse est le mot anglais le plus proche de la réponse (le
    moins de lettres à changer), à égalité tiré au sort. `criteres` : les animaux de la ferme."""
    lignes = [l for l in tables.charger(MATIERE, theme).lignes if respecte(l, criteres)]
    ligne = rng.choice(lignes)
    en, fr = ligne["anglais"], ligne["francais"]
    autres = [l for l in lignes if l is not ligne
              and not se_recoupent(en, l["anglais"]) and not se_recoupent(fr, l["francais"])]
    rng.shuffle(autres)
    autres.sort(key=lambda l: ecart(en, l["anglais"]))  # un tri stable : à égalité, l'ordre tiré au sort
    piege, reste = autres[0], autres[1:]
    rng.shuffle(reste)
    candidats = [piege] + reste
    if niveau in A_L_ECOUTE:
        return Squelette(genre=f"{NOM}.{theme}", enonce="Écoute. Que veut dire ce mot ?", ecoute=en, reponse=fr,
                         distracteurs=distracteurs(fr, [l["francais"] for l in candidats]),
                         explication=f"Le mot que tu as entendu veut dire {fr}.", cle=(theme, "entendre", en),
                         sujet=(theme, en))
    if rng.random() < 0.5:
        enonce, reponse = f"Que veut dire « {en} » ?", fr
        faux, sens = distracteurs(fr, [l["francais"] for l in candidats]), "comprendre"
    else:
        enonce, reponse = f"Comment dit-on {fr} en anglais ?", en
        faux, sens = distracteurs(en, [l["anglais"] for l in candidats]), "dire"
    explication = f"« {en} » veut dire {fr}."
    if se_confondent(en, piege["anglais"]):
        explication += f" Attention : « {piege['anglais']} », c'est {piege['francais']}."
    return Squelette(genre=f"{NOM}.{theme}", enonce=enonce, reponse=reponse, distracteurs=faux,
                     explication=explication, cle=(theme, sens, en), sujet=(theme, en),
                     propositions_en_anglais=sens == "dire")


# --- les genres : un par thème ---------------------------------------------------------------------------------

def couleurs(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """red, green, yellow… (sans orange : transparent)."""
    return _mot(rng, "couleurs", niveau)


def corps(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """head, shoulder, knee, toe… (la comptine du programme)."""
    return _mot(rng, "corps", niveau)


def emotions(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """happy, sad, angry, tired, scared, shy, worried."""
    return _mot(rng, "emotions", niveau)


def famille(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """mother, father, sister, brother, aunt."""
    return _mot(rng, "famille", niveau)


def animaux(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """dog, rabbit, bird… (sans cat : transparent) ; ceux de la ferme, quand la demande le dit."""
    return _mot(rng, "animaux", niveau, criteres)


def nourriture(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """apple, pear, bread, milk…"""
    return _mot(rng, "nourriture", niveau)


def ecole(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """pen, pencil, ruler, schoolbag, playground…"""
    return _mot(rng, "ecole", niveau)


def meteo(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """sunny, rainy, windy, cloudy, snowy ; hot, cold."""
    return _mot(rng, "meteo", niveau)


def vetements(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """scarf, mitten, sock, shoe… (sans jumper : son sens change d'un pays à l'autre)."""
    return _mot(rng, "vetements", niveau)


GENRES = (couleurs, corps, emotions, famille, animaux, nourriture, ecole, meteo, vetements)
# les vêtements, au CE2 seulement ((A1), « Mr Wolf ») ; la météo, dès le CE1 (« How's the weather? ») ; les autres, dès
# le CP (la famille aussi : « famille et environnement immédiat » y est au programme)
CLASSES_DU_GENRE = {g.__name__: CYCLE_2 for g in GENRES} | {"meteo": ("CE1", "CE2"), "vetements": A_L_ECRIT}
# au CE2 : reconnaître des mots familiers, à l'oral (CO) et à l'écrit (CE), « (A1) progressivement sans supports
# visuels » ; les champs lexicaux « qui permettent de parler de soi, de sa sphère immédiate »
DU_VOCABULAIRE = ("anglais.ce2.mots-familiers.02", "anglais.ce2.mots-familiers.09", "anglais.ce2.suivre-histoire.06",
                  "anglais.ce2.mots-ecrits.01", "anglais.ce2.mots-ecrits.03", "anglais.ce2.mots-ecrits.06",
                  "anglais.ce2.informations-ecrits.05")
# au CP et au CE1, à l'écoute : la même compréhension de l'oral
A_L_ORAL = {"CP": ("anglais.cp.mots-familiers.02", "anglais.cp.mots-familiers.08", "anglais.cp.suivre-histoire.06"),
            "CE1": ("anglais.ce1.mots-familiers.02", "anglais.ce1.mots-familiers.09", "anglais.ce1.suivre-histoire.06")}
ATTENDUS = {g.__name__: {c: {**A_L_ORAL, "CE2": DU_VOCABULAIRE}[c] for c in CLASSES_DU_GENRE[g.__name__]}
            for g in GENRES}
