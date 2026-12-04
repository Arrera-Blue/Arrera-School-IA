"""Le critère de fin du lot 3 (docs/Generateur-Procedural/lot-3-anglais.md §11.7) : les 20 demandes réelles
(scripts/essais/criteres/lot-3-anglais.json : 12 au CE2, 4 au CE1, 4 au CP) vont au bon générateur et à la bonne notion ;
ce que le premier passage a trouvé ne revient pas : la politesse prise pour le sujet, « les nombres de 1 à 20 » jusqu'à
100, un serpent à la ferme, l'heure pour se présenter, « Que réponds-tu ? » « I live in Boston »."""

import json
import random
import shutil
from pathlib import Path

import pytest

from generateur import procedural
from generateur.moteur import analyse, config, generation
from generateur.moteur.politesse import sans_politesse
from generateur.procedural import tables
from generateur.procedural.anglais import dialogue, mots, nombres
from tests.test_anglais_mots import FERME, VOCABULAIRE
from tests.test_anglais_nombres import DIX_A_DIX_NEUF, UNITES

DEMANDES = json.loads((Path(__file__).parents[1] / "scripts/essais/criteres/lot-3-anglais.json").read_text(encoding="utf-8"))
# le générateur et la notion précise de chaque demande, dans l'ordre du fichier
ATTENDU = [("mots", ["les couleurs"]), ("nombres", ["les nombres jusqu'à 100"]), ("nombres", ["les jours de la semaine"]),
           ("nombres", ["les mois"]), ("nombres", ["l'heure"]), ("nombres", ["la date"]), ("mots", ["les animaux"]),
           ("mots", ["la nourriture", "les vêtements"]), ("mots", ["l'école"]), ("mots", ["le corps"]),
           ("dialogue", ["saluer", "se présenter"]), ("dialogue", ["les questions ritualisées"]),
           ("nombres", ["les nombres"]), ("mots", ["la météo"]), ("mots", ["la famille"]), ("mots", ["les émotions"]),
           ("mots", ["les couleurs"]), ("nombres", ["les nombres jusqu'à 10"]), ("mots", ["les animaux de la ferme"]),
           ("dialogue", ["saluer", "les formules de politesse"])]


@pytest.fixture
def relues(tmp_path, monkeypatch):
    copie = tmp_path / "donnees"
    shutil.copytree(tables.DOSSIER, copie)
    monkeypatch.setattr(tables, "DOSSIER", copie)
    for matiere, nom in tables.lister():
        tables.relire(matiere, nom, "Essai")


@pytest.fixture
def dossiers(tmp_path, monkeypatch):
    vrai_chemin = config.chemin
    monkeypatch.setattr(config, "chemin", lambda nom: vrai_chemin(nom) if nom == "types" else tmp_path / nom)


def suivre(phrase: str) -> tuple[str | None, list[str]]:
    """Le générateur et les notions précises, depuis la phrase de l'enseignant."""
    requete = analyse.analyser(phrase).requete
    generateur = procedural.aiguiller(requete)
    if generateur is None:
        return None, []
    return generateur, procedural.selection(procedural.notions()[generateur], requete, requete["niveau"]).titres


def test_les_classes_des_demandes():
    classes = [analyse.analyser(d["phrase"]).requete["niveau"] for d in DEMANDES]
    assert {c: classes.count(c) for c in set(classes)} == {"CE2": 12, "CE1": 4, "CP": 4}  # décision 8


@pytest.mark.parametrize("demande, attendu", list(zip(DEMANDES, ATTENDU)), ids=[d["phrase"] for d in DEMANDES])
def test_chaque_demande_donne_son_exercice(relues, dossiers, demande, attendu):
    assert suivre(demande["phrase"]) == attendu
    requete = analyse.analyser(demande["phrase"]).requete
    exercice = generation.generer({"type": "qcm", **requete}, "qcm", "maquette", mode="auto", graine=demande["graine"])
    assert exercice["meta"]["origine"] == "procedural" and exercice["meta"]["avertissements"] == []
    assert len(exercice["questions"]) == requete["nb_questions"]
    assert all(("ecoute" in q) == (requete["niveau"] != "CE2") for q in exercice["questions"])
    assert not any("retiree" in q for q in exercice["meta"]["questions"])  # aucune question refusée sans bruit


# --- la politesse n'est pas le sujet ------------------------------------------------------------------------------

@pytest.mark.parametrize("phrase, reste", [
    ("Bonjour, je voudrais un QCM sur les fractions. Merci !", "je voudrais un QCM sur les fractions"),
    ("Bonjour je voudrais un QCM", "je voudrais un QCM"), ("Bonsoir ! les fractions, 6e, merci d'avance.", "les fractions, 6e"),
    ("les couleurs en anglais. Je vous remercie.", "les couleurs en anglais"),
    ("bonjour, merci, au revoir en anglais, CP", "bonjour, merci, au revoir en anglais, CP"),
    ("bonjour et au revoir en anglais", "bonjour et au revoir en anglais"), ("dire merci en anglais", "dire merci en anglais"),
    ("les fractions en 6e", "les fractions en 6e"), ("", "")])
def test_sans_politesse(phrase, reste):
    assert sans_politesse(phrase) == reste


