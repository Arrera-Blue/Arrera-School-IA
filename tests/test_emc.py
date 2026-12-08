"""Lot 4, étape 4.1 : l'EMC du cycle 2 (docs/Generateur-Procedural/lot-4-emc.md §6.2) — l'analyse reconnait les demandes
réelles d'EMC et propose l'objectif du programme ; elle ne prend rien au français, à l'anglais ni à l'histoire ; une
question d'EMC écrite par le modèle passe N2 et reste « à relire » pour N4 (rien ne s'y recalcule)."""

import pytest

from generateur import programmes
from generateur.moteur import analyse
from generateur.moteur.validation import n4_calcul


@pytest.mark.parametrize("phrase, attendu", [
    ("les symboles de la République au CE1", "emc.ce1.principes-symboles"),
    ("le drapeau français pour mes CP", "emc.cp.eleve-republique.01"),
    ("la devise de la République, CE2", "emc.ce2.republique-fonctionnement.03"),
    ("le rôle du maire, CE2", "emc.ce2.republique-fonctionnement.02"),
    ("les droits de l'enfant au CP", "emc.cp.regles-autonomie.07"),
    ("les règles de l'école, CP", "emc.cp.regles-autonomie.01"),
    ("les émotions au CP", "emc.cp.maitrise-soi.01"),
    ("le président de la République CE2", "emc.ce2.republique-fonctionnement.01"),
    ("la Marseillaise CP", "emc.cp.eleve-republique.02"),
    ("le bien commun au CE2", "emc.ce2.bien-commun"),
    ("les règles d'hygiène, CP", "emc.cp.hygiene-intimite"),
    ("la laïcité au CE1", None), ("le harcèlement, CE1", None), ("les dangers à la maison, CE1", None),
])
def test_l_analyse_reconnait_l_emc(phrase, attendu):
    requete = analyse.analyser(phrase).requete
    assert requete["matiere"] == "emc"
    assert requete.get("attendu") == attendu
    if attendu:
        assert programmes.attendu(attendu) or programmes.theme(attendu)


@pytest.mark.parametrize("phrase, matiere", [("le vocabulaire des émotions, CE1", "francais"),
                                             ("les émotions en anglais, CE2", "anglais"),
                                             ("la Ve République en histoire, 3e", "histoire-geo"),
                                             ("la langue française au CE2", "francais")])
def test_rien_n_est_pris_aux_autres_matieres(phrase, matiere):
    assert analyse.analyser(phrase).requete["matiere"] == matiere


def test_une_question_d_emc_reste_a_relire():
    instance = {"type": "qcm", "titre": "Les symboles", "matiere": "emc", "niveau": "CE1", "notion": "les symboles",
                "questions": [{"enonce": "Quelle est la devise de la République ?",
                               "propositions": ["Liberté, Égalité, Fraternité", "Travail, Famille, Patrie", "Paix et Amour"],
                               "index_correct": 0, "explication": "La devise de la République est « Liberté, Égalité, Fraternité »."}]}
    assert [v.statut for v in n4_calcul.verifier(instance)] == ["a_relire"]
