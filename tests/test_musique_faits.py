"""Lot 7, étape 7.4 : les générateurs du vocabulaire du son et des familles d'instruments, du CP au CE2
(generateur/procedural/education_musicale/ ; docs/Generateur-Procedural/lot-7-education-musicale.md §6.5) — les tables
(chaque ligne sourcée par le TLFi ou le programme, une seule bonne réponse), chaque question lue telle quelle dans sa
table, l'aiguillage depuis la phrase de l'enseignant, un exercice de bout en bout."""

import random
import shutil

import pytest

from generateur import procedural, programmes
from generateur.moteur import analyse, config, generation, registre
from generateur.moteur.validation import n3_pedagogie as n3
from generateur.moteur.validation.n2_schema import valider
from generateur.procedural import tables
from generateur.procedural.education_musicale import instruments, son

MODULES = (son, instruments)
LIGNES = [(m, l) for m in MODULES for t in m.TABLES for l in tables.charger("education-musicale", t).lignes]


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
def test_chaque_table_cite_ses_sources(module):
    for nom in module.TABLES:
        table = tables.charger("education-musicale", nom)
        assert {l["source"] for l in table.lignes} == set(table.sources)
        assert {l["genre"] for l in table.lignes} == {g.__name__ for g in module.GENRES}
        assert len({l["question"] for l in table.lignes}) == len(table.lignes)
        assert all(s["url"].startswith(("https://www.cnrtl.fr/definition/", "https://www.education.gouv.fr/bo/"))
                   for s in table.sources.values())


@pytest.mark.parametrize("module, ligne", LIGNES, ids=lambda x: x["question"][:40] if isinstance(x, dict) else x.NOM)
def test_chaque_ligne_a_une_seule_bonne_reponse(module, ligne):
    m = mauvaises(ligne)
    assert len(m) >= 3 and len(set(m)) == len(m) and ligne["reponse"] not in m
    # jamais un synonyme de la réponse : « faible » face à « doux », « doucement » pour un tempo, le piano
    texte = f"{ligne['reponse']} {' '.join(m)}"
    assert "faible" not in m and "doucement" not in texte and "piano" not in texte


@pytest.mark.parametrize("module", MODULES, ids=lambda m: m.NOM)
def test_cinq_questions_des_la_premiere_classe_de_chaque_notion(module):
    """Une demande précise a ses 5 questions (le nombre par défaut) dès la première classe où sa notion est travaillée :
    l'intensité, la durée et la voix au CP, les paramètres et comment on joue au CE1 en manquaient (critère de fin)."""
    lignes = [l for t in module.TABLES for l in tables.charger("education-musicale", t).lignes]
    for genre in module.GENRES:
        premiere = ("CP", "CE1", "CE2").index(classes(module, genre)[0])
        assert sum(l["genre"] == genre.__name__ and ("CP", "CE1", "CE2").index(l["classe"]) <= premiere
                   for l in lignes) >= 5, genre.__name__


def test_deux_questions_qui_se_repondent_ne_viennent_ensemble_que_s_il_le_faut():
    """« Le contraire de chanter juste » et « le contraire de chanter faux » ont le même sujet : avec assez d'autres
    sujets, jamais tous deux dans un exercice (critère de fin)."""
    for graine in range(30):
        squelettes = procedural.tirer("son", 4, random.Random(graine), [son.voix], "CE1")
        sujets = [s.sujet for s in squelettes]
        assert len(set(sujets)) == len(sujets) and all(sujets)


# --- chaque question, lue dans sa table ----------------------------------------------------------------

CAS = [(m, g, n) for m in MODULES for g in m.GENRES for n in ("CP", "CE1", "CE2") if n in classes(m, g)]


@pytest.mark.parametrize("module, genre, niveau", CAS, ids=lambda x: getattr(x, "NOM", getattr(x, "__name__", x)))
def test_chaque_question_est_celle_de_sa_table(module, genre, niveau):
    rang = ("CP", "CE1", "CE2").index(niveau)
    lignes = [l for t in module.TABLES for l in tables.charger("education-musicale", t).lignes]
    rng = random.Random(7)
    for _ in range(60):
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
            assert ids and all(programmes.attendu(i).qcm for i in ids)


# --- l'aiguillage -----------------------------------------------------------------------------------

@pytest.mark.parametrize("phrase, generateur, titres", [
    ("aigu et grave, CP", "son", ["aigu et grave"]),
    ("fort et doux, CP", "son", ["fort et doux"]),
    ("la durée des sons : long et court, CP", "son", ["long et court"]),
    ("le tempo, CE2", "son", ["le tempo"]),
    ("les paramètres du son, CE2", "son", ["les paramètres du son"]),
    ("le timbre des instruments, CE2", "son", ["les paramètres du son"]),
    ("chanter juste ou faux, CE1", "son", ["la voix"]),
    ("un QCM d'éducation musicale sur le son, CE1", "son", []),
    ("les familles d'instruments, CE2", "instruments", ["les familles d'instruments"]),
    ("les instruments à cordes, à vent et à percussion, CE1", "instruments", ["les familles d'instruments"]),
    ("comment on joue de la flûte et du violon, CE1", "instruments", ["comment on en joue"]),
    # ce que les générateurs ne font pas : au modèle
    ("les instruments de musique pour des CP", None, []),
    ("les compositeurs célèbres, CE2", None, []),
    ("le rythme et la pulsation, CE1", None, []),
    ("les grandes œuvres de musique classique, CE2", None, []),
    ("chanter une comptine, CP", None, []),
])
def test_l_aiguillage(relues, phrase, generateur, titres):
    requete = analyse.analyser(phrase).requete
    assert requete["matiere"] == "education-musicale" and procedural.aiguiller(requete) == generateur
    if generateur:
        assert procedural.selection(procedural.notions()[generateur], requete, requete["niveau"]).titres == titres


def test_jamais_propose_tant_que_ses_tables_ne_sont_pas_relues(relues):
    (relues / "relectures.yaml").write_text("{}\n", encoding="utf-8")
    for phrase in ("aigu et grave, CP", "les familles d'instruments, CE2"):
        assert procedural.aiguiller(analyse.analyser(phrase).requete) is None


@pytest.mark.parametrize("phrase, generateur, nombre", [
    ("aigu et grave, CP", "son", 5), ("le vocabulaire du son en éducation musicale, CE1", "son", 12),
    ("le vocabulaire du son en éducation musicale, CE2", "son", 12),
    ("les familles d'instruments, CE1", "instruments", 8), ("les instruments de musique, CE2", "instruments", 12),
])
def test_un_exercice_genere_de_bout_en_bout(relues, dossiers, phrase, generateur, nombre):
    demande = {**analyse.analyser(phrase).requete, "nb_questions": nombre}
    instance = generation.generer(demande, "qcm", "maquette", mode="procedural", graine=11)
    valider(instance, registre.charger("qcm").schema, meta_autorise=True)
    meta = instance["meta"]
    assert (meta["origine"], meta["generateur"]) == ("procedural", generateur) and meta["validation"]["n3"]
    assert instance["matiere"] == "education-musicale" and len({q["enonce"] for q in instance["questions"]}) == nombre
