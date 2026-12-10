"""Lot 6, étape 6.4 : le générateur des couleurs en peinture, du CP au CE2 (generateur/procedural/arts_plastiques/ ;
docs/Generateur-Procedural/lot-6-arts-plastiques.md §6.6) — la table (chaque ligne sourcée, une seule bonne réponse, la
convention de la peinture toujours dite, jamais le vert ni le violet en couleur chaude ou froide), chaque question lue
telle quelle dans la table, les pastilles d'un mélange (moteur/figures.py), l'aiguillage, un exercice de bout en bout."""

import random
import re
import shutil
import xml.dom.minidom

import pytest

from generateur import procedural, programmes
from generateur.moteur import analyse, config, figures, generation, registre
from generateur.moteur.validation import n3_pedagogie as n3
from generateur.moteur.validation.n2_schema import valider
from generateur.procedural import tables
from generateur.procedural.arts_plastiques import couleurs as c

TABLE = tables.charger("arts-plastiques", "couleurs")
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


# --- la table ----------------------------------------------------------------------------------------

def test_la_table_cite_ses_sources_et_ses_genres():
    assert {l["source"] for l in LIGNES} == set(TABLE.sources)
    assert {l["genre"] for l in LIGNES} == {g.__name__ for g in c.GENRES}
    assert len({l["question"] for l in LIGNES}) == len(LIGNES)  # N3 refuse deux énoncés identiques
    assert {k: sum(l["classe"] == k for l in LIGNES) for k in ("CP", "CE1", "CE2")} == {"CP": 9, "CE1": 18, "CE2": 2}


@pytest.mark.parametrize("ligne", LIGNES, ids=lambda l: l["question"][:45])
def test_chaque_ligne_a_une_seule_bonne_reponse(ligne):
    m = mauvaises(ligne)
    assert len(m) >= 3 and len(set(m)) == len(m) and ligne["reponse"] not in m
    textes = [ligne["reponse"], *m]
    # jamais « le rouge » face au « rouge magenta », ni « le bleu » face au « bleu cyan »
    assert not (any(re.search(r"\brouge\b(?! magenta)", x) for x in textes) and any("magenta" in x for x in textes))
    assert not (any(re.search(r"\bbleu\b(?! cyan)", x) for x in textes) and any("cyan" in x for x in textes))
    if ligne["genre"] in ("primaires", "melanges", "secondaires"):  # une convention : son cadre est toujours dit
        assert ligne["question"].startswith("En peinture") or "mélange" in ligne["question"]
    if ligne["genre"] == "chaudes_froides":  # décision 4 : les cas nets seulement
        assert not re.search(r"vert|violet", " ".join(textes + [ligne["question"]]))


def test_aucun_fait_discute_n_est_demande():
    """Le mélange des trois primaires (du brun selon la source, du noir selon la théorie des pigments) ; la lumière ; le
    noir à ajouter pour obtenir du vert (le jaune et le noir donnent un vert sombre)."""
    for l in LIGNES:
        texte = f"{l['question']} {l['reponse']} {l['mauvaises']}".lower()
        assert "trois couleurs primaires ?" not in l["question"] or l["genre"] == "primaires"
        assert "brun" not in texte and "lumière" not in texte and "écran" not in texte
        if "ajouter" in l["question"] and "obtenir du vert" in l["question"]:
            assert "noir" not in texte


def test_les_figures_de_la_table():
    avec = [l for l in LIGNES if l["figure"] != "non"]
    assert len(avec) == 9 and all(l["genre"] == "melanges" for l in avec)
    for l in avec:
        f = c._figure(l)
        assert len(f["couleurs"]) == 3 and f["couleurs"].count("?") == 1
        assert all(x == "?" or x in figures.TEINTES for x in f["couleurs"])
        # la couleur à trouver est la réponse : « du vert » → « ? » à droite, ou « du bleu cyan » → « ? » au milieu
        cachee = l["reponse"].removeprefix("du ").removeprefix("de l’").removeprefix("de la ")
        visibles = [x for x in f["couleurs"] if x != "?"]
        assert cachee not in visibles and all(x in l["question"] or x in ("vert", "orange", "violet") for x in visibles)


# --- chaque question, lue dans la table -----------------------------------------------------------------

CAS = [(g, n) for g in c.GENRES for n in ("CP", "CE1", "CE2") if n in c.CLASSES_DU_GENRE[g.__name__]]


