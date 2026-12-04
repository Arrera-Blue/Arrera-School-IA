"""Lot 3, étape 3.2 : les mots familiers en anglais (generateur/procedural/anglais/mots.py ;
docs/Generateur-Procedural/lot-3-anglais.md §5) — les 9 tables (relues ici par un autre chemin : les mots écrits dans
le test), la règle 13 (le mot qui se devine du français), la même pour toutes les tables de l'anglais ; chaque genre
juste par construction ; rien de ce qui n'est jamais demandé ; l'aiguillage ; un exercice de bout en bout."""

import random
import re
import shutil

import pytest
import yaml

from generateur import procedural
from generateur.moteur import analyse, config, generation, registre
from generateur.moteur.validation import n3_pedagogie
from generateur.moteur.validation.n2_schema import valider
from generateur.procedural import tables
from generateur.procedural.anglais import ecart, se_devine, se_recoupent
from generateur.procedural.anglais import mots as mt

TIRAGES = 300

# l'autre chemin : les mots validés, écrits ici sans la table
VOCABULAIRE = {
    "couleurs": {"red": "rouge", "green": "vert", "yellow": "jaune", "black": "noir", "white": "blanc", "pink": "rose",
                 "purple": "violet", "brown": "marron"},
    "corps": {"head": "tête", "shoulder": "épaule", "knee": "genou", "toe": "orteil", "eye": "œil", "ear": "oreille",
              "mouth": "bouche", "nose": "nez", "hand": "main", "foot": "pied", "arm": "bras", "leg": "jambe",
              "finger": "doigt", "neck": "cou", "tooth": "dent"},
    "emotions": {"happy": "heureux", "sad": "triste", "angry": "fâché", "tired": "fatigué", "scared": "effrayé",
                 "shy": "timide", "worried": "inquiet"},
    "famille": {"mother": "mère", "father": "père", "sister": "sœur", "brother": "frère", "aunt": "tante"},
    "animaux": {"dog": "chien", "rabbit": "lapin", "bird": "oiseau", "fish": "poisson", "cow": "vache", "pig": "cochon",
                "horse": "cheval", "sheep": "mouton", "duck": "canard", "hen": "poule", "mouse": "souris",
                "bear": "ours", "frog": "grenouille", "monkey": "singe", "snake": "serpent", "goat": "chèvre",
                "fox": "renard", "wolf": "loup"},
    "nourriture": {"apple": "pomme", "pear": "poire", "strawberry": "fraise", "cherry": "cerise", "plum": "prune",
                   "pineapple": "ananas", "lemon": "citron", "bread": "pain", "milk": "lait", "cheese": "fromage",
                   "egg": "œuf", "cake": "gâteau", "water": "eau", "butter": "beurre", "honey": "miel",
                   "meat": "viande", "jam": "confiture"},
    "ecole": {"pen": "stylo", "pencil": "crayon", "ruler": "règle", "book": "livre", "schoolbag": "cartable",
              "pencil case": "trousse", "glue stick": "bâton de colle", "playground": "cour de récréation"},
    "meteo": {"sunny": "ensoleillé", "rainy": "pluvieux", "windy": "venteux", "cloudy": "nuageux", "snowy": "neigeux",
              "hot": "chaud", "cold": "froid"},
    "vetements": {"scarf": "écharpe", "mitten": "moufle", "sock": "chaussette", "hat": "chapeau", "shoe": "chaussure",
                  "coat": "manteau", "dress": "robe", "skirt": "jupe", "shirt": "chemise", "glove": "gant"},
}
# ce qui n'est jamais demandé (§3, §11.3) : transparents, à deux sens, deux mots pour un sens, le sens qui change d'un
# pays à l'autre, au pluriel d'un côté seulement
JAMAIS = {"orange", "cat", "hamster", "tiger", "chocolate", "banana", "chicken", "owl", "penguin", "desk", "teacher",
          "afraid", "rubber", "eraser", "jumper", "sweater", "pants", "trousers", "biscuit", "cookie", "sweets", "candy",
          "mum", "mom", "scissors", "hair", "grapes", "back", "son", "daughter", "grandmother", "blue", "grey"}
