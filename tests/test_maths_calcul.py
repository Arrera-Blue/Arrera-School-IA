"""Lot 5, étape 5.2 : le calcul du CP au CE2 (generateur/procedural/maths/calcul.py ;
docs/Generateur-Procedural/lot-5-maths-cycle-2.md §4) — les faits que le programme nomme, chaque genre juste et
**confirmé par N4** (n4_calcul, et validation/n4_cycle_2.py pour les autres formulations), des erreurs d'élève pour
mauvaises réponses, les notions précises (« les soustractions posées »), l'aiguillage, un exercice de bout en bout."""

import random
import re
from collections import defaultdict

import pytest

from generateur import procedural
from generateur.moteur import analyse, config, generation, registre
from generateur.moteur.validation import n3_pedagogie as n3
from generateur.moteur.validation.n2_schema import valider
from generateur.moteur.validation.n3_pedagogie import cle_de_comparaison
from generateur.moteur.validation.n4_calcul import FAUX, VERIFIE, verifier_question
from generateur.procedural import Retirer
from generateur.procedural.maths import calcul as m

TIRAGES = 300
GENRES = [(g, c) for g in m.GENRES for c in m.CLASSES_DU_GENRE[g.__name__]]


@pytest.fixture
def dossiers(tmp_path, monkeypatch):
    vrai_chemin = config.chemin
    monkeypatch.setattr(config, "chemin", lambda nom: vrai_chemin(nom) if nom == "types" else tmp_path / nom)
    return tmp_path


def mots_hors_nombres(enonce: str) -> int:
    return len(re.findall(r"[^\W\d_]+(?:['-][^\W\d_]+)*", enonce))


def nombres_de(texte: str) -> list[int]:
    return [int(re.sub(r"\D", "", t)) for t in re.findall(r"\d{1,3}(?:[  ]\d{3})*", texte)]


# --- les erreurs d'élève --------------------------------------------------------------------------------------------

def test_les_erreurs_d_eleve():
    assert m._sans_retenue(47, 38) == 75 and m._sans_retenue(385, 247) == 522  # la retenue oubliée
    assert m._chiffre_a_chiffre(52, 38) == 26 and m._chiffre_a_chiffre(403, 167) == 364  # le plus petit du plus grand
    assert 75 in m._erreurs(47, "+", 38) and 26 in m._erreurs(52, "−", 38)
    assert {48, 49, 63, 15} <= set(m._erreurs(7, "×", 8))  # les tables voisines, l'addition à la place


def test_les_faits_que_le_programme_nomme():
    """« Connaitre des faits multiplicatifs usuels » (CE1, CE2) et « les doubles et les moitiés de nombres usuels » (CP) :
    les listes du programme, recopiées."""
    assert m.DOUBLES["CP"] == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 20, 30, 40, 50]
    assert m.MOITIES["CP"] == [2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 40, 60, 80, 100]
    assert {25, 35, 45, 150, 250, 500} <= set(m.DOUBLES["CE1"]) and 1000 in m.MOITIES["CE1"]
    assert {60, 75, 400, 600} <= set(m.DOUBLES["CE2"]) and {120, 150, 800, 1200} <= set(m.MOITIES["CE2"])


# --- chaque genre ----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("genre, niveau", GENRES, ids=[f"{g.__name__}-{c}" for g, c in GENRES])
def test_chaque_genre_est_confirme_par_n4(genre, niveau):
    rng, cles, tires = random.Random(f"calcul-{genre.__name__}-{niveau}"), defaultdict(set), 0
    for _ in range(TIRAGES):
        try:
            s = procedural._appeler(genre, rng, niveau)
        except Retirer:
            continue
        tires += 1
        q = procedural.question(s, s.enonce, rng)
        assert verifier_question(1, q).statut == VERIFIE, (s.enonce, q["propositions"], verifier_question(1, q))
        q_fausse = {**q, "index_correct": (q["index_correct"] + 1) % len(q["propositions"])}
        assert verifier_question(1, q_fausse).statut == FAUX, q_fausse
        assert len(set(q["propositions"])) == len(q["propositions"]) >= 3
        assert len({cle_de_comparaison(p) for p in q["propositions"]}) == len(q["propositions"])
        bloquants = [c.message for regle in n3.REGLES_PAR_QUESTION for c in regle(1, q) if c.bloquant]
        assert not bloquants, (q, bloquants)
        assert mots_hors_nombres(s.enonce) <= 12, s.enonce
        assert all(x <= m.MAXIMUM[niveau] for x in nombres_de(s.enonce) + nombres_de(s.reponse)), s
        cles[n3.ce_qui_est_demande(q)].add(s.cle)  # l'énoncé, et la figure s'il y en a une (étape 5.7)
    assert tires > TIRAGES * 0.8
    assert all(len(c) == 1 for c in cles.values())


