"""Lot 5, étape 5.1 : la numération du CP au CE2 (generateur/procedural/maths/numeration.py ;
docs/Generateur-Procedural/lot-5-maths-cycle-2.md §4) — l'écriture en lettres du programme, chaque genre juste et
**confirmé par N4** (validation/n4_numeration.py, un autre chemin), le champ des nombres de chaque classe, des énoncés
courts, l'aiguillage, un exercice de bout en bout."""

import random
import re
from collections import defaultdict

import pytest

from generateur import procedural
from generateur.moteur import analyse, config, generation, registre
from generateur.moteur.lecture import prononcable
from generateur.moteur.validation import n3_pedagogie as n3
from generateur.moteur.validation import n4_numeration as n4n
from generateur.moteur.validation.n2_schema import valider
from generateur.moteur.validation.n3_pedagogie import cle_de_comparaison
from generateur.moteur.validation.n4_calcul import FAUX, VERIFIE, verifier_question
from generateur.procedural import Retirer
from generateur.procedural.maths import numeration as m

TIRAGES = 300
GENRES = [(g, c) for g in m.GENRES for c in m.CLASSES_DU_GENRE[g.__name__]]


@pytest.fixture
def dossiers(tmp_path, monkeypatch):
    vrai_chemin = config.chemin
    monkeypatch.setattr(config, "chemin", lambda nom: vrai_chemin(nom) if nom == "types" else tmp_path / nom)
    return tmp_path


# --- l'écriture des nombres en lettres (décision 3 : celle du programme) ------------------------------------------

@pytest.mark.parametrize("n, mots", [
    # les exemples du programme (annexe 4 de l'arrêté du 22/10/2024)
    (31, "trente-et-un"), (34, "trente-quatre"), (35, "trente-cinq"), (59, "cinquante-neuf"),
    (635, "six-cent-trente-cinq"), (4635, "quatre-mille-six-cent-trente-cinq"), (10000, "dix-mille"),
    # les règles de 1990 : des traits d'union partout ; « cent » et « vingt » s'accordent s'ils finissent le nombre
    (21, "vingt-et-un"), (71, "soixante-et-onze"), (70, "soixante-dix"), (80, "quatre-vingts"), (81, "quatre-vingt-un"),
    (91, "quatre-vingt-onze"), (99, "quatre-vingt-dix-neuf"), (100, "cent"), (101, "cent-un"), (200, "deux-cents"),
    (201, "deux-cent-un"), (280, "deux-cent-quatre-vingts"), (1000, "mille"), (1200, "mille-deux-cents"),
    (2000, "deux-mille"), (17, "dix-sept"), (16, "seize"),
])
def test_l_ecriture_du_programme(n, mots):
    assert m.en_lettres(n) == mots


def test_n4_relit_chaque_nombre_par_un_autre_chemin():
    """De 0 à 10 000 : l'analyseur des mots de N4 retrouve chaque nombre écrit par le générateur (et num2words, l'autre
    contrôle : scripts/maths/verifier_nombres_en_lettres.py, 10 001 sur 10 001)."""
    assert all(n4n.en_nombre(m.en_lettres(n)) == n for n in range(10001))
    assert n4n.en_nombre("trente et un") == 31 and n4n.en_nombre("quatre vingt dix") == 90  # l'autre écriture aussi
    assert n4n.en_nombre("trente-et-chat") is None
    assert [n4n.rang_de(o) for o in ("premier", "deuxième", "quatrième", "neuvième", "dix-neuvième", "vingtième")] == \
        [1, 2, 4, 9, 19, 20]


# --- chaque genre ----------------------------------------------------------------------------------------------------

def mots_hors_nombres(enonce: str) -> int:
    """Les mots à lire, sans les nombres ni les lettres d'une suite (« A, B, C ») : au cycle 2, moins de 12."""
    return len([t for t in re.findall(r"[^\W\d_]+(?:['-][^\W\d_]+)*", enonce) if not re.fullmatch(r"[A-Z]", t)])