FERME = {"cow", "horse", "sheep", "goat", "pig", "hen", "rabbit", "duck"}
NOMBRES_FR = {1: "un", 2: "deux", 3: "trois", 4: "quatre", 5: "cinq", 6: "six", 7: "sept", 8: "huit", 9: "neuf",
              10: "dix", 11: "onze", 12: "douze", 13: "treize", 14: "quatorze", 15: "quinze", 16: "seize",
              17: "dix-sept", 18: "dix-huit", 19: "dix-neuf", 20: "vingt", 30: "trente", 40: "quarante",
              50: "cinquante", 60: "soixante", 70: "soixante-dix", 80: "quatre-vingts", 90: "quatre-vingt-dix",
              100: "cent"}


def nombre_de_mots(texte: str) -> int:
    return len([t for t in texte.split() if re.search(r"\w", t)])


AUTRE = {"enonce": "Que veut dire « hello » ?", "propositions": ["bonjour", "merci", "au revoir"],
         "index_correct": 0, "explication": "« hello » veut dire bonjour."}


@pytest.fixture
def relues(tmp_path, monkeypatch):
    copie = tmp_path / "donnees"
    shutil.copytree(tables.DOSSIER, copie)
    monkeypatch.setattr(tables, "DOSSIER", copie)
    for matiere, nom in tables.lister():
        tables.relire(matiere, nom, "Essai")
    return copie


@pytest.fixture
def dossiers(tmp_path, monkeypatch):
    vrai_chemin = config.chemin
    monkeypatch.setattr(config, "chemin", lambda nom: vrai_chemin(nom) if nom == "types" else tmp_path / nom)
    return tmp_path


# --- la règle 13, la même pour toutes les tables de l'anglais ------------------------------------------------

@pytest.mark.parametrize("anglais, francais, devine", [
    ("orange", "orange", True), ("January", "janvier", True), ("grandmother", "grand-mère", True),
    ("chocolate", "chocolat", True), ("April", "avril", True), ("cat", "chat", True), ("May", "mai", True),
    ("dog", "chien", False), ("Monday", "lundi", False), ("six", "six", True), ("seven", "sept", False),
    # à la limite (la moitié des lettres changent) : la table décide
    ("mouth", "bouche", False), ("June", "juin", False), ("blue", "bleu", False)])
def test_la_regle_13(anglais, francais, devine):
    assert se_devine(anglais, francais) is devine


def test_la_regle_13_est_celle_des_tables_de_3_1():
    calendrier = tables.charger("anglais", "calendrier")
    assert all((l["transparent"] == "oui") == se_devine(l["anglais"], l["francais"]) for l in calendrier.lignes)
    nombres = tables.charger("anglais", "nombres")
    assert all((l["transparent"] == "oui") == se_devine(l["cardinal"], NOMBRES_FR[l["nombre"]]) for l in nombres.lignes)


# --- les tables -------------------------------------------------------------------------------------------

def test_les_tables_sont_celles_relues():
    assert mt.TABLES == tuple(VOCABULAIRE) == tuple(g.__name__ for g in mt.GENRES)
    for theme, mots in VOCABULAIRE.items():
        assert {l["anglais"]: l["francais"] for l in tables.charger("anglais", theme).lignes} == mots, theme
    # le bétail et la basse-cour, selon Wikipédia (critère de fin du lot 3)
    assert {l["anglais"] for l in tables.charger("anglais", "animaux").filtrer(ferme="oui")} == FERME


def test_aucun_mot_jamais_demande():
    tous_en = [en for mots in VOCABULAIRE.values() for en in mots]
    tous_fr = [fr for mots in VOCABULAIRE.values() for fr in mots.values()]
    assert len(tous_en) == len(set(tous_en)) and len(tous_fr) == len(set(tous_fr))  # un mot par sens, un sens par mot
    for theme, mots in VOCABULAIRE.items():
        assert len(mots) >= 5, theme  # la bonne réponse et 3 mauvaises, même quand une proposition est écartée
        for en, fr in mots.items():
            assert not se_devine(en, fr), en  # règle 13
            assert en not in JAMAIS, en
            assert en == en.lower() and not re.match(r"(?:a|an|the) ", en)  # sans article
            assert not re.match(r"(?:le|la|les|un|une|des) |l'", fr), fr


