"""Lot 4, étape 4.4 : le générateur des symboles de la République, du CP au CE2 (generateur/procedural/emc/ ;
docs/Generateur-Procedural/lot-4-emc.md §6.4) — la table (chaque ligne sourcée, aucun fait discuté), chaque question
lue telle quelle dans la table, l'aiguillage (les jugements au modèle), un exercice de bout en bout."""

import random
import shutil

import pytest

from generateur import procedural, programmes
from generateur.moteur import analyse, config, generation, registre
from generateur.moteur.validation import n3_pedagogie as n3
from generateur.moteur.validation.n2_schema import valider
from generateur.procedural import tables
from generateur.procedural.emc import symboles as s

LIGNES = tables.charger("emc", "symboles").lignes
COULEURS = {"bleu", "blanc", "rouge"}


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


# --- la table ----------------------------------------------------------------------------------------

def test_la_table_cite_ses_sources_et_les_dit_toutes():
    table = tables.charger("emc", "symboles")
    assert {l["source"] for l in LIGNES} == set(table.sources)
    assert len({l["question"] for l in LIGNES}) == len(LIGNES)  # N3 refuse deux énoncés identiques
    assert {l["genre"] for l in LIGNES} == {g.__name__ for g in s.GENRES}
    for c in ("CP", "CE1", "CE2"):  # au CP, assez de questions pour un exercice de 10 sur le drapeau
        assert sum(l["classe"] == c for l in LIGNES) >= 3
    assert sum(l["classe"] == "CP" and l["genre"] == "drapeau" for l in LIGNES) >= 10


@pytest.mark.parametrize("ligne", LIGNES, ids=lambda l: l["question"][:40])
def test_chaque_ligne_a_une_seule_bonne_reponse(ligne):
    mauvaises = [m.strip() for m in ligne["mauvaises"].split("|")]
    assert len(mauvaises) >= 3 and len(set(mauvaises)) == len(mauvaises)
    assert ligne["reponse"] not in mauvaises
    for m in mauvaises:  # jamais les couleurs du drapeau dans un autre ordre
        assert set(x.strip() for x in m.split(",")) != COULEURS


def test_aucun_fait_discute_n_est_demande():
    """Le coq (aucune source lue ne le dit officiel), la date où La Marseillaise devint l'hymne national (1795 ou
    1879), ce que commémore le 14 juillet (la prise de la Bastille ou la fête de la Fédération)."""
    for l in LIGNES:
        texte = f"{l['question']} {l['reponse']} {l['mauvaises']}".lower()
        assert "coq" not in texte and "1795" not in texte and "1879" not in texte
        assert "commémor" not in texte and "bastille" not in l["reponse"].lower()


# --- chaque question, lue dans la table ---------------------------------------------------------------

@pytest.mark.parametrize("niveau", ["CP", "CE1", "CE2"])
@pytest.mark.parametrize("genre", s.GENRES, ids=lambda g: g.__name__)
def test_chaque_question_est_celle_de_la_table(genre, niveau):
    if niveau not in s.CLASSES_DU_GENRE[genre.__name__]:
        pytest.skip("pas dans cette classe")
    rang = ("CP", "CE1", "CE2").index(niveau)
    rng = random.Random(7)
    for _ in range(100):
        q = procedural._appeler(genre, rng, niveau)
        ligne = next(l for l in LIGNES if l["question"] == q.enonce)
        assert q.reponse == ligne["reponse"]
        assert ligne["genre"] == genre.__name__ and ("CP", "CE1", "CE2").index(ligne["classe"]) <= rang
        assert set(q.distracteurs) <= {m.strip() for m in ligne["mauvaises"].split("|")}
        question = procedural.question(q, q.enonce, rng)
        assert not [x for r in n3.REGLES_PAR_QUESTION for x in r(1, question)]


def test_les_objectifs_du_generateur_sont_ceux_du_programme():
    for par_classe in s.ATTENDUS.values():
        for ids in par_classe.values():
            assert all(programmes.attendu(i) for i in ids)


# --- l'aiguillage ----------------------------------------------------------------------------------

@pytest.mark.parametrize("phrase, generateur", [
    ("un QCM sur le drapeau français pour mes CP", "symboles"),
    ("la Marseillaise CP", "symboles"),
    ("les symboles de la République au CE1", "symboles"),
    ("la devise de la République, CE1", "symboles"),
    ("Marianne et le 14 juillet, CE1", "symboles"),
    ("les symboles de la République, CE2", "symboles"),
    # les jugements, et ce que le générateur ne fait pas encore : au modèle
    ("les émotions au CP", None),
    ("les règles de l'école, CP", None),
    ("le sens de la devise au CE1", None),
    ("la devise de la République, CE2", None),  # « approfondir la compréhension de la devise » : un jugement
    ("le président de la République CE2", "republique"),  # un autre générateur (étape 4.5)
    ("les règles d'hygiène, CP", None),
])
def test_l_aiguillage(relues, phrase, generateur):
    assert procedural.aiguiller(analyse.analyser(phrase).requete) == generateur


def test_jamais_propose_tant_que_sa_table_n_est_pas_relue(relues):
    (relues / "relectures.yaml").write_text("{}\n", encoding="utf-8")
    assert procedural.aiguiller(analyse.analyser("les symboles de la République au CE1").requete) is None


@pytest.mark.parametrize("phrase, genres", [("Marianne et le 14 juillet, CE1", {"marianne", "fete"}),
                                            ("la Marseillaise, CE1", {"hymne"}),
                                            ("le drapeau tricolore, CE1", {"drapeau"})])
def test_les_notions_precises(phrase, genres):
    assert {g.__name__ for g in procedural.selection(s, {"notion": phrase}, "CE1").genres} == genres


# --- de bout en bout ------------------------------------------------------------------------------

@pytest.mark.parametrize("niveau, nombre", [("CP", 10), ("CE1", 12), ("CE2", 12)])
def test_un_exercice_genere_de_bout_en_bout(relues, dossiers, niveau, nombre):
    demande = {"type": "qcm", "matiere": "emc", "niveau": niveau, "notion": "les symboles de la République",
               "nb_questions": nombre}
    instance = generation.generer(demande, "qcm", "maquette", mode="procedural", graine=11)
    valider(instance, registre.charger("qcm").schema, meta_autorise=True)
    meta = instance["meta"]
    assert (meta["origine"], meta["generateur"]) == ("procedural", "symboles") and meta["validation"]["n3"]
    assert set(meta["tables"]) == {"emc/symboles"} and instance["matiere"] == "emc"
    assert len({q["enonce"] for q in instance["questions"]}) == nombre


def test_dix_questions_sur_le_drapeau_au_cp(relues, dossiers):
    demande = {**analyse.analyser("un QCM sur le drapeau français pour mes CP").requete, "nb_questions": 10}
    instance = generation.generer(demande, "qcm", "maquette", mode="procedural", graine=4)
    assert len({q["enonce"] for q in instance["questions"]}) == 10
