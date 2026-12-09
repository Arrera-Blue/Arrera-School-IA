"""Le critère de fin du lot 4 (docs/Generateur-Procedural/lot-4-emc.md §6.8) : les 20 demandes réelles
(scripts/essais/criteres/lot-4-emc.json : 6 au CP, 7 au CE1, 7 au CE2) vont au bon générateur et à la bonne notion, par
le chemin de l'interface (l'analyse par les règles, l'objectif proposé gardé, le formulaire non complété), chacune avec
assez de questions et sans avertissement ; les 5 demandes de jugement partent au modèle (décision 8 du 08/12) ; et ce
que le premier passage a trouvé ne revient pas : trop peu de questions sur la devise, Marianne et le 14 juillet, les
services publics ; « les droits des enfants » sans matière."""

import json
import shutil
from pathlib import Path

import pytest

from generateur import procedural
from generateur.moteur import analyse, config, generation
from generateur.procedural import tables

DEMANDES = json.loads((Path(__file__).parents[1] / "scripts/essais/criteres/lot-4-emc.json").read_text(encoding="utf-8"))
PIETON, URGENCE = ["le piéton"], ["les numéros d'urgence"]
PRESIDENT, MAIRE = "le président de la République", "le maire et la commune"
# le générateur et les notions précises de chaque demande, dans l'ordre du fichier
ATTENDU = [("symboles", ["le drapeau", "La Marseillaise"]), ("symboles", []), ("securite", PIETON), ("securite", PIETON),
           ("droits", []), ("droits", []),
           ("symboles", []), ("symboles", ["Marianne", "la fête nationale"]), ("symboles", ["la devise"]),
           ("securite", URGENCE), ("securite", PIETON), ("republique", ["la langue de la République", "la laïcité"]),
           ("droits", []),
           ("republique", [PRESIDENT]), ("republique", [MAIRE]), ("republique", [PRESIDENT, MAIRE, "les élections"]),
           ("republique", ["les services publics"]), ("republique", []), ("symboles", []), ("securite", URGENCE)]
JUGEMENTS = ["les émotions, CP", "les règles de vie de la classe, CE1", "le harcèlement, CE1", "le bien commun au CE2",
             "approfondir la devise de la République, CE2"]


@pytest.fixture(autouse=True)
def relues(tmp_path, monkeypatch):
    """Les tables tenues pour relues, sur une copie : le critère juge le générateur, pas l'état de la relecture."""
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
    assert {c: classes.count(c) for c in set(classes)} == {"CP": 6, "CE1": 7, "CE2": 7}


@pytest.mark.parametrize("demande, attendu", list(zip(DEMANDES, ATTENDU)), ids=[d["phrase"] for d in DEMANDES])
def test_chaque_demande_donne_son_exercice(dossiers, demande, attendu):
    assert suivre(demande["phrase"]) == attendu
    requete = analyse.analyser(demande["phrase"]).requete
    assert requete["matiere"] == "emc"
    exercice = generation.generer({"type": "qcm", **requete}, "qcm", "maquette", mode="auto", graine=demande["graine"])
    meta = exercice["meta"]
    assert meta["origine"] == "procedural" and meta["avertissements"] == []
    assert len(exercice["questions"]) == requete["nb_questions"]
    assert not any("retiree" in q for q in meta["questions"])
    assert set(meta["validation"]["n4_questions"]) == {"a_relire"}  # des tables relues : rien ne se recalcule


@pytest.mark.parametrize("phrase", JUGEMENTS)
def test_les_jugements_partent_au_modele(phrase):
    requete = analyse.analyser(phrase).requete
    assert requete["matiere"] == "emc" and procedural.aiguiller(requete) is None


# --- d'autres façons de demander ------------------------------------------------------------------------------------

@pytest.mark.parametrize("phrase, generateur, titres", [
    ("Bonjour, je voudrais un QCM sur le drapeau tricolore pour mes CP. Merci !", "symboles", ["le drapeau"]),
    ("la Marseillaise, CE1", "symboles", ["La Marseillaise"]),
    ("Qui est Marianne ? CE1", "symboles", ["Marianne"]),
    ("la fête nationale du 14 juillet, CE2", "symboles", ["la fête nationale"]),
    ("Liberté, Égalité, Fraternité au CE1", "symboles", ["la devise"]),
    ("un QCM d'EMC sur les symboles de la République pour des CE1", "symboles", []),
    ("le passage piéton et le feu, CP", "securite", PIETON),
    ("le permis piéton, CE1", "securite", PIETON),
    ("la sécurité routière au CE2", "securite", PIETON),
    ("donner l'alerte et appeler les secours, CE1", "securite", URGENCE),
    ("les droits des enfants au CP", "droits", []),
    ("le maire, CE2", "republique", [MAIRE]),
    ("Qui élit le président de la République ? CE2", "republique", [PRESIDENT]),
    ("le conseil municipal au CE2", "republique", [MAIRE]),
    ("les pompiers et la police au CE2", "republique", ["les services publics"]),
    ("l'éducation civique : le président et le maire, CE2", "republique", [PRESIDENT, MAIRE]),
    ("la laïcité, CE1", "republique", ["la laïcité"]),
    # ce que le générateur ne fait pas : au modèle
    ("les émotions des autres, CE1", None, []),
    ("la politesse au CE1", None, []),
    ("les dangers à la maison, CP", None, []),
])
def test_d_autres_facons_de_demander(phrase, generateur, titres):
    assert suivre(phrase) == (generateur, titres)