@pytest.mark.parametrize("genre, niveau", CAS, ids=lambda x: getattr(x, "__name__", x))
def test_chaque_question_est_celle_de_la_table(genre, niveau):
    rang = ("CP", "CE1", "CE2").index(niveau)
    rng = random.Random(7)
    for _ in range(80):
        q = procedural._appeler(genre, rng, niveau)
        ligne = next(l for l in LIGNES if l["question"] == q.enonce)
        assert q.reponse == ligne["reponse"] and ligne["genre"] == genre.__name__
        assert ("CP", "CE1", "CE2").index(ligne["classe"]) <= rang
        assert set(q.distracteurs) <= set(mauvaises(ligne))
        assert q.figure == c._figure(ligne)
        assert not [x for r in n3.REGLES_PAR_QUESTION for x in r(1, procedural.question(q, q.enonce, rng))]


def test_les_objectifs_sont_ceux_du_programme():
    for par_classe in c.ATTENDUS.values():
        for ids in par_classe.values():
            assert all(programmes.attendu(i).qcm for i in ids)


# --- les pastilles d'un mélange ---------------------------------------------------------------------------

@pytest.mark.parametrize("couleurs", [["jaune", "bleu cyan", "?"], ["rouge magenta", "?", "violet"]])
def test_les_pastilles_sont_dessinees_sans_dire_la_reponse(couleurs):
    dessin = str(figures.svg({"genre": "melange", "couleurs": couleurs}))
    xml.dom.minidom.parseString(dessin)  # du XML valide
    assert "<script" not in dessin and "href" not in dessin
    for nom in couleurs:
        if nom != "?":  # chaque couleur montrée a son nom écrit (un élève daltonien lit le nom)
            assert f">{nom}</text>" in dessin and figures.TEINTES[nom] in dessin
    assert "vert" not in figures.libelle({"genre": "melange", "couleurs": couleurs})


# --- l'aiguillage --------------------------------------------------------------------------------------

@pytest.mark.parametrize("phrase, titres", [
    ("les couleurs primaires en arts plastiques, CE1", ["les couleurs primaires"]),
    ("les couleurs secondaires CE2", ["les couleurs secondaires"]),
    ("mélanger les couleurs au CP", ["les mélanges"]),
    ("les mélanges de couleurs : jaune et bleu, CP", ["les mélanges"]),
    ("un QCM d'arts plastiques sur les couleurs pour mes CE1", []),
    ("les couleurs chaudes et froides, CE2", ["les couleurs chaudes et froides"]),
    ("éclaircir et foncer une couleur, CE1", ["éclaircir et foncer"]),
])
def test_l_aiguillage_vers_les_couleurs(relues, phrase, titres):
    requete = analyse.analyser(phrase).requete
    assert requete["matiere"] == "arts-plastiques" and procedural.aiguiller(requete) == "couleurs"
    assert procedural.selection(c, requete, requete["niveau"]).titres == titres


@pytest.mark.parametrize("phrase", ["les œuvres d'art au CE2", "la peinture et le dessin, CP", "le modelage et la sculpture, CE1",
                                    "les couleurs complémentaires CE2", "les couleurs chaudes au CP"])
def test_ce_que_le_generateur_ne_fait_pas_part_au_modele(relues, phrase):
    requete = analyse.analyser(phrase).requete
    assert requete["matiere"] == "arts-plastiques" and procedural.aiguiller(requete) is None


def test_jamais_propose_tant_que_sa_table_n_est_pas_relue(relues):
    (relues / "relectures.yaml").write_text("{}\n", encoding="utf-8")
    assert procedural.aiguiller(analyse.analyser("mélanger les couleurs au CP").requete) is None


# --- de bout en bout --------------------------------------------------------------------------------------

@pytest.mark.parametrize("phrase, nombre", [("les couleurs en arts plastiques, CP", 8),
                                            ("les couleurs en arts plastiques, CE1", 12),
                                            ("les couleurs en arts plastiques, CE2", 12)])
def test_un_exercice_genere_de_bout_en_bout(relues, dossiers, phrase, nombre):
    demande = {**analyse.analyser(phrase).requete, "nb_questions": nombre}
    instance = generation.generer(demande, "qcm", "maquette", mode="procedural", graine=11)
    valider(instance, registre.charger("qcm").schema, meta_autorise=True)  # les figures comprises
    meta = instance["meta"]
    assert (meta["origine"], meta["generateur"]) == ("procedural", "couleurs") and meta["validation"]["n3"]
    assert instance["matiere"] == "arts-plastiques" and len({q["enonce"] for q in instance["questions"]}) == nombre
    assert set(meta["validation"]["n4_questions"]) == {"a_relire"}
