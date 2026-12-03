"""Lot 3, étape 3.1 : les nombres et le temps en anglais (generateur/procedural/anglais/ ;
docs/Generateur-Procedural/lot-3-anglais.md §4) — les tables, chaque genre juste par construction (la réponse
retrouvée depuis l'énoncé seul, par un autre chemin : les mots anglais relus ici, sans la table), rien de ce qui n'est
jamais demandé, l'aiguillage, un exercice de bout en bout."""

import calendar
import random
import re
import shutil

import pytest

from generateur import procedural
from generateur.moteur import analyse, config, generation, registre
from generateur.moteur.validation import n3_pedagogie
from generateur.moteur.validation.n2_schema import valider
from generateur.procedural import tables
from generateur.procedural.anglais import nombres as nb

TIRAGES = 300

# l'autre chemin : les mots anglais, écrits ici sans la table
UNITES = ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
DIX_A_DIX_NEUF = ["ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen",
                  "nineteen"]
DIZAINES = ["twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
ORDINAUX = ["first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth", "eleventh",
            "twelfth", "thirteenth", "fourteenth", "fifteenth", "sixteenth", "seventeenth", "eighteenth", "nineteenth"]
JOURS = {"Monday": "lundi", "Tuesday": "mardi", "Wednesday": "mercredi", "Thursday": "jeudi", "Friday": "vendredi",
         "Saturday": "samedi", "Sunday": "dimanche"}
MOIS = {"January": "janvier", "February": "février", "March": "mars", "April": "avril", "May": "mai", "June": "juin",
        "July": "juillet", "August": "août", "September": "septembre", "October": "octobre", "November": "novembre",
        "December": "décembre"}
TRANSPARENTS = {"January", "March", "April", "May", "September", "October", "November", "December"}
ANGLAIS = set(UNITES + DIX_A_DIX_NEUF + DIZAINES + ORDINAUX + list(JOURS) + list(MOIS)) | {
    "the", "of", "It's", "o'clock", "one", "hundred", "twentieth", "thirtieth", "hello"}


def lire_nombre(mot: str) -> int:
    """« forty-two » → 42, sans la table."""
    if mot == "one hundred":
        return 100
    if mot in UNITES:
        return UNITES.index(mot) + 1
    if mot in DIX_A_DIX_NEUF:
        return DIX_A_DIX_NEUF.index(mot) + 10
    if mot in DIZAINES:
        return (DIZAINES.index(mot) + 2) * 10
    dizaine, unite = mot.split("-")
    assert dizaine in DIZAINES and unite in UNITES, mot
    return (DIZAINES.index(dizaine) + 2) * 10 + UNITES.index(unite) + 1


def lire_ordinal(mot: str) -> int:
    """« twenty-third » → 23, sans la table."""
    if mot in ORDINAUX:
        return ORDINAUX.index(mot) + 1
    if mot in ("twentieth", "thirtieth"):
        return 20 if mot == "twentieth" else 30
    dizaine, unite = mot.split("-")
    assert dizaine in ("twenty", "thirty") and unite in ORDINAUX[:9], mot
    return (DIZAINES.index(dizaine) + 2) * 10 + ORDINAUX.index(unite) + 1


def nombre_de_mots(texte: str) -> int:
    return len([t for t in texte.split() if re.search(r"\w", t)])


def entre_guillemets(texte: str) -> list[str]:
    return re.findall(r"« ([^»]*) »", texte)


# N3 demande au moins deux questions pour certaines règles : une seconde, qu'aucun genre ne tire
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


# --- les tables -------------------------------------------------------------------------------------

def test_les_tables_sont_coherentes():
    lignes = {l["nombre"]: l for l in tables.charger("anglais", "nombres").lignes}
    assert set(lignes) == set(range(1, 21)) | {30, 40, 50, 60, 70, 80, 90, 100}  # jamais zéro
    for n, l in lignes.items():
        assert lire_nombre(l["cardinal"]) == n
        if n < 20:
            assert lire_ordinal(l["ordinal"]) == n
    assert lignes[100]["cardinal"] == "one hundred"  # jamais « a hundred »
    assert {n for n, l in lignes.items() if l["transparent"] == "oui"} == {6}
    calendrier = tables.charger("anglais", "calendrier")
    for suite, attendu in (("jour", JOURS), ("mois", MOIS)):
        lignes = sorted(calendrier.filtrer(suite=suite), key=lambda l: l["rang"])
        assert {l["anglais"]: l["francais"] for l in lignes} == attendu
        assert [l["anglais"] for l in lignes] == list(attendu)  # dans l'ordre, du lundi, de janvier
        assert all(l["anglais"][0].isupper() and l["francais"].islower() for l in lignes)
    assert {l["anglais"] for l in calendrier.lignes if l["transparent"] == "oui"} == TRANSPARENTS


def test_les_nombres_formes_de_1_a_100():
    for n in range(1, 101):
        assert lire_nombre(nb.en_lettres(n)) == n
    for n in range(1, 32):
        assert lire_ordinal(nb.ordinal(n)) == n
    assert nb.en_lettres(42) == "forty-two" and nb.ordinal(21) == "twenty-first" and nb.ordinal(30) == "thirtieth"


# --- chaque genre, juste par construction -------------------------------------------------------------

def tirages(genre):
    rng = random.Random(f"tests-anglais-{genre.__name__}")
    for _ in range(TIRAGES):
        s = genre(rng, "CE2")
        assert nombre_de_mots(s.enonce) <= 12, s.enonce
        assert len({s.reponse, *s.distracteurs}) == 4, s
        # seul l'anglais est entre guillemets (la voix anglaise, étape 3.4)
        for citation in entre_guillemets(s.enonce):
            assert all(m in ANGLAIS for m in re.split(r"[\s-]+", citation)), citation
        q = procedural.question(s, s.enonce, rng)
        instance = {"type": "qcm", "titre": "Essai", "matiere": "anglais", "niveau": "CE2", "notion": "essai",
                    "questions": [q, AUTRE]}
        assert [c.message for c in n3_pedagogie.verifier(instance) if c.bloquant] == [], s
        yield s


def test_nombre():
    vus = set()
    for s in tirages(nb.nombre):
        if m := re.fullmatch(r"Quel nombre s'écrit « ([a-z -]+) » en anglais \?", s.enonce):
            n = lire_nombre(m[1])
            assert s.reponse == str(n)
            autres = [int(d) for d in s.distracteurs]
        else:
            n = int(re.fullmatch(r"Comment écrit-on (\d+) en anglais \?", s.enonce)[1])
            assert lire_nombre(s.reponse) == n
            autres = [lire_nombre(d) for d in s.distracteurs]  # de vrais nombres, jamais une forme inventée
            assert "a hundred" not in s.distracteurs
            assert not any(nb.recoupe(s.reponse, d) for d in s.distracteurs)
        assert n != 6 and 1 <= n <= 100 and all(1 <= x <= 100 and x != n for x in autres)
        if 13 <= n <= 19:
            assert (n % 10) * 10 in autres  # -teen et -ty : fourteen et forty
        vus.add(n)
    assert {n for n in vus if n > 20} and {n for n in vus if n <= 20}  # les deux moitiés, au CE2


@pytest.mark.parametrize("genre, suite", [(nb.jour, JOURS), (nb.mois, MOIS)])
def test_jours_et_mois(genre, suite):
    francais = {v: k for k, v in suite.items()}
    for s in tirages(genre):
        if m := re.fullmatch(r"Que veut dire « ([A-Za-z]+) » \?", s.enonce):
            anglais = m[1]
            assert s.reponse == suite[anglais] and set(s.distracteurs) <= set(suite.values())
        else:
            anglais = francais[re.fullmatch(r"Comment dit-on (\S+) en anglais \?", s.enonce)[1]]
            assert s.reponse == anglais and set(s.distracteurs) <= set(suite)
        assert anglais not in TRANSPARENTS  # un mois qui commence comme en français : jamais demandé seul
        if anglais in ("Tuesday", "Thursday", "June", "July"):  # la confusion d'abord
            piege = {"Tuesday": "Thursday", "Thursday": "Tuesday", "June": "July", "July": "June"}[anglais]
            assert piege in s.distracteurs or suite[piege] in s.distracteurs


def test_date():
    mois_fr = {v: list(MOIS).index(k) + 1 for k, v in MOIS.items()}
    for s in tirages(nb.date):
        m = re.fullmatch(r"Que veut dire « the ([a-z-]+) of ([A-Z][a-z]+) » \?", s.enonce)
        jour, numero = lire_ordinal(m[1]), list(MOIS).index(m[2]) + 1
        assert jour != 6 and jour <= calendar.monthrange(2027, numero)[1]  # un jour qui existe (jamais le 29 février)
        assert s.reponse == f"le {'1er' if jour == 1 else jour} {MOIS[m[2]]}"
        for d in s.distracteurs:
            j, nom = re.fullmatch(r"le (\d+)(?:er)? (\S+)", d).groups()
            assert nom == MOIS[m[2]] and 1 <= int(j) <= calendar.monthrange(2027, mois_fr[nom])[1] and int(j) != jour


def test_heure():
    for s in tirages(nb.heure):
        if m := re.fullmatch(r"Que veut dire « It's ([a-z]+) o'clock » \?", s.enonce):
            h = lire_nombre(m[1])
            heures = [int(re.search(r"\d+", p)[0]) if "une heure" not in p else 1 for p in (s.reponse, *s.distracteurs)]
        else:
            h = int(re.fullmatch(r"Il est (\d+|une) heures?\. Comment le dit-on en anglais \?",
                                 s.enonce)[1].replace("une", "1"))
            heures = [lire_nombre(re.fullmatch(r"It's ([a-z]+) o'clock\.", p)[1]) for p in (s.reponse, *s.distracteurs)]
        # de 1 à 11 : jamais twelve o'clock (midi ou minuit), jamais une heure de l'après-midi en mauvaise réponse
        assert heures[0] == h and h != 6 and all(1 <= x <= 11 for x in heures)


# --- l'aiguillage, et un exercice de bout en bout ------------------------------------------------------

@pytest.mark.parametrize("demande, generateur", [
    ({"notion": "les nombres en anglais", "matiere": "anglais", "niveau": "CE2"}, "nombres"),
    ({"notion": "les jours de la semaine en anglais", "matiere": "anglais", "niveau": "CE2"}, "nombres"),
    ({"notion": "les mois de l'année en anglais", "matiere": "anglais", "niveau": "CE2"}, "nombres"),
    ({"notion": "la date en anglais", "matiere": "anglais", "niveau": "CE2"}, "nombres"),
    ({"notion": "l'heure en anglais", "matiere": "anglais", "niveau": "CE2"}, "nombres"),
    ({"notion": "english numbers", "matiere": "anglais", "niveau": "CE2"}, "nombres"),
    ({"attendu": "anglais.ce2.mots-ecrits.05", "matiere": "anglais", "niveau": "CE2"}, "nombres"),
    ({"attendu": "anglais.ce2.mots-familiers.01", "matiere": "anglais", "niveau": "CE2"}, "nombres"),
    # ce que le générateur ne fait pas : au modèle
    ({"notion": "les couleurs en anglais", "matiere": "anglais", "niveau": "CE2"}, "mots"),  # le vocabulaire : étape 3.2
    ({"notion": "les nombres et les couleurs en anglais", "matiere": "anglais", "niveau": "CE2"}, None),
    ({"attendu": "anglais.ce2.conversation.01", "matiere": "anglais", "niveau": "CE2"}, "dialogue"),  # étape 3.3
    # le CP et le CE1 : à l'écoute (étape 3.5, test_anglais_ecoute.py) ; le collège : rien
    ({"notion": "les nombres en anglais", "matiere": "anglais", "niveau": "CP"}, "nombres"),
    ({"notion": "les jours de la semaine en anglais", "matiere": "anglais", "niveau": "CE1"}, "nombres"),
    ({"notion": "les nombres en anglais", "matiere": "anglais", "niveau": "6e"}, None),
    # sans « anglais », les jours de la semaine restent à l'histoire
    ({"notion": "les jours de la semaine", "matiere": "histoire-geo", "niveau": "CP"}, "histoire"),
])
def test_l_aiguillage(relues, demande, generateur):
    assert procedural.aiguiller(demande) == generateur


def test_de_la_phrase_de_l_enseignant_au_generateur(relues):
    requete = analyse.analyser("les jours de la semaine en anglais pour des CE2").requete
    assert procedural.aiguiller(requete) == "nombres"
    assert {g.__name__ for g in procedural.selection(nb, requete, "CE2").genres} == {"jour"}


def test_jamais_propose_tant_que_ses_tables_ne_sont_pas_relues(relues):
    (relues / "relectures.yaml").write_text("{}\n", encoding="utf-8")
    assert procedural.aiguiller({"notion": "les nombres en anglais", "matiere": "anglais", "niveau": "CE2"}) is None


@pytest.mark.parametrize("notion, genres", [("les jours de la semaine", {"jour"}), ("les mois", {"mois"}),
                                           ("la date", {"date"}), ("l'heure", {"heure"}), ("les nombres", {"nombre"}),
                                           ("les jours et les mois", {"jour", "mois"})])
def test_les_notions_precises(relues, notion, genres):
    assert {g.__name__ for g in procedural.selection(nb, {"notion": notion}, "CE2").genres} == genres


def test_un_exercice_genere_de_bout_en_bout(relues, dossiers):
    demande = {"type": "qcm", "matiere": "anglais", "niveau": "CE2", "notion": "les nombres et le temps en anglais",
               "nb_questions": 12}
    instance = generation.generer(demande, "qcm", "maquette", mode="procedural", graine=11)
    valider(instance, registre.charger("qcm").schema, meta_autorise=True)
    meta = instance["meta"]
    assert (meta["origine"], meta["generateur"]) == ("procedural", "nombres") and meta["validation"]["n3"]
    assert set(meta["tables"]) == {"anglais/nombres", "anglais/calendrier"}
    assert instance["matiere"] == "anglais" and len(instance["questions"]) == 12
    assert {q["genre"].split(".")[1] for q in meta["questions"]} == {"nombre", "jour", "mois", "date", "heure"}
    assert len({q["enonce"] for q in instance["questions"]}) == 12


@pytest.mark.parametrize("attendu", ["anglais.ce2.mots-ecrits.05", "anglais.ce2.mots-familiers.01",
                                     "anglais.ce2.suivre-histoire.04"])
def test_un_objectif_seul_donne_assez_de_questions_differentes(relues, dossiers, attendu):
    demande = {"type": "qcm", "matiere": "anglais", "niveau": "CE2", "notion": "les nombres et le temps en anglais",
               "nb_questions": 10, "attendu": attendu}
    instance = generation.generer(demande, "qcm", "maquette", mode="procedural", graine=4)
    assert len({q["enonce"] for q in instance["questions"]}) == 10