# --- chaque genre, juste par construction -------------------------------------------------------------------

@pytest.mark.parametrize("theme", list(VOCABULAIRE))
def test_chaque_genre(theme):
    genre, mots = getattr(mt, theme), VOCABULAIRE[theme]
    francais = {fr: en for en, fr in mots.items()}
    rng, vus = random.Random(f"tests-anglais-mots-{theme}"), set()
    for _ in range(TIRAGES):
        s = genre(rng, "CE2")
        assert nombre_de_mots(s.enonce) <= 12, s.enonce
        assert len({s.reponse, *s.distracteurs}) == 4, s
        # la réponse retrouvée depuis l'énoncé seul ; seul l'anglais est entre guillemets
        if m := re.fullmatch(r"Que veut dire « ([a-z ]+) » \?", s.enonce):
            en = m[1]
            assert s.reponse == mots[en] and all(d in francais and d != mots[en] for d in s.distracteurs)
            proches = [francais[d] for d in s.distracteurs]
        else:
            fr = re.fullmatch(r"Comment dit-on ([^«»]+) en anglais \?", s.enonce)[1]
            en = francais[fr]
            assert s.reponse == en and all(d in mots and d != en for d in s.distracteurs)
            proches = list(s.distracteurs)
        # jamais deux propositions dont l'une est un mot de l'autre (pencil et pencil case)
        assert not any(se_recoupent(en, d) or se_recoupent(mots[en], mots[d]) for d in proches)
        # la première mauvaise réponse : le mot anglais le plus proche, celui que l'explication signale
        possibles = [x for x in mots if x != en and not se_recoupent(en, x) and not se_recoupent(mots[en], mots[x])]
        assert ecart(en, proches[0]) == min(ecart(en, x) for x in possibles)
        attention = f" Attention : « {proches[0]} », c'est {mots[proches[0]]}." if ecart(en, proches[0]) <= 0.6 else ""
        assert s.explication == f"« {en} » veut dire {mots[en]}.{attention}"
        q = procedural.question(s, s.enonce, rng)
        instance = {"type": "qcm", "titre": "Essai", "matiere": "anglais", "niveau": "CE2", "notion": "essai",
                    "questions": [q, AUTRE]}
        assert [c.message for c in n3_pedagogie.verifier(instance) if c.bloquant] == [], s
        vus.add(s.cle)
    assert len(vus) == 2 * len(mots)  # chaque mot, dans les deux sens


# --- l'aiguillage, et un exercice de bout en bout ------------------------------------------------------------

@pytest.mark.parametrize("demande, generateur", [
    ({"notion": "les couleurs en anglais", "matiere": "anglais", "niveau": "CE2"}, "mots"),
    ({"notion": "les animaux en anglais", "matiere": "anglais", "niveau": "CE2"}, "mots"),
    ({"notion": "les parties du corps en anglais", "matiere": "anglais", "niveau": "CE2"}, "mots"),
    ({"notion": "le vocabulaire de la famille en anglais", "matiere": "anglais", "niveau": "CE2"}, "mots"),
    ({"notion": "la météo en anglais", "matiere": "anglais", "niveau": "CE2"}, "mots"),
    ({"notion": "english colours", "matiere": "anglais", "niveau": "CE2"}, "mots"),
    ({"attendu": "anglais.ce2.mots-familiers.02", "matiere": "anglais", "niveau": "CE2"}, "mots"),
    ({"attendu": "anglais.ce2.mots-ecrits.01", "matiere": "anglais", "niveau": "CE2"}, "mots"),
    # les nombres restent aux nombres
    ({"attendu": "anglais.ce2.mots-familiers.01", "matiere": "anglais", "niveau": "CE2"}, "nombres"),
    # ce que le générateur ne fait pas : au modèle
    ({"notion": "les nombres et les couleurs en anglais", "matiere": "anglais", "niveau": "CE2"}, None),
    ({"notion": "les fruits en anglais", "matiere": "anglais", "niveau": "CE2"}, None),
    ({"notion": "les animaux et les fêtes en anglais", "matiere": "anglais", "niveau": "CE2"}, None),
    ({"notion": "saluer en anglais", "matiere": "anglais", "niveau": "CE2"}, "dialogue"),  # le dialogue : étape 3.3
    # le CP et le CE1 : à l'écoute (étape 3.5, test_anglais_ecoute.py) ; le collège : rien
    ({"notion": "les couleurs en anglais", "matiere": "anglais", "niveau": "CP"}, "mots"),
    ({"notion": "les animaux en anglais", "matiere": "anglais", "niveau": "CE1"}, "mots"),
    ({"notion": "les vêtements en anglais", "matiere": "anglais", "niveau": "5e"}, None),
    # le corps humain des sciences reste aux sciences
    ({"notion": "le corps humain", "matiere": "sciences-et-technologie", "niveau": "CP"}, "corps"),
])
def test_l_aiguillage(relues, demande, generateur):
    assert procedural.aiguiller(demande) == generateur


