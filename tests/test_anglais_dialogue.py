"""Lot 3, étape 3.3 : le dialogue en anglais (generateur/procedural/anglais/dialogue.py ;
docs/Generateur-Procedural/lot-3-anglais.md §6) — les 2 tables (relues ici par un autre chemin : les formules et les
questions écrites dans le test) ; chaque genre juste par construction (jamais deux formules d'un même moment, chaque
réponse ne répond qu'à sa question) ; rien de ce qui n'est jamais demandé ; l'aiguillage ; un exercice de bout en
bout."""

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
from generateur.procedural.anglais import dialogue as dl
from generateur.procedural.anglais import ecart, se_devine, se_recoupent

TIRAGES = 300

# l'autre chemin : les formules et les questions validées, écrites ici sans la table
# formule : (son sens, la situation où on la dit, les moments où on la dit)
FORMULES = {
    "Hello": ("bonjour", "pour dire bonjour", {"en arrivant"}),
    "Good morning": ("bonjour", "pour dire bonjour le matin", {"en arrivant", "en partant"}),
    "Good afternoon": ("bonjour", "pour dire bonjour l'après-midi", {"en arrivant", "en partant"}),
    "Welcome": ("bienvenue", "pour accueillir quelqu'un", {"en arrivant"}),
    "Goodbye": ("au revoir", "pour dire au revoir", {"en partant"}),
    "See you tomorrow": ("à demain", "pour dire à demain", {"en partant"}),
    "See you soon": ("à bientôt", "pour dire à bientôt", {"en partant"}),
    "Good night": ("bonne nuit", "pour dire bonne nuit", {"en partant"}),
    "Please": ("s'il te plaît", "pour demander poliment", {"par politesse"}),
    "Thank you": ("merci", "pour remercier", {"par politesse"}),
    "You're welcome": ("de rien", "quand on te remercie", {"par politesse"}),
    "Well done": ("bien joué", "pour féliciter", {"pour féliciter"}),
    "Happy birthday": ("joyeux anniversaire", "pour souhaiter un bon anniversaire", {"pour souhaiter"}),
}
# question : (sa réponse, la question en français)
QUESTIONS = {
    "How are you?": ("I'm fine", "comment vas-tu ?"),
    "What's your name?": ("My name is Billy", "comment t'appelles-tu ?"),
    "How old are you?": ("I'm seven years old", "quel âge as-tu ?"),
    "Where do you live?": ("I live in Boston", "où habites-tu ?"),
    "How's the weather?": ("It's sunny", "quel temps fait-il ?"),
    "What time is it?": ("It's three o'clock", "quelle heure est-il ?"),
}
# ce qui n'est jamais demandé (§11.4) : deux formules pour un sens, une formule qui se devine, une dont le sens change
# d'un pays à l'autre ; une question à laquelle répond la réponse d'une autre, ou oui et non
JAMAIS = {"Bye", "Bye-bye", "Thanks a lot", "Thank you so much", "Good job", "Very good", "Great", "OK", "Excuse me",
          "Who are you?", "Where are you from?", "What's the time?", "What's this?", "When is her birthday?"}
OUI_OU_NON = re.compile(r"(?:Do|Does|Did|Is|Are|Was|Were|Can|Could|Have|Has|Will|Would|Shall)\b")


def nombre_de_mots(texte: str) -> int:
    return len([t for t in texte.split() if re.search(r"\w", t)])


AUTRE = {"enonce": "Que veut dire « dog » ?", "propositions": ["chien", "chat", "lapin"], "index_correct": 0,
         "explication": "« dog » veut dire chien."}


def sans_blocage(s, rng) -> list[str]:
    q = procedural.question(s, s.enonce, rng)
    instance = {"type": "qcm", "titre": "Essai", "matiere": "anglais", "niveau": "CE2", "notion": "essai",
                "questions": [q, AUTRE]}
    return [c.message for c in n3_pedagogie.verifier(instance) if c.bloquant]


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


# --- les tables -------------------------------------------------------------------------------------------

