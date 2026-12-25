"""Lot 9, étape 9.8 : le vocabulaire prolongé au CM1 et au CM2 (generateur/procedural/francais/vocabulaire.py ;
docs/Generateur-Procedural/lot-9-francais-cm1-cm2.md §6.6) — les tables (synonymes, suffixes, mots_frequents,
polysemie), chaque genre juste par construction, jamais deux synonymes parmi les propositions, ce que chaque classe a le
droit de voir, l'aiguillage (seulement si les tables sont relues), un exercice de bout en bout. Le cycle 2 garde ses
tables et ses genres."""

import random
import shutil

import pytest

from generateur import procedural
from generateur.moteur import analyse, config, generation, registre
from generateur.moteur.validation import n3_pedagogie as n3, n4_francais
from generateur.moteur.validation.n2_schema import valider
from generateur.procedural import tables
from generateur.procedural.francais import CYCLE_2
from generateur.procedural.francais import vocabulaire as v

CM = ("CM1", "CM2")
NOUVEAUX = ("synonyme", "relation", "suffixe", "suffixe_choix", "polysemie", "mot_frequent")


def t(nom):
    return tables.charger("francais", nom)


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


# --- les tables ----------------------------------------------------------------------------------

def test_les_synonymes_et_leurs_pieges():
    vus = set()
    for l in t("synonymes").lignes:
        pieges = l["pieges"].split()
        assert len(set(pieges)) == 3 and not {l["mot"], l["synonyme"]} & set(pieges)
        assert l["mot"] not in vus and l["synonyme"] not in vus  # un mot dans une seule paire
        vus |= {l["mot"], l["synonyme"]}


def test_une_paire_n_a_qu_une_relation():
    """« des synonymes », « des contraires », « des mots de la même famille » : jamais deux à la fois."""
    synonymes = {frozenset((l["mot"], l["synonyme"])) for l in t("synonymes").lignes}
    contraires = {frozenset((l["mot"], l["contraire"])) for l in t("contraires").lignes}
    familles = {frozenset((l["mot"], l["parent"])) for l in t("familles").lignes}
    assert not (synonymes & contraires) and not (synonymes & familles) and not (contraires & familles)


def test_les_suffixes_les_mots_frequents_et_la_polysemie():
    for l in t("suffixes").lignes:
        faux = l["faux_sens"].split(" | ")
        assert len(set(faux)) == 3 and l["sens"] not in faux
        assert l["suffixe"] not in l["pieges"].split() and len(l["pieges"].split()) >= 3
    for l in t("mots_frequents").lignes:
        pieges = l["pieges"].split(" | ")
        assert l["phrase"].count("…") == 1 and len(set(pieges)) == 3 and l["mot"] not in pieges
    par_mot = {}
    for l in t("polysemie").lignes:
        par_mot.setdefault(l["mot"], []).append(l)
    assert all(len(sens) >= 3 for sens in par_mot.values())
    assert all(len({s["sens"] for s in sens}) == len(sens) for sens in par_mot.values())


# --- chaque genre, juste par construction -------------------------------------------------------------

@pytest.mark.parametrize("genre, niveau", [(g, n) for g in v.GENRES for n in CM if n in v.CLASSES_DU_GENRE[g.__name__]],
                         ids=lambda x: getattr(x, "__name__", x))