def test_les_tables_du_ce1():
    """« L'apprentissage des tables de multiplication s'étale sur l'année » : au CE1, les tables de 2, 3, 4, 5 et 10."""
    rng = random.Random(1)
    for _ in range(TIRAGES):
        s = procedural._appeler(m.tables_multiplication, rng, "CE1")
        assert int(re.search(r"(\d+) ×", s.enonce)[1]) in (2, 3, 4, 5, 10), s.enonce


@pytest.mark.parametrize("notion, niveau, attendu", [
    ("les soustractions posées", "CE1", lambda s: s.genre == "calcul.posee" and "−" in s.enonce),
    ("les additions", "CP", lambda s: ("+" in s.enonce or s.genre == "calcul.complement") and "−" not in s.enonce),
    ("les soustractions", "CE1", lambda s: "−" in s.enonce),
    ("les multiplications posées", "CE2", lambda s: s.genre == "calcul.posee" and "×" in s.enonce),
    ("les tables de multiplication", "CE2", lambda s: s.genre == "calcul.tables_multiplication"),
    ("les doubles et les moitiés", "CP", lambda s: s.genre == "calcul.doubles_moities"),
    ("le calcul mental", "CE2", lambda s: s.genre.split(".")[1] in m.MENTAL),
])
def test_les_notions_precises(notion, niveau, attendu):
    choix = procedural.selection(m, {"notion": notion}, niveau)
    assert choix.genres
    for s in procedural.tirer("calcul", 10, random.Random(6), choix.genres, niveau, choix.criteres):
        assert attendu(s), (notion, s.enonce)


# --- l'aiguillage ---------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("demande, generateur", [
    ({"notion": "les additions", "matiere": "maths", "niveau": "CE1"}, "calcul"),
    ({"notion": "le calcul mental", "matiere": "maths", "niveau": "CE1"}, "calcul"),
    ({"notion": "les tables de multiplication", "matiere": "maths", "niveau": "CE2"}, "calcul"),
    ({"notion": "les soustractions posées", "matiere": "maths", "niveau": "CE2"}, "calcul"),
    ({"notion": "les doubles et les moitiés", "matiere": "maths", "niveau": "CP"}, "calcul"),
    ({"notion": "les nombres jusqu'à 100 et les additions", "matiere": "maths", "niveau": "CP"}, "calcul"),
    ({"attendu": "maths.ce1.calcul-mental.06", "matiere": "maths", "niveau": "CE1"}, "calcul"),
    # pas le calcul : la numération ; les fractions, les problèmes (étapes 5.3, 5.5) ; un tableau de données
    ({"notion": "les nombres jusqu'à 1000", "matiere": "maths", "niveau": "CE1"}, "numeration"),
    ({"notion": "l'addition de fractions", "matiere": "maths", "niveau": "CE2"}, "fractions_cycle_2"),
    ({"notion": "des problèmes d'addition", "matiere": "maths", "niveau": "CP"}, "problemes"),  # lot 5, étape 5.5
    ({"notion": "lire un tableau à double entrée", "matiere": "maths", "niveau": "CE1"}, None),
    # au collège, rien ne change
    ({"notion": "le calcul mental", "matiere": "maths", "niveau": "6e"}, "calcul_mental"),
])
def test_l_aiguillage(demande, generateur):
    assert procedural.aiguiller(demande) == generateur


@pytest.mark.parametrize("phrase", ["Du calcul mental pour mes CP", "Des additions posées pour mes CE1",
                                    "Les tables de multiplication pour des CE2, 10 questions"])
def test_une_phrase_d_enseignant_arrive_au_calcul(phrase):
    requete = analyse.analyser(phrase).requete
    assert requete["matiere"] == "maths" and procedural.aiguiller(requete) == "calcul", requete


@pytest.mark.parametrize("niveau", ["CP", "CE1", "CE2"])
def test_un_exercice_de_bout_en_bout(dossiers, niveau):
    demande = {"type": "qcm", "matiere": "maths", "niveau": niveau, "notion": "le calcul", "nb_questions": 12}
    instance = generation.generer(demande, "qcm", "maquette", mode="procedural", graine=9)
    valider(instance, registre.charger("qcm").schema, meta_autorise=True)
    meta = instance["meta"]
    assert (meta["origine"], meta["generateur"]) == ("procedural", "calcul")
    assert set(meta["validation"]["n4_questions"]) == {VERIFIE}


@pytest.mark.parametrize("notion, niveau", [("les doubles et les moitiés", "CP"), ("les tables de multiplication", "CE1"),
                                            ("les soustractions posées", "CE2"), ("les mots des opérations", "CE2"),
                                            ("le sens de la multiplication", "CP"), ("les compléments", "CP")])
def test_un_exercice_d_une_seule_notion(dossiers, notion, niveau):
    demande = {"type": "qcm", "matiere": "maths", "niveau": niveau, "notion": notion, "nb_questions": 10}
    instance = generation.generer(demande, "qcm", "maquette", mode="procedural", graine=13)
    assert instance["meta"]["generateur"] == "calcul" and len({q["enonce"] for q in instance["questions"]}) == 10
    assert set(instance["meta"]["validation"]["n4_questions"]) == {VERIFIE}