def nombres_de(texte: str) -> list[int]:
    return [int(re.sub(r"\D", "", t)) for t in re.findall(r"\d{1,3}(?:[  ]\d{3})*", texte)]


@pytest.mark.parametrize("genre, niveau", GENRES, ids=[f"{g.__name__}-{c}" for g, c in GENRES])
def test_chaque_genre_est_confirme_par_n4(genre, niveau):
    rng, cles, tires = random.Random(f"numeration-{genre.__name__}-{niveau}"), defaultdict(set), 0
    for _ in range(TIRAGES):
        try:
            s = procedural._appeler(genre, rng, niveau)
        except Retirer:
            continue
        tires += 1
        q = procedural.question(s, s.enonce, rng)
        assert verifier_question(1, q).statut == VERIFIE, (s.enonce, q["propositions"], verifier_question(1, q))
        # une mauvaise réponse annoncée est vue : N4 refait vraiment la réponse
        q_fausse = {**q, "index_correct": (q["index_correct"] + 1) % len(q["propositions"])}
        assert verifier_question(1, q_fausse).statut == FAUX, q_fausse
        assert len(set(q["propositions"])) == len(q["propositions"]) >= 3
        assert len({cle_de_comparaison(p) for p in q["propositions"]}) == len(q["propositions"])
        bloquants = [c.message for regle in n3.REGLES_PAR_QUESTION for c in regle(1, q) if c.bloquant]
        assert not bloquants, (q, bloquants)
        assert mots_hors_nombres(s.enonce) <= 12, s.enonce
        # le champ des nombres de la classe (dans l'énoncé et la bonne réponse)
        assert all(x <= m.MAXIMUM[niveau] for x in nombres_de(s.enonce) + nombres_de(s.reponse)), s
        cles[n3.ce_qui_est_demande(q)].add(s.cle)  # l'énoncé, et la figure s'il y en a une (étape 5.7)
    assert tires > TIRAGES * 0.8
    assert all(len(c) == 1 for c in cles.values())


def test_les_nombres_en_lettres_au_cp_jusqu_a_cinquante():
    rng = random.Random(2)
    for _ in range(TIRAGES):
        try:
            s = procedural._appeler(m.lettres, rng, "CP")
        except Retirer:
            continue
        assert all(n4n.en_nombre(p) is None or n4n.en_nombre(p) <= 50 for p in (s.reponse, *s.distracteurs)), s
        assert all(x <= 50 for x in nombres_de(s.enonce) + nombres_de(s.reponse)), s


def test_jamais_l_autre_ecriture_d_un_meme_nombre():
    """Décision 3 : les mauvaises réponses sont d'autres nombres, toujours bien écrits ; jamais « trente et un » à côté de
    « trente-et-un »."""
    rng = random.Random(3)
    for niveau in ("CP", "CE1", "CE2"):
        for _ in range(TIRAGES):
            try:
                s = procedural._appeler(m.lettres, rng, niveau)
            except Retirer:
                continue
            if s.enonce.startswith("Comment"):
                valeurs = [n4n.en_nombre(p) for p in (s.reponse, *s.distracteurs)]
                assert len(set(valeurs)) == 4 and all(" " not in p for p in (s.reponse, *s.distracteurs)), s
                assert all(p == m.en_lettres(v) for p, v in zip((s.reponse, *s.distracteurs), valeurs)), s


def test_une_limite_demandee_est_suivie():
    """« les nombres jusqu'à 50 » au CE1 : aucun nombre au-delà."""
    choix = procedural.selection(m, {"notion": "les nombres jusqu'à 50"}, "CE1")
    assert choix.titres == ["jusqu'à 50"]
    squelettes = procedural.tirer("numeration", 12, random.Random(5), choix.genres, "CE1", choix.criteres)
    for s in squelettes:
        assert all(x <= 50 for x in nombres_de(s.enonce) + nombres_de(s.reponse)), s


def test_les_mots_de_la_voix():
    assert prononcable("49 < 53") == "49 est plus petit que 53"
    assert prononcable("Dans 2 391, quel est le chiffre des centaines ?") == \
        "Dans 2391, quel est le chiffre des centaines ?"