def test_les_tables_sont_celles_relues():
    assert dl.TABLES == ("formules", "questions")
    formules = {l["anglais"]: (l["francais"], l["situation"], set(l["quand"].split(" ou ")))
                for l in tables.charger("anglais", "formules").lignes}
    assert formules == FORMULES
    questions = {l["question"]: (l["reponse"], l["francais"]) for l in tables.charger("anglais", "questions").lignes}
    assert questions == QUESTIONS
    assert {l["question"] for l in tables.charger("anglais", "questions").filtrer(sujet="moment")} == {
        "How's the weather?", "What time is it?"}


def test_les_formules():
    situations = [situation for _, situation, _ in FORMULES.values()]
    assert len(situations) == len(set(situations))  # une situation, une formule
    for en, (fr, situation, moments) in FORMULES.items():
        assert en not in JAMAIS and not se_devine(en, fr), en  # règle 13
        assert not re.search(r"[!.?]$", en), en  # sans point d'exclamation, comme une proposition
        assert re.match(r"(?:pour|quand) ", situation), situation  # « En anglais, que dit-on pour remercier ? »
        # deux formules d'un autre moment n'ont jamais le même sens (une seule traduction juste : règle 12)
        for autre, (fr2, _, moments2) in FORMULES.items():
            if autre != en and fr2 == fr:
                assert moments & moments2, (en, autre)
        # assez de mauvaises réponses : 3 formules d'un autre moment, qui ne se recoupent pas avec elle
        possibles = [x for x, (f, _, m) in FORMULES.items() if not m & moments and not se_recoupent(en, x)
                     and not se_recoupent(fr, f)]
        assert len({FORMULES[x][0] for x in possibles}) >= 3, en


def test_les_questions():
    reponses = [r for r, _ in QUESTIONS.values()]
    assert len(reponses) == len(set(reponses))
    for question, (reponse, francais) in QUESTIONS.items():
        assert question not in JAMAIS and question.endswith("?") and francais.endswith(" ?")
        assert not OUI_OU_NON.match(question), question  # règle 15 : oui et non n'y répondent jamais
        assert not reponse.startswith(("Yes", "No")) and not re.search(r"[!.?]$", reponse), reponse


# --- chaque genre, juste par construction -------------------------------------------------------------------

def test_les_formules_dans_les_deux_sens():
    rng, vus = random.Random("tests-anglais-dialogue-formules"), set()
    par_situation = {situation: en for en, (_, situation, _) in FORMULES.items()}
    for _ in range(TIRAGES):
        s = dl.formules(rng, "CE2")
        assert nombre_de_mots(s.enonce) <= 12 and len({s.reponse, *s.distracteurs}) == 4, s
        # la réponse retrouvée depuis l'énoncé seul ; seul l'anglais est entre guillemets
        if m := re.fullmatch(r"En anglais, que dit-on ([^«»]+) \?", s.enonce):
            en = par_situation[m[1]]
            assert s.reponse == en
            faux = [[d] for d in s.distracteurs]
        else:
            en = re.fullmatch(r"Que veut dire « ([^»]+) » \?", s.enonce)[1]
            assert s.reponse == FORMULES[en][0]
            # le sens d'une autre formule (« bonjour » : Hello, Good morning ou Good afternoon)
            faux = [[x for x, (f, _, _) in FORMULES.items() if f == d] for d in s.distracteurs]
        fr, situation, moments = FORMULES[en]
        # jamais une formule d'un même moment (Hello et Good morning), ni qui se recoupe (Welcome et You're welcome)
        assert all(any(x in FORMULES and not FORMULES[x][2] & moments and not se_recoupent(en, x) for x in formules)
                   for formules in faux), s
        # la première mauvaise réponse : la formule la plus proche, celle que l'explication signale
        possibles = [x for x, (f, _, m) in FORMULES.items() if not m & moments and not se_recoupent(en, x)
                     and not se_recoupent(fr, f)]
        plus_proche = min(ecart(en, x) for x in possibles)
        pieges = [x for x in faux[0] if x in possibles and ecart(en, x) == plus_proche]
        assert pieges, s
        quand = {"Good morning": " : on le dit le matin", "Good afternoon": " : on le dit l'après-midi"}.get(
            en, "" if situation == f"pour dire {fr}" else f" : on le dit {situation}")
        # le piège n'est signalé que s'il ressemble vraiment (Well done et Welcome ; pas Please et Happy birthday)
        assert s.explication in {f"« {en} » veut dire {fr}{quand}." + (
            f" Attention : « {p} » veut dire {FORMULES[p][0]}." if plus_proche <= 0.6 else "") for p in pieges}
        assert sans_blocage(s, rng) == [], s
        vus.add(s.cle)
    assert len(vus) == 2 * len(FORMULES)  # chaque formule, dans les deux sens