def test_de_la_phrase_de_l_enseignant_au_generateur(relues):
    requete = analyse.analyser("les couleurs en anglais pour des CE2").requete
    assert procedural.aiguiller(requete) == "mots"
    assert {g.__name__ for g in procedural.selection(mt, requete, "CE2").genres} == {"couleurs"}


def test_jamais_propose_tant_que_ses_tables_ne_sont_pas_relues(relues):
    relectures = dict(tables.relectures())
    del relectures["anglais/meteo"]  # une seule des 9 tables
    (relues / "relectures.yaml").write_text(yaml.safe_dump(relectures, allow_unicode=True), encoding="utf-8")
    assert procedural.aiguiller({"notion": "les couleurs en anglais", "matiere": "anglais", "niveau": "CE2"}) is None


@pytest.mark.parametrize("notion, genres", [
    ("les couleurs", {"couleurs"}), ("le corps", {"corps"}), ("les émotions", {"emotions"}),
    ("la famille", {"famille"}), ("les animaux", {"animaux"}), ("la nourriture", {"nourriture"}),
    ("le matériel de l'école", {"ecole"}), ("la météo", {"meteo"}), ("les vêtements", {"vetements"}),
    ("les animaux et les couleurs", {"animaux", "couleurs"}), ("le vocabulaire", set(VOCABULAIRE))])
def test_les_notions_precises(relues, notion, genres):
    assert {g.__name__ for g in procedural.selection(mt, {"notion": notion}, "CE2").genres} == genres


def test_un_exercice_genere_de_bout_en_bout(relues, dossiers):
    demande = {"type": "qcm", "matiere": "anglais", "niveau": "CE2", "notion": "les mots familiers en anglais",
               "nb_questions": 12}
    instance = generation.generer(demande, "qcm", "maquette", mode="procedural", graine=7)
    valider(instance, registre.charger("qcm").schema, meta_autorise=True)
    meta = instance["meta"]
    assert (meta["origine"], meta["generateur"]) == ("procedural", "mots") and meta["validation"]["n3"]
    assert set(meta["tables"]) == {f"anglais/{t}" for t in VOCABULAIRE}
    assert instance["matiere"] == "anglais" and len(instance["questions"]) == 12
    assert {q["genre"].split(".")[1] for q in meta["questions"]} == set(VOCABULAIRE)
    assert len({q["enonce"] for q in instance["questions"]}) == 12


@pytest.mark.parametrize("notion", ["les couleurs en anglais", "la famille en anglais"])
def test_un_seul_theme_donne_assez_de_questions_differentes(relues, dossiers, notion):
    demande = {"type": "qcm", "matiere": "anglais", "niveau": "CE2", "notion": notion, "nb_questions": 10}
    instance = generation.generer(demande, "qcm", "maquette", mode="procedural", graine=3)
    assert instance["meta"]["generateur"] == "mots"
    assert len({q["enonce"] for q in instance["questions"]}) == 10
