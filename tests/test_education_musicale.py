"""Lot 7, étape 7.1 : l'éducation musicale du cycle 2 (docs/Generateur-Procedural/lot-7-education-musicale.md §6.2) —
l'analyse reconnait les demandes réelles d'éducation musicale, le vocabulaire du son compris ; elle ne prend rien au
français (l'accent aigu, les sons et les lettres), aux maths (la hauteur d'un triangle) ni aux sciences ; une question
d'éducation musicale écrite par le modèle passe N2 et reste « à relire » pour N4 (rien ne s'y recalcule)."""

import pytest

from generateur.moteur import analyse, registre
from generateur.moteur.generation import schema_de_sortie
from generateur.moteur.validation import n4_calcul
from generateur.moteur.validation.n2_schema import valider


@pytest.mark.parametrize("phrase, niveau", [
    ("les instruments de musique pour des CP", "CP"), ("les familles d'instruments, CE2", "CE2"),
    ("aigu et grave, CP", "CP"), ("les sons aigus et graves en éducation musicale, CE1", "CE1"),
    ("une voix grave ou aiguë, CE1", "CE1"), ("fort et doux, CP", "CP"), ("le tempo, CE2", "CE2"),
    ("les paramètres du son, CE2", "CE2"), ("la voix chantée et la voix parlée, CP", "CP"),
    ("chanter juste ou faux, CE1", "CE1"), ("la durée des sons : long et court, CP", "CP"),
    ("le timbre des instruments, CE2", "CE2"), ("la hauteur des sons, CE1", "CE1"),
    ("les compositeurs célèbres, CE2", "CE2"), ("le rythme et la pulsation, CE1", "CE1"),
])
def test_l_analyse_reconnait_l_education_musicale(phrase, niveau):
    requete = analyse.analyser(phrase).requete
    assert (requete["matiere"], requete["niveau"]) == ("education-musicale", niveau)


def test_l_objectif_propose():
    assert analyse.analyser("le tempo, CE2").requete.get("attendu") == "education-musicale.ce2.ecouter-comparer-associees.04"


@pytest.mark.parametrize("phrase, matiere", [
    ("l'accent aigu et l'accent grave, CE2", None), ("les sons et les lettres, CP", None),
    ("les maladies graves, CE2", None), ("un timbre-poste, CE1", None),
    ("la hauteur d'un triangle, 5e", "maths"), ("l'intensité du courant, 4e", "physique-chimie"),
])
def test_rien_n_est_pris_aux_autres_matieres(phrase, matiere):
    assert analyse.analyser(phrase).requete.get("matiere") == matiere


def test_une_question_d_education_musicale_passe_n2_et_reste_a_relire():
    instance = {"type": "qcm", "titre": "Le son", "matiere": "education-musicale", "niveau": "CE1",
                "notion": "le vocabulaire du son",
                "questions": [{"enonce": "Un son grave est-il un son haut ou un son bas ?",
                               "propositions": ["un son bas", "un son haut", "un son fort", "un son court"],
                               "explication": "Un son grave est un son bas ; un son aigu est un son haut.", "index_correct": 0,
                               "difficulte": "facile"}]}
    valider(instance, schema_de_sortie(registre.charger("qcm").schema, {"niveau": "CE1", "nb_questions": 1}))
    assert [v.statut for v in n4_calcul.verifier(instance)] == ["a_relire"]