def test_chaque_genre_du_cm_est_juste(genre, niveau):
    rng = random.Random(8)
    vus = set()
    for _ in range(200):
        try:
            s = genre(rng, niveau=niveau)
        except procedural.Retirer:
            continue
        q = procedural.question(s, s.enonce, rng)
        assert len(set(s.distracteurs)) >= 2 and s.reponse not in s.distracteurs
        assert not [x for r in n3.REGLES_PAR_QUESTION for x in r(1, q)], s.enonce
        assert n4_francais.verifier_question(1, q, v.TITRE).statut != "faux", s.enonce
        nom = s.cle[0]
        if nom == "synonyme":
            l = next(x for x in t("synonymes").lignes if s.cle[1] in (x["mot"], x["synonyme"]))
            assert {s.cle[1], s.reponse} == {l["mot"], l["synonyme"]} and set(s.distracteurs) == set(l["pieges"].split())
        elif nom in ("suffixe", "suffixe_choix"):
            l = t("suffixes").filtrer(mot=s.cle[1])[0]
            assert s.reponse == (l["sens"] if nom == "suffixe" else l["suffixe"])
        elif nom == "mot_frequent":
            assert s.reponse == s.cle[1] and s.reponse in [l["mot"] for l in t("mots_frequents").lignes]
        elif nom == "polysemie":
            l = next(x for x in t("polysemie").lignes if x["phrase"] == s.cle[1])
            assert s.reponse == l["sens"]
        vus.add(s.cle)
    assert len(vus) >= 8


def test_le_cycle_2_garde_ses_genres_et_ses_tables():
    for nom in NOUVEAUX:
        assert not set(v.CLASSES_DU_GENRE[nom]) & set(CYCLE_2)
    for niveau in CYCLE_2:
        assert procedural.tables_du_module(v, niveau) == v.TABLES
    assert "polysemie" not in procedural.tables_du_module(v, "CM1")


# --- l'aiguillage, et un exercice de bout en bout ------------------------------------------------------

def test_jamais_propose_avant_la_relecture_de_ses_tables():
    if tables.relues("francais", procedural.tables_du_module(v, "CM2")):
        pytest.skip("les tables du vocabulaire du CM sont déjà relues dans le dépôt")
    assert procedural.aiguiller(analyse.analyser("les synonymes, CM1").requete) is None


@pytest.mark.parametrize("phrase, titres", [
    ("les synonymes, CM1", ["les synonymes"]),
    ("synonymie et antonymie, CM1", ["les synonymes et les contraires"]),
    ("la polysémie, CM2", ["la polysémie"]),
    ("les mots qui ont plusieurs sens, CM2", ["la polysémie"]),
    ("les suffixes, CM1", ["les suffixes"]),
    ("les préfixes et les suffixes, CM2", ["les suffixes", "les préfixes"]),
    ("l'orthographe des mots fréquents, CM1", ["l'orthographe des mots fréquents"]),
    ("les mots invariables, CM2", ["l'orthographe des mots fréquents"]),
    ("comprendre un mot inconnu grâce à sa formation, CM2", ["la formation des mots"]),
    ("les relations entre les mots, CM1", ["les relations entre les mots"]),
    ("les contraires, CM2", ["les contraires"]),
    ("les familles de mots, CM1", ["les familles de mots"]),
])
def test_l_aiguillage(relues, phrase, titres):
    requete = analyse.analyser(phrase).requete
    assert procedural.aiguiller(requete) == "vocabulaire"
    assert procedural.selection(v, requete, requete["niveau"]).titres == titres


@pytest.mark.parametrize("phrase", ["les synonymes, CE2", "la polysémie, CM1"])
def test_ce_qu_une_classe_n_a_pas_part_au_modele(relues, phrase):
    assert procedural.aiguiller(analyse.analyser(phrase).requete) is None


@pytest.mark.parametrize("phrase, nombre", [("les synonymes et les contraires, CM1", 10), ("la polysémie, CM2", 8),
                                            ("l'orthographe des mots fréquents, CM2", 10)])
def test_un_exercice_de_bout_en_bout(relues, dossiers, phrase, nombre):
    demande = {**analyse.analyser(phrase).requete, "nb_questions": nombre}
    instance = generation.generer(demande, "qcm", "maquette", mode="procedural", graine=3)
    valider(instance, registre.charger("qcm").schema, meta_autorise=True)
    meta = instance["meta"]
    assert (meta["origine"], meta["generateur"]) == ("procedural", "vocabulaire") and meta["validation"]["n3"]
    assert len({q["enonce"] for q in instance["questions"]}) == nombre
