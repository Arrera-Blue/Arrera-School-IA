"""Lot 4, étape 4.5 : les générateurs de la République, de la sécurité et des droits de l'enfant (generateur/procedural/
emc/ ; docs/Generateur-Procedural/lot-4-emc.md §6.5) — les tables (chaque ligne sourcée, une seule bonne réponse), chaque
question lue telle quelle dans sa table, l'aiguillage depuis la phrase de l'enseignant (les jugements au modèle), un
exercice de bout en bout."""

import random
import shutil

import pytest

from generateur import procedural, programmes
from generateur.moteur import analyse, config, generation, registre
from generateur.moteur.validation import n3_pedagogie as n3
from generateur.moteur.validation.n2_schema import valider
from generateur.procedural import tables
from generateur.procedural.emc import droits, republique, securite

MODULES = (republique, securite, droits)
LIGNES = [(m, l) for m in MODULES for t in m.TABLES for l in tables.charger("emc", t).lignes]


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


def classes(module, genre):
    return getattr(module, "CLASSES_DU_GENRE", {}).get(genre.__name__, module.NIVEAUX)


def mauvaises(ligne):
    return [m.strip() for m in ligne["mauvaises"].split("|")]


# --- les tables ----------------------------------------------------------------------------------------

@pytest.mark.parametrize("module", MODULES, ids=lambda m: m.NOM)
def test_chaque_table_cite_ses_sources_et_les_dit_toutes(module):
    for nom in module.TABLES:
        table = tables.charger("emc", nom)
        assert {l["source"] for l in table.lignes} == set(table.sources)
        assert {l["genre"] for l in table.lignes} == {g.__name__ for g in module.GENRES}
        assert len({l["question"] for l in table.lignes}) == len(table.lignes)  # N3 refuse deux énoncés identiques


@pytest.mark.parametrize("module, ligne", LIGNES, ids=lambda x: x["question"][:40] if isinstance(x, dict) else x.NOM)
def test_chaque_ligne_a_une_seule_bonne_reponse(module, ligne):
    m = mauvaises(ligne)
    assert len(m) >= 3 and len(set(m)) == len(m) and ligne["reponse"] not in m
    assert ligne["note"] and ligne["explication"]


def test_aucune_mauvaise_reponse_ne_repondrait_aussi():
    """Le 112 oriente vers tous les services : jamais une mauvaise réponse ; le 17 répond aussi à un enfant en danger ;
    le SAMU et les pompiers se relaient : jamais l'un pour l'autre parmi les services publics."""
    for module, l in LIGNES:
        assert "le 112" not in mauvaises(l)
        if l["reponse"] == "le 119":
            assert "le 17" not in mauvaises(l) and "le 3018" not in mauvaises(l)
        if l["genre"] == "service_public":
            assert not {"le SAMU", "les pompiers", "la police (Police secours)"} & set(mauvaises(l))


# --- chaque question, lue dans sa table ----------------------------------------------------------------

CAS = [(m, g, n) for m in MODULES for g in m.GENRES for n in ("CP", "CE1", "CE2") if n in classes(m, g)]


@pytest.mark.parametrize("module, genre, niveau", CAS, ids=lambda x: getattr(x, "NOM", getattr(x, "__name__", x)))
def test_chaque_question_est_celle_de_sa_table(module, genre, niveau):
    rang = ("CP", "CE1", "CE2").index(niveau)
    lignes = [l for t in module.TABLES for l in tables.charger("emc", t).lignes]
    rng = random.Random(7)
    for _ in range(80):
        q = procedural._appeler(genre, rng, niveau)
        ligne = next(l for l in lignes if l["question"] == q.enonce)
        assert q.reponse == ligne["reponse"] and ligne["genre"] == genre.__name__
        assert ("CP", "CE1", "CE2").index(ligne["classe"]) <= rang
        assert set(q.distracteurs) <= set(mauvaises(ligne))
        assert not [x for r in n3.REGLES_PAR_QUESTION for x in r(1, procedural.question(q, q.enonce, rng))]


@pytest.mark.parametrize("module", MODULES, ids=lambda m: m.NOM)
def test_les_objectifs_sont_ceux_du_programme(module):
    for par_classe in module.ATTENDUS.values():
        for ids in par_classe.values():
            assert all(programmes.attendu(i) for i in ids)


# --- l'aiguillage, depuis la phrase de l'enseignant ----------------------------------------------------

@pytest.mark.parametrize("phrase, generateur", [
    ("le président de la République CE2", "republique"),
    ("le rôle du maire, CE2", "republique"),
    ("Qui élit le maire ? CE2", "republique"),
    ("la laïcité au CE1", "republique"),
    ("la langue de la République, CE1", "republique"),
    ("les pompiers et la police, CE2", "republique"),
    ("les élections au CE2", "republique"),
    ("la sécurité du piéton au CP", "securite"),
    ("traverser la rue, CP", "securite"),
    ("les numéros d'urgence au CE1", "securite"),
    ("donner l'alerte au CE1", "securite"),
    ("les droits de l'enfant au CP", "droits"),
    ("la Convention internationale des droits de l'enfant, CE1", "droits"),
    # les jugements, et ce qu'aucune source lue ne fixe : au modèle
    ("le bien commun au CE2", None),
    ("le règlement de la classe CP", None),
    ("les dangers à la maison, CE1", None),
    ("le harcèlement, CE1", None),
    ("les premiers secours CE1", None),
    ("les émotions au CP", None),
])
def test_l_aiguillage(relues, phrase, generateur):
    assert procedural.aiguiller(analyse.analyser(phrase).requete) == generateur


def test_jamais_propose_tant_que_sa_table_n_est_pas_relue(relues):
    (relues / "relectures.yaml").write_text("{}\n", encoding="utf-8")
    for phrase in ("le rôle du maire, CE2", "la sécurité du piéton au CP", "les droits de l'enfant au CP"):
        assert procedural.aiguiller(analyse.analyser(phrase).requete) is None


@pytest.mark.parametrize("module, phrase, genres", [
    (republique, "les élections", {"president", "maire"}),
    (republique, "le maire et le conseil municipal", {"maire"}),
    (republique, "les pompiers", {"service_public"}),
    (securite, "le piéton", {"pieton"}),
    (securite, "les numéros d'urgence", {"urgence"}),
])
def test_les_notions_precises(module, phrase, genres):
    assert {g.__name__ for g in procedural.selection(module, {"notion": phrase}, "CE2").genres} == genres


# --- de bout en bout ------------------------------------------------------------------------------

@pytest.mark.parametrize("phrase, generateur, nombre", [
    ("la République et son fonctionnement, CE2", "republique", 12),
    ("la sécurité du piéton au CP", "securite", 6),
    ("le piéton et les numéros d'urgence, CE1", "securite", 12),
    ("les droits de l'enfant au CP", "droits", 6),
    ("les droits de l'enfant, CE1", "droits", 10),
])
def test_un_exercice_genere_de_bout_en_bout(relues, dossiers, phrase, generateur, nombre):
    demande = {**analyse.analyser(phrase).requete, "nb_questions": nombre}
    instance = generation.generer(demande, "qcm", "maquette", mode="procedural", graine=11)
    valider(instance, registre.charger("qcm").schema, meta_autorise=True)
    meta = instance["meta"]
    assert (meta["origine"], meta["generateur"]) == ("procedural", generateur) and meta["validation"]["n3"]
    assert instance["matiere"] == "emc" and len({q["enonce"] for q in instance["questions"]}) == nombre
