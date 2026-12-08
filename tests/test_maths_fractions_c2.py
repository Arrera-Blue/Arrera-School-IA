"""Lot 5, étape 5.3 : les fractions du CE1 et du CE2 (generateur/procedural/maths/fractions_cycle_2.py ;
docs/Generateur-Procedural/lot-5-maths-cycle-2.md §4) — les dénominateurs du programme, des fractions d'au plus 1,
chaque genre juste et **confirmé par N4** (validation/n4_cycle_2.py), des énoncés que la voix ne trahit pas,
l'aiguillage, un exercice de bout en bout."""

import random
import re
from collections import defaultdict
from fractions import Fraction

import pytest

from generateur import procedural
from generateur.moteur import analyse, config, generation, registre
from generateur.moteur.lecture import prononcable
from generateur.moteur.validation import n3_pedagogie as n3
from generateur.moteur.validation.n2_schema import valider
from generateur.moteur.validation.n3_pedagogie import cle_de_comparaison
from generateur.moteur.validation.n4_calcul import FAUX, VERIFIE, verifier_question
from generateur.procedural import Retirer
from generateur.procedural.maths import fractions_cycle_2 as m

TIRAGES = 300
GENRES = [(g, c) for g in m.GENRES for c in m.CLASSES_DU_GENRE[g.__name__]]


@pytest.fixture
def dossiers(tmp_path, monkeypatch):
    vrai_chemin = config.chemin
    monkeypatch.setattr(config, "chemin", lambda nom: vrai_chemin(nom) if nom == "types" else tmp_path / nom)
    return tmp_path


def fractions_de(texte: str) -> list[tuple[int, int]]:
    return [(int(a), int(b)) for a, b in re.findall(r"(\d+)/(\d+)", texte)]


@pytest.mark.parametrize("a, b, mots", [(3, 8, "trois huitièmes"), (1, 2, "un demi"), (2, 3, "deux tiers"),
                                        (1, 4, "un quart"), (7, 10, "sept dixièmes"), (5, 12, "cinq douzièmes")])
def test_les_noms_des_fractions(a, b, mots):
    assert m.en_mots(a, b) == mots


@pytest.mark.parametrize("genre, niveau", GENRES, ids=[f"{g.__name__}-{c}" for g, c in GENRES])
def test_chaque_genre_est_confirme_par_n4(genre, niveau):
    rng, cles, tires = random.Random(f"fractions-{genre.__name__}-{niveau}"), defaultdict(set), 0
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
        assert len(re.findall(r"[^\W\d_]+(?:['-][^\W\d_]+)*", s.enonce)) <= 12, s.enonce
        # les fractions de l'énoncé et de la réponse : celles de la classe, au plus 1
        for a, b in fractions_de(s.enonce) + fractions_de(s.reponse):
            assert b in m.DENOMINATEURS[niveau] and Fraction(a, b) <= 1, s
        # écrire une fraction, les parts d'un tout : la voix ne dit pas la réponse dans l'énoncé (« 3 huitièmes »)
        if genre in (m.ecrire, m.parts):
            assert not re.search(rf"(?<!\w){re.escape(prononcable(s.reponse))}(?!\w)", prononcable(s.enonce)), s
        cles[n3.ce_qui_est_demande(q)].add(s.cle)  # l'énoncé, et la figure s'il y en a une (étape 5.7)
    assert tires > TIRAGES * 0.8
    assert all(len(c) == 1 for c in cles.values())


def test_au_ce1_les_calculs_a_meme_denominateur():
    rng = random.Random(4)
    for _ in range(TIRAGES):
        try:
            s = procedural._appeler(m.calculer, rng, "CE1")
        except Retirer:
            continue
        assert len({b for _, b in fractions_de(s.enonce)}) == 1, s.enonce


@pytest.mark.parametrize("demande, generateur", [
    ({"notion": "les fractions", "matiere": "maths", "niveau": "CE1"}, "fractions_cycle_2"),
    ({"notion": "comparer des fractions", "matiere": "maths", "niveau": "CE2"}, "fractions_cycle_2"),
    ({"notion": "l'addition de fractions", "matiere": "maths", "niveau": "CE2"}, "fractions_cycle_2"),
    ({"notion": "le numérateur et le dénominateur", "matiere": "maths", "niveau": "CE1"}, "fractions_cycle_2"),
    ({"attendu": "maths.ce2.fractions.01", "matiere": "maths", "niveau": "CE2"}, "fractions_cycle_2"),
    ({"notion": "les fractions", "matiere": "maths", "niveau": "CP"}, None),              # pas au programme du CP
    ({"notion": "les fractions et les nombres décimaux", "matiere": "maths", "niveau": "CE2"}, None),
    ({"notion": "les fractions", "matiere": "maths", "niveau": "6e"}, "fractions"),       # celui du collège
])
def test_l_aiguillage(demande, generateur):
    assert procedural.aiguiller(demande) == generateur


@pytest.mark.parametrize("phrase", ["Les fractions pour mes CE1", "Un QCM sur les fractions égales, CE2"])
def test_une_phrase_d_enseignant_arrive_aux_fractions(phrase):
    requete = analyse.analyser(phrase).requete
    assert requete["matiere"] == "maths" and procedural.aiguiller(requete) == "fractions_cycle_2", requete


@pytest.mark.parametrize("niveau", ["CE1", "CE2"])
def test_un_exercice_de_bout_en_bout(dossiers, niveau):
    demande = {"type": "qcm", "matiere": "maths", "niveau": niveau, "notion": "les fractions", "nb_questions": 12}
    instance = generation.generer(demande, "qcm", "maquette", mode="procedural", graine=10)
    valider(instance, registre.charger("qcm").schema, meta_autorise=True)
    assert (instance["meta"]["origine"], instance["meta"]["generateur"]) == ("procedural", "fractions_cycle_2")
    assert set(instance["meta"]["validation"]["n4_questions"]) == {VERIFIE}


@pytest.mark.parametrize("notion, niveau", [("comparer des fractions", "CE1"), ("les fractions égales", "CE2"),
                                            ("additionner des fractions", "CE2"), ("écrire les fractions", "CE1")])
def test_un_exercice_d_une_seule_notion(dossiers, notion, niveau):
    demande = {"type": "qcm", "matiere": "maths", "niveau": niveau, "notion": notion, "nb_questions": 10}
    instance = generation.generer(demande, "qcm", "maquette", mode="procedural", graine=14)
    assert len({q["enonce"] for q in instance["questions"]}) == 10
    assert set(instance["meta"]["validation"]["n4_questions"]) == {VERIFIE}