def test_la_question_et_sa_reponse():
    rng, vus = random.Random("tests-anglais-dialogue-reponses"), set()
    question_de = {r: q for q, (r, _) in QUESTIONS.items()}
    for _ in range(TIRAGES):
        s = dl.reponses(rng, "CE2")
        assert nombre_de_mots(s.enonce) <= 12 and len({s.reponse, *s.distracteurs}) == 4, s
        question = re.fullmatch(r"On te demande « ([^»]+) »\. Quelle réponse convient \?", s.enonce)[1]
        reponse, francais = QUESTIONS[question]
        # les mauvaises réponses : les réponses des autres questions, la plus proche d'abord
        assert s.reponse == reponse and all(d in question_de and d != reponse for d in s.distracteurs)
        assert ecart(reponse, s.distracteurs[0]) == min(ecart(reponse, r) for r in question_de if r != reponse)
        piege = s.distracteurs[0]
        assert s.explication == (f"« {question} » veut dire : {francais} On répond « {reponse} ». "
                                 f"Attention : « {piege} » répond à « {question_de[piege]} ».")
        assert sans_blocage(s, rng) == [], s
        vus.add(s.cle)
    assert len(vus) == len(QUESTIONS)


def test_la_reponse_et_sa_question():
    rng, vus = random.Random("tests-anglais-dialogue-questions"), set()
    question_de = {r: q for q, (r, _) in QUESTIONS.items()}
    for _ in range(TIRAGES):
        s = dl.questions(rng, "CE2")
        assert nombre_de_mots(s.enonce) <= 12 and len({s.reponse, *s.distracteurs}) == 4, s
        reponse = re.fullmatch(r"On te répond « ([^»]+) »\. Quelle était la question \?", s.enonce)[1]
        question = question_de[reponse]
        assert s.reponse == question and all(d in QUESTIONS and d != question for d in s.distracteurs)
        assert ecart(question, s.distracteurs[0]) == min(ecart(question, q) for q in QUESTIONS if q != question)
        piege = s.distracteurs[0]
        assert s.explication == (f"« {reponse} » répond à « {question} », qui veut dire : {QUESTIONS[question][1]} "
                                 f"Attention : « {piege} » veut dire : {QUESTIONS[piege][1]}")
        assert sans_blocage(s, rng) == [], s
        vus.add(s.cle)
    assert len(vus) == len(QUESTIONS)


def test_how_are_you_et_how_old_are_you_sont_le_piege_l_une_de_l_autre():
    rng = random.Random("tests-anglais-dialogue-piege")
    pieges = {}
    for _ in range(200):
        s = dl.questions(rng, "CE2")
        pieges[s.reponse] = s.distracteurs[0]
    assert pieges["How are you?"] == "How old are you?" and pieges["How old are you?"] == "How are you?"


# --- l'aiguillage, et un exercice de bout en bout ------------------------------------------------------------