# --- l'aiguillage ---------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("demande, generateur", [
    ({"notion": "les nombres jusqu'à 1000", "matiere": "maths", "niveau": "CE1"}, "numeration"),
    ({"notion": "comparer des nombres", "matiere": "maths", "niveau": "CP"}, "numeration"),
    ({"notion": "écrire les nombres en lettres", "matiere": "maths", "niveau": "CE2"}, "numeration"),
    ({"notion": "les dizaines et les unités", "matiere": "maths", "niveau": "CP"}, "numeration"),
    ({"notion": "nombres pairs et impairs", "matiere": "maths", "niveau": "CE1"}, "numeration"),
    ({"attendu": "maths.ce2.nombres-entiers.08", "matiere": "maths", "niveau": "CE2"}, "numeration"),
    # pas la numération : le calcul (étape 5.2), les décimaux, la parité au CP (pas au programme)
    ({"notion": "les additions de nombres à deux chiffres", "matiere": "maths", "niveau": "CE1"}, "calcul"),
    ({"notion": "le calcul mental", "matiere": "maths", "niveau": "CE1"}, "calcul"),
    ({"notion": "les nombres décimaux", "matiere": "maths", "niveau": "CE2"}, None),
    ({"notion": "pair ou impair", "matiere": "maths", "niveau": "CP"}, None),
    # au collège, rien ne change
    ({"notion": "le calcul mental", "matiere": "maths", "niveau": "6e"}, "calcul_mental"),
    ({"notion": "les nombres entiers", "matiere": "maths", "niveau": "6e"}, None),
])
def test_l_aiguillage(demande, generateur):
    assert procedural.aiguiller(demande) == generateur


@pytest.mark.parametrize("phrase", ["Un QCM sur les nombres jusqu'à 100 pour mes CP",
                                    "Comparer et ranger les nombres jusqu'à 1000, CE1",
                                    "Les nombres en lettres pour des CE2"])
def test_une_phrase_d_enseignant_arrive_a_la_numeration(phrase):
    requete = analyse.analyser(phrase).requete
    assert requete["matiere"] == "maths" and procedural.aiguiller(requete) == "numeration", requete


@pytest.mark.parametrize("niveau", ["CP", "CE1", "CE2"])
def test_un_exercice_de_bout_en_bout(dossiers, niveau):
    demande = {"type": "qcm", "matiere": "maths", "niveau": niveau, "notion": "la numération", "nb_questions": 10}
    instance = generation.generer(demande, "qcm", "maquette", mode="procedural", graine=8)
    valider(instance, registre.charger("qcm").schema, meta_autorise=True)
    meta = instance["meta"]
    assert (meta["origine"], meta["generateur"]) == ("procedural", "numeration")
    assert meta["validation"]["n4"] == VERIFIE and set(meta["validation"]["n4_questions"]) == {VERIFIE}
    assert len({q["enonce"] for q in instance["questions"]}) == 10


@pytest.mark.parametrize("notion, niveau", [("comparer des nombres", "CP"), ("nombres pairs et impairs", "CE1"),
                                            ("ranger les nombres", "CE2"), ("écrire les nombres en lettres", "CP"),
                                            ("les nombres ordinaux", "CE1")])
def test_un_exercice_d_une_seule_notion(dossiers, notion, niveau):
    """Dix questions d'une même notion précise : des énoncés tous différents (N3 refuse deux énoncés identiques dans un
    exercice : « Quel nombre est pair ? » dix fois l'aurait fait partir au modèle)."""
    demande = {"type": "qcm", "matiere": "maths", "niveau": niveau, "notion": notion, "nb_questions": 10}
    instance = generation.generer(demande, "qcm", "maquette", mode="procedural", graine=12)
    assert instance["meta"]["generateur"] == "numeration" and len(instance["questions"]) == 10
    assert len({q["enonce"] for q in instance["questions"]}) == 10
    assert set(instance["meta"]["validation"]["n4_questions"]) == {VERIFIE}
