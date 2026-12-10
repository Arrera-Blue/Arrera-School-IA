"""Lot 6, étape 6.1 : les arts plastiques du cycle 2 (docs/Generateur-Procedural/lot-6-arts-plastiques.md §6.3) —
l'analyse reconnait les demandes réelles d'arts plastiques et propose l'objectif du programme quand elle le trouve ; elle
ne prend rien aux sciences (les mélanges de matières), au français (le vocabulaire) ni à l'anglais ; une question d'arts
plastiques écrite par le modèle passe N2 et reste « à relire » pour N4 (rien ne s'y recalcule)."""

import pytest

from generateur import programmes
from generateur.moteur import analyse, registre
from generateur.moteur.generation import schema_de_sortie
from generateur.moteur.validation import n4_calcul
from generateur.moteur.validation.n2_schema import valider


@pytest.mark.parametrize("phrase, niveau, attendu", [
    ("les couleurs primaires en arts plastiques, CE1", "CE1", None),
    ("les couleurs secondaires CE2", "CE2", None),
    ("mélanger les couleurs au CP", "CP", None),
    ("les mélanges de couleurs : jaune et bleu, CP", "CP", None),
    ("le mélange des couleurs CE1", "CE1", None),
    ("un QCM d'arts plastiques sur les couleurs pour mes CE1", "CE1", "arts-plastiques.ce1.expression-emotions.02"),
    ("les couleurs chaudes et froides, CE2", "CE2", None),
    ("les œuvres d'art au CE2", "CE2", "arts-plastiques.ce2.se-reperer.03"),
    ("la peinture et le dessin, CP", "CP", None),
    ("le modelage et la sculpture, CE1", "CE1", "arts-plastiques.ce1.experimenter-produire-creer.04"),  # décision 10
    ("connaître des peintres célèbres, CE2", "CE2", None),
])
def test_l_analyse_reconnait_les_arts_plastiques(phrase, niveau, attendu):
    requete = analyse.analyser(phrase).requete
    assert (requete["matiere"], requete["niveau"], requete.get("attendu")) == ("arts-plastiques", niveau, attendu)
    if attendu:
        assert programmes.attendu(attendu).qcm


@pytest.mark.parametrize("phrase, matiere", [("les mélanges, CE2", "sciences-et-technologie"),
                                             ("les mélanges et la dissolution, CE2", "sciences-et-technologie"),
                                             ("mélanger de l'eau et du sel, CE1", "sciences-et-technologie"),
                                             ("le vocabulaire des couleurs, CP", "francais"),
                                             ("les couleurs en anglais, CE1", "anglais")])
def test_rien_n_est_pris_aux_autres_matieres(phrase, matiere):
    assert analyse.analyser(phrase).requete["matiere"] == matiere


def test_une_question_d_arts_plastiques_passe_n2_et_reste_a_relire():
    instance = {"type": "qcm", "titre": "Les couleurs", "matiere": "arts-plastiques", "niveau": "CE1",
                "notion": "les mélanges de couleurs",
                "questions": [{"enonce": "En peinture, quelle couleur obtiens-tu en mélangeant du jaune et du bleu ?",
                               "propositions": ["du vert", "du violet", "de l'orange", "du marron"],
                               "explication": "Le jaune et le bleu mélangés donnent du vert.", "index_correct": 0,
                               "difficulte": "facile"}]}
    valider(instance, schema_de_sortie(registre.charger("qcm").schema, {"niveau": "CE1", "nb_questions": 1}))
    assert [v.statut for v in n4_calcul.verifier(instance)] == ["a_relire"]