@pytest.mark.parametrize("phrase, attendu", [
    ("Bonjour, je voudrais un exercice sur les couleurs en anglais pour mes CP. Merci !", ("mots", ["les couleurs"])),
    ("Bonjour, les animaux en anglais CE1, merci d'avance", ("mots", ["les animaux"])),
    ("Je voudrais 10 questions simples sur les couleurs en anglais, CE2. Je vous remercie.", ("mots", ["les couleurs"])),
    ("Bonjour, je voudrais un exercice pour dire bonjour en anglais au CP", ("dialogue", ["saluer"])),
    # la limite demandée
    ("un QCM sur les nombres de 1 à 20 en anglais pour des CE2", ("nombres", ["les nombres jusqu'à 20"])),
    ("les nombres jusqu'à 10 en anglais CE1", ("nombres", ["les nombres jusqu'à 10"])),
    ("les nombres jusqu'à 100 en anglais CE1", (None, [])), ("les nombres de 20 à 50 en anglais, CE2", (None, [])),
    # les animaux que la table ne distingue pas
    ("les animaux sauvages en anglais CE2", (None, [])), ("les animaux de compagnie en anglais, CP", (None, [])),
    # les mots de l'enseignant
    ("le matériel de la classe en anglais CP", ("mots", ["l'école"])), ("les affaires d'école en anglais CE1", ("mots", ["l'école"])),
    ("les questions en anglais CE2", ("dialogue", ["les questions ritualisées"])),
    ("poser des questions en anglais, CE2", ("dialogue", ["les questions ritualisées"])),
    ("se présenter en anglais, CE2", ("dialogue", ["se présenter"])),
    ("les formules de politesse en anglais, CE1", ("dialogue", ["les formules de politesse"]))])
def test_les_autres_facons_de_demander(relues, phrase, attendu):
    assert suivre(phrase) == attendu


@pytest.mark.parametrize("phrase, notion", [
    ("le matériel de classe en anglais pour mes CE2", "matériel de classe en anglais"),
    ("répondre à des questions simples en anglais, CE2", "répondre à des questions simples en anglais"),
    ("8 questions sur les fractions pour ma classe de 6e", "fractions"), ("QCM fractions, classe de 6e, 10 questions, merci", "fractions")])
def test_la_notion_affichee_a_l_enseignant_garde_ses_mots(phrase, notion):
    assert analyse.analyser(phrase).requete["notion"] == notion


# --- la question reste dans la demande ------------------------------------------------------------------------------

def tirages(genre, classe: str, criteres: dict, nombre: int = 300):
    rng = random.Random(f"critere-lot-3-{genre.__name__}-{classe}")
    return [genre(rng, classe, criteres) for _ in range(nombre)]


@pytest.mark.parametrize("classe", ["CP", "CE1", "CE2"])
def test_les_animaux_de_la_ferme(classe):
    ferme = FERME | {VOCABULAIRE["animaux"][en] for en in FERME}
    for s in tirages(mots.animaux, classe, {"ferme": ("oui",)}):
        assert s.sujet[1] in FERME and {s.reponse, *s.distracteurs} <= ferme, s


def test_les_nombres_s_arretent_ou_on_le_demande():
    vingt = dict(zip(UNITES + DIX_A_DIX_NEUF + ["twenty"], range(1, 21)))
    for s in tirages(nombres.nombre, "CE2", {"maximum": ("20",)}):
        assert all(p in vingt or (p.isdigit() and int(p) <= 20) for p in (s.reponse, *s.distracteurs)), s
    with pytest.raises(procedural.Retirer):
        nombres.nombre(random.Random(0), "CE1", {"maximum": ("100",)})


def test_se_presenter_ne_demande_ni_l_heure_ni_le_temps_qu_il_fait():
    for genre in (dialogue.reponses, dialogue.questions):
        demandees = {s.sujet[1] for s in tirages(genre, "CE2", {"sujet": ("soi",)})}
        assert demandees == {"How are you?", "What's your name?", "How old are you?", "Where do you live?"}


def test_saluer_ne_demande_pas_comment_feliciter():
    saluer = dict(next(p for p in dialogue.PRECISIONS if p.titre == "saluer").criteres)
    demandees = {s.sujet[1] for classe in ("CP", "CE2") for s in tirages(dialogue.formules, classe, saluer)}
    assert demandees == {"Hello", "Good morning", "Good afternoon", "Welcome", "Goodbye", "See you tomorrow", "See you soon",
                         "Good night"}


def test_l_enonce_est_vrai_pour_l_eleve():
    """« Que réponds-tu ? » « I live in Boston » : l'élève n'habite pas à Boston."""
    assert all("réponds-tu" not in s.enonce for s in tirages(dialogue.reponses, "CE2", {}))


def test_le_piege_n_est_signale_que_s_il_ressemble():
    explications, rng = {}, random.Random("critere-lot-3-ecole")
    for _ in range(200):
        s = mots.ecole(rng, "CE2")
        explications[s.sujet[1]] = s.explication
    assert explications["playground"] == "« playground » veut dire cour de récréation."
    assert "Attention : « pen », c'est stylo." in explications["pencil"]
