"""Lot 9, étape 9.6 : la phrase prolongée au CM1 et au CM2 (generateur/procedural/francais/phrase.py ;
docs/Generateur-Procedural/lot-9-francais-cm1-cm2.md §6.4) — les tables à part (phrases_cm, negations, interrogations,
pronoms), chaque genre juste par construction, ce que chaque classe a le droit de voir, l'aiguillage (seulement si les
tables du CM sont relues), un exercice de bout en bout."""

import random
import shutil

import pytest

from generateur import procedural
from generateur.moteur import analyse, config, generation, registre
from generateur.moteur.validation import n3_pedagogie as n3, n4_francais
from generateur.moteur.validation.n2_schema import valider
from generateur.procedural import tables
from generateur.procedural.francais import phrase as ph

CM = ("CM1", "CM2")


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

def test_les_phrases_du_cm_et_leurs_natures():
    natures = set(ph.LIBELLES["CM2"]) | {"negation"}
    for p in t("phrases_cm").lignes:
        assert {n for _, n in ph.mots(p)} <= natures, p["phrase"]
        assert p["phrase"][-1] in ".?!" and "  " not in p["phrase"] and " ." not in p["phrase"] and " ," not in p["phrase"]
    # la table du cycle 2 ne change pas
    assert {p["depuis"] for p in t("phrases").lignes} == {"CP", "CE1", "CE2"}
    # au CM1, ni préposition ni conjonction de subordination interrogées ; au CM2, si
    assert "preposition" not in ph.LIBELLES["CM1"] and "conjonction_subordination" in ph.LIBELLES["CM2"]


def test_les_negations_les_interrogations_et_les_pronoms():
    for n in t("negations").lignes:
        erreurs = [e.strip() for e in n["erreurs"].split("|")]
        assert n["negative"] not in erreurs and len(set(erreurs)) == 3 and n["adverbe"] in n["negative"]
        assert n["negative"].startswith(n["affirmative"].split(" ")[0])
    for i in t("interrogations").lignes:
        assert i["intonation"] == i["declarative"][:-1] + " ?" and i["est_ce_que"].startswith("Est-ce qu")
        assert "-" in i["inversion"] and i["inversion"].endswith(" ?")
    for p in t("pronoms").lignes:
        assert p["pronom"] in ph.PRONOMS_DE[p["fonction"]] and p["pronom"] in p["avec_le_pronom"].lower().split()
        assert p["groupe"] in p["phrase"] and p["groupe"] not in p["avec_le_pronom"]
    assert {p["fonction"] for p in t("pronoms").lignes if p["depuis"] == "CM1"} == {"sujet", "cod"}
    assert {p["fonction"] for p in t("pronoms").lignes if p["depuis"] == "CM2"} == {"coi"}


# --- chaque genre, juste par construction -------------------------------------------------------------

@pytest.mark.parametrize("genre, niveau", [(g, n) for g in ph.GENRES for n in CM if n in ph.CLASSES_DU_GENRE[g.__name__]],
                         ids=lambda x: getattr(x, "__name__", x))
def test_chaque_genre_est_juste_au_cm(genre, niveau):
    rng = random.Random(4)
    vus = set()
    for _ in range(200):
        try:
            s = genre(rng, niveau=niveau)
        except procedural.Retirer:
            continue
        q = procedural.question(s, s.enonce, rng)
        assert len(set(s.distracteurs)) >= 2 and s.reponse not in s.distracteurs
        assert not [x for r in n3.REGLES_PAR_QUESTION for x in r(1, q)], s.enonce
        assert n4_francais.verifier_question(1, q, ph.TITRE).statut != "faux", s.enonce
        nom = s.cle[0]
        if nom == "nature":
            _, phrase, mot = s.cle
            ligne = next(p for p in t("phrases_cm").lignes if p["phrase"] == phrase)  # la table du CM seule, au CM
            nature = next(n for m, n in ph.mots(ligne) if m.lstrip("-") == mot)  # « Veux-tu » : le mot « tu »
            assert s.reponse == ph.LIBELLES[niveau][nature]
        elif nom == "negation_cm":
            ligne = t("negations").filtrer(affirmative=s.cle[1])[0]
            assert s.reponse == ligne["negative"] and (niveau == "CM2" or ligne["depuis"] == "CM1")
        elif nom == "interrogation":
            _, declarative, tournure = s.cle
            ligne = t("interrogations").filtrer(declarative=declarative)[0]
            assert s.reponse == ph.TOURNURES[tournure] and f"« {ligne[tournure]} »" in s.enonce
        elif nom == "pronom":
            ligne = next(p for p in t("pronoms").lignes if (p["phrase"], p["groupe"]) == s.cle[1:])
            assert s.reponse == ligne["pronom"] and (niveau == "CM2" or ligne["fonction"] != "coi")
        vus.add(s.cle)
    assert len(vus) >= 12


# --- l'aiguillage, et un exercice de bout en bout ------------------------------------------------------

def test_le_cm_attend_ses_tables_et_le_cycle_2_non():
    if tables.relues("francais", ph.TABLES_PAR_CLASSE["CM1"]):
        pytest.skip("les tables du CM sont déjà relues dans le dépôt")
    assert procedural.aiguiller(analyse.analyser("les types de phrases, CM1").requete) is None
    if tables.relues("francais", ph.TABLES):
        assert procedural.aiguiller(analyse.analyser("les types de phrases, CE1").requete) == "phrase"


@pytest.mark.parametrize("phrase, titres", [
    ("les conjonctions de coordination, CM1", ["les conjonctions de coordination"]),
    ("les conjonctions de subordination, CM2", ["les conjonctions de subordination"]),
    ("les prépositions, CM2", ["les prépositions"]),
    ("les pronoms personnels, CM2", ["les pronoms personnels"]),
    ("la forme interrogative, CM1", ["l'interrogation"]),
    ("les articles définis et indéfinis, CM1", ["les articles"]),
    ("les adverbes, CM1", ["les adverbes"]),
    ("la négation au passé composé, CM1", ["la forme négative"]),
    ("les types de phrases, CM1", ["les types de phrases"]),
])
def test_l_aiguillage(relues, phrase, titres):
    requete = analyse.analyser(phrase).requete
    assert procedural.aiguiller(requete) == "phrase"
    assert procedural.selection(ph, requete, requete["niveau"]).titres == titres


@pytest.mark.parametrize("phrase, nombre", [("la nature des mots, CM2", 10), ("les pronoms personnels, CM2", 8),
                                            ("transformer une phrase à la forme négative, CM1", 8)])
def test_un_exercice_de_bout_en_bout(relues, dossiers, phrase, nombre):
    demande = {**analyse.analyser(phrase).requete, "nb_questions": nombre}
    instance = generation.generer(demande, "qcm", "maquette", mode="procedural", graine=3)
    valider(instance, registre.charger("qcm").schema, meta_autorise=True)
    meta = instance["meta"]
    assert (meta["origine"], meta["generateur"]) == ("procedural", "phrase") and meta["validation"]["n3"]
    assert len({q["enonce"] for q in instance["questions"]}) == nombre
    assert {"francais/phrases", "francais/phrases_cm"} <= set(meta["tables"])
