"""Lot 6, étape 6.5 : le générateur des techniques des arts plastiques, du CP au CE2 (generateur/procedural/arts_plastiques/
techniques.py ; docs/Generateur-Procedural/lot-6-arts-plastiques.md §6.7) — la table (chaque ligne sourcée par le TLFi,
jamais deux domaines qui se recouvrent face à face), chaque question lue telle quelle dans la table, l'aiguillage, un
exercice de bout en bout."""

import random
import shutil

import pytest

from generateur import procedural, programmes
from generateur.moteur import analyse, config, generation, registre
from generateur.moteur.validation import n3_pedagogie as n3
from generateur.moteur.validation.n2_schema import valider
from generateur.procedural import tables
from generateur.procedural.arts_plastiques import techniques as t

TABLE = tables.charger("arts-plastiques", "techniques")
LIGNES = TABLE.lignes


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


def mauvaises(ligne):
    return [m.strip() for m in ligne["mauvaises"].split("|")]


def test_la_table_cite_ses_sources_et_ses_genres():
    assert {l["source"] for l in LIGNES} == set(TABLE.sources)
    assert all(TABLE.sources[s]["url"].startswith("https://www.cnrtl.fr/definition/") for s in TABLE.sources)
    assert {l["genre"] for l in LIGNES} == {g.__name__ for g in t.GENRES}
    assert len({l["question"] for l in LIGNES}) == len(LIGNES)


@pytest.mark.parametrize("ligne", LIGNES, ids=lambda l: l["question"][:45])
def test_chaque_ligne_a_une_seule_bonne_reponse(ligne):
    m = mauvaises(ligne)
    assert len(m) >= 3 and len(set(m)) == len(m) and ligne["reponse"] not in m
    faux = " ".join(m)
    # jamais deux domaines qui se recouvrent, l'un juste, l'autre donné faux : le modelage est une technique du
    # sculpteur ; un dessin peut se faire au pinceau (le TLFi)
    for a, b in (("modelage", "sculpture"), ("sculpture", "modelage"), ("peinture", "dessin"), ("dessin", "peinture")):
        assert not (a in ligne["reponse"] and b in faux)
    assert "assemblage" not in f"{ligne['reponse']} {faux}"  # son sens artistique, dans le TLFi : le mélange des couleurs


CAS = [(g, n) for g in t.GENRES for n in ("CP", "CE1", "CE2") if n in t.CLASSES_DU_GENRE[g.__name__]]


@pytest.mark.parametrize("genre, niveau", CAS, ids=lambda x: getattr(x, "__name__", x))
def test_chaque_question_est_celle_de_la_table(genre, niveau):
    rang = ("CP", "CE1", "CE2").index(niveau)
    rng = random.Random(7)
    for _ in range(60):
        q = procedural._appeler(genre, rng, niveau)
        ligne = next(l for l in LIGNES if l["question"] == q.enonce)
        assert q.reponse == ligne["reponse"] and ligne["genre"] == genre.__name__
        assert ("CP", "CE1", "CE2").index(ligne["classe"]) <= rang
        assert set(q.distracteurs) <= set(mauvaises(ligne)) and q.figure is None
        assert not [x for r in n3.REGLES_PAR_QUESTION for x in r(1, procedural.question(q, q.enonce, rng))]


def test_les_objectifs_sont_ceux_du_programme():
    for par_classe in t.ATTENDUS.values():
        for ids in par_classe.values():
            assert all(programmes.attendu(i).qcm for i in ids)


@pytest.mark.parametrize("phrase, generateur, titres", [
    ("la peinture et le dessin, CP", "techniques", ["les domaines"]),
    ("le modelage et la sculpture, CE1", "techniques", ["les domaines"]),
    ("le collage au CP", "techniques", ["les domaines"]),
    ("les outils des arts plastiques, CP", "techniques", ["les outils et les matériaux"]),
    ("les gestes : creuser, superposer, CE1", "techniques", ["les gestes"]),
    ("les techniques en arts plastiques, CE2", "techniques", []),
    # les couleurs ont leur générateur ; les œuvres partent au modèle
    ("les couleurs en peinture, CE1", "couleurs", []),
    ("les œuvres d'art au CE2", None, []),
    ("les peintres célèbres, CE2", None, []),
])
def test_l_aiguillage(relues, phrase, generateur, titres):
    requete = analyse.analyser(phrase).requete
    assert requete["matiere"] == "arts-plastiques" and procedural.aiguiller(requete) == generateur
    if generateur:
        assert procedural.selection(procedural.notions()[generateur], requete, requete["niveau"]).titres == titres


def test_jamais_propose_tant_que_sa_table_n_est_pas_relue(relues):
    (relues / "relectures.yaml").write_text("{}\n", encoding="utf-8")
    assert procedural.aiguiller(analyse.analyser("le collage au CP").requete) is None


@pytest.mark.parametrize("phrase, nombre", [("les techniques en arts plastiques, CP", 6),
                                            ("les techniques en arts plastiques, CE1", 10)])
def test_un_exercice_genere_de_bout_en_bout(relues, dossiers, phrase, nombre):
    demande = {**analyse.analyser(phrase).requete, "nb_questions": nombre}
    instance = generation.generer(demande, "qcm", "maquette", mode="procedural", graine=11)
    valider(instance, registre.charger("qcm").schema, meta_autorise=True)
    meta = instance["meta"]
    assert (meta["origine"], meta["generateur"]) == ("procedural", "techniques") and meta["validation"]["n3"]
    assert len({q["enonce"] for q in instance["questions"]}) == nombre