@pytest.mark.parametrize("demande, generateur", [
    ({"notion": "saluer en anglais", "matiere": "anglais", "niveau": "CE2"}, "dialogue"),
    ({"notion": "les formules de politesse en anglais", "matiere": "anglais", "niveau": "CE2"}, "dialogue"),
    ({"notion": "remercier et dire au revoir en anglais", "matiere": "anglais", "niveau": "CE2"}, "dialogue"),
    ({"notion": "les questions ritualisées en anglais", "matiere": "anglais", "niveau": "CE2"}, "dialogue"),
    ({"notion": "se présenter en anglais", "matiere": "anglais", "niveau": "CE2"}, "dialogue"),
    ({"notion": "english greetings", "matiere": "anglais", "niveau": "CE2"}, "dialogue"),
    ({"attendu": "anglais.ce2.conversation.01", "matiere": "anglais", "niveau": "CE2"}, "dialogue"),
    ({"attendu": "anglais.ce2.echanger-informations.05", "matiere": "anglais", "niveau": "CE2"}, "dialogue"),
    # les autres restent aux autres
    ({"notion": "les couleurs en anglais", "matiere": "anglais", "niveau": "CE2"}, "mots"),
    ({"attendu": "anglais.ce2.mots-familiers.01", "matiere": "anglais", "niveau": "CE2"}, "nombres"),
    # ce que le générateur ne fait pas : au modèle
    ({"notion": "saluer et les couleurs en anglais", "matiere": "anglais", "niveau": "CE2"}, None),
    ({"notion": "les consignes en anglais", "matiere": "anglais", "niveau": "CE2"}, None),
    ({"notion": "saluer et chanter une comptine en anglais", "matiere": "anglais", "niveau": "CE2"}, None),
    # le CP et le CE1 : à l'écoute (étape 3.5, test_anglais_ecoute.py) ; le collège : rien
    ({"notion": "saluer en anglais", "matiere": "anglais", "niveau": "CP"}, "dialogue"),
    ({"notion": "les formules de politesse en anglais", "matiere": "anglais", "niveau": "CE1"}, "dialogue"),
    ({"notion": "saluer en anglais", "matiere": "anglais", "niveau": "5e"}, None),
])
def test_l_aiguillage(relues, demande, generateur):
    assert procedural.aiguiller(demande) == generateur


def test_de_la_phrase_de_l_enseignant_au_generateur(relues):
    requete = analyse.analyser("saluer et remercier en anglais pour des CE2").requete
    assert procedural.aiguiller(requete) == "dialogue"
    assert {g.__name__ for g in procedural.selection(dl, requete, "CE2").genres} == {"formules"}


def test_jamais_propose_tant_que_ses_tables_ne_sont_pas_relues(relues):
    relectures = dict(tables.relectures())
    del relectures["anglais/questions"]  # une seule des 2 tables
    (relues / "relectures.yaml").write_text(yaml.safe_dump(relectures, allow_unicode=True), encoding="utf-8")
    assert procedural.aiguiller({"notion": "saluer en anglais", "matiere": "anglais", "niveau": "CE2"}) is None


@pytest.mark.parametrize("notion, genres", [
    ("saluer", {"formules"}), ("les formules de politesse", {"formules"}), ("remercier", {"formules"}),
    ("les questions ritualisées", {"reponses", "questions"}), ("se présenter", {"reponses", "questions"}),
    ("répondre à des questions simples", {"reponses", "questions"}),
    ("saluer et répondre aux questions", {"formules", "reponses", "questions"}),
    ("le dialogue", {"formules", "reponses", "questions"})])
def test_les_notions_precises(relues, notion, genres):
    assert {g.__name__ for g in procedural.selection(dl, {"notion": notion}, "CE2").genres} == genres


def test_un_exercice_genere_de_bout_en_bout(relues, dossiers):
    demande = {"type": "qcm", "matiere": "anglais", "niveau": "CE2", "notion": "le dialogue en anglais",
               "nb_questions": 12}
    instance = generation.generer(demande, "qcm", "maquette", mode="procedural", graine=7)
    valider(instance, registre.charger("qcm").schema, meta_autorise=True)
    meta = instance["meta"]
    assert (meta["origine"], meta["generateur"]) == ("procedural", "dialogue") and meta["validation"]["n3"]
    assert set(meta["tables"]) == {"anglais/formules", "anglais/questions"}
    assert instance["matiere"] == "anglais" and len(instance["questions"]) == 12
    assert {q["genre"].split(".")[1] for q in meta["questions"]} == {"formules", "reponses", "questions"}
    assert len({q["enonce"] for q in instance["questions"]}) == 12


@pytest.mark.parametrize("notion", ["saluer et remercier en anglais", "les questions ritualisées en anglais"])
def test_une_seule_notion_donne_assez_de_questions_differentes(relues, dossiers, notion):
    demande = {"type": "qcm", "matiere": "anglais", "niveau": "CE2", "notion": notion, "nb_questions": 10}
    instance = generation.generer(demande, "qcm", "maquette", mode="procedural", graine=3)
    assert instance["meta"]["generateur"] == "dialogue"
    assert len({q["enonce"] for q in instance["questions"]}) == 10
