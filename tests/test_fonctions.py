"""Lot 9, étape 9.7 : le générateur des fonctions, au CM1 et au CM2 (generateur/procedural/francais/fonctions.py ;
docs/Generateur-Procedural/lot-9-francais-cm1-cm2.md §6.5) — les tables (fonctions, groupes_nominaux,
phrases_complexes), chaque genre juste par construction, ce que chaque classe a le droit de voir, l'aiguillage
(seulement si les tables sont relues ; le partage avec les accords, la phrase et la conjugaison), un exercice de bout en
bout."""

import random
import shutil

import pytest

from generateur import procedural
from generateur.moteur import analyse, config, generation, registre
from generateur.moteur.validation import n3_pedagogie as n3, n4_francais
from generateur.moteur.validation.n2_schema import valider
from generateur.procedural import tables
from generateur.procedural.francais import fonctions as fo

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

def test_les_phrases_et_leurs_groupes():
    for p in t("fonctions").lignes:
        groupes = fo.groupes_de(p)
        assert [f for _, f in groupes].count("sujet") == 1 and [f for _, f in groupes].count("verbe") == 1
        texte = p["phrase"].replace(",", "").rstrip(".").lower()
        assert all(g.lower() in texte for g, _ in groupes), p["phrase"]
        # le CM1 : ni attribut ni sujet inversé ; les compléments circonstanciels de cause au CM2
        fonctions = [f for _, f in groupes]
        if p["depuis"] == "CM1":
            assert "attribut" not in fonctions and "cc_cause" not in fonctions
            assert fonctions.index("sujet") < fonctions.index("verbe")
    assert not [p for p in t("fonctions").lignes if " est annul" in p["phrase"]]  # le passif : écarté


def test_les_groupes_nominaux_et_les_phrases_complexes():
    for g in t("groupes_nominaux").lignes:
        assert g["noyau"] in g["groupe"].replace("'", " ").split()
        assert (g["epithete"] != "—") == (g["construction"] in ("det_nom_adj", "det_adj_nom"))
        assert (g["complement_du_nom"] != "—") == (g["construction"] == "det_nom_cdn") == (g["depuis"] == "CM2")
    for p in t("phrases_complexes").lignes:
        verbes = [v.strip() for v in p["verbes_conjugues"].split("|")]
        assert all(v in p["phrase"] for v in verbes) and (p["sorte"] == "simple") == (len(verbes) == 1)


# --- chaque genre, juste par construction -------------------------------------------------------------

@pytest.mark.parametrize("genre, niveau", [(g, n) for g in fo.GENRES for n in CM if n in fo.CLASSES_DU_GENRE[g.__name__]],
                         ids=lambda x: getattr(x, "__name__", x))
def test_chaque_genre_est_juste(genre, niveau):
    rng = random.Random(6)
    vus = set()
    for _ in range(200):
        try:
            s = genre(rng, niveau=niveau)
        except procedural.Retirer:
            continue
        q = procedural.question(s, s.enonce, rng)
        assert len(set(s.distracteurs)) >= 2 and s.reponse not in s.distracteurs
        assert not [x for r in n3.REGLES_PAR_QUESTION for x in r(1, q)], s.enonce
        assert n4_francais.verifier_question(1, q, fo.TITRE).statut != "faux", s.enonce
        nom = s.cle[0]
        if nom in ("sujet", "verbe", "fonction"):
            ligne = t("fonctions").filtrer(phrase=s.cle[1])[0]
            groupes = dict((f, g) for g, f in fo.groupes_de(ligne)) if nom != "fonction" else None
            if nom == "sujet":
                assert s.reponse == groupes["sujet"]
            elif nom == "verbe":
                assert s.reponse == groupes["verbe"]
            else:
                fonction = next(f for g, f in fo.groupes_de(ligne) if g == s.cle[2])
                assert s.reponse == fo.FONCTIONS[niveau][fonction]
            assert niveau == "CM2" or ligne["depuis"] == "CM1"
        elif nom == "noyau":
            assert s.reponse == t("groupes_nominaux").filtrer(groupe=s.cle[1])[0]["noyau"]
        elif nom == "structure_gn":
            assert s.reponse == fo.CONSTRUCTIONS[t("groupes_nominaux").filtrer(groupe=s.cle[1])[0]["construction"]]
        vus.add(s.cle)
    assert len(vus) >= 8


def test_au_cm1_les_complements_circonstanciels_ne_se_distinguent_pas():
    assert set(fo.FONCTIONS["CM1"].values()) >= {"un complément circonstanciel"}
    assert "un complément circonstanciel de lieu" not in fo.FONCTIONS["CM1"].values()
    assert "attribut" not in fo.FONCTIONS["CM1"]


# --- l'aiguillage, et un exercice de bout en bout ------------------------------------------------------

def test_jamais_propose_avant_la_relecture_de_ses_tables():
    if tables.relues("francais", fo.TABLES):
        pytest.skip("les tables des fonctions sont déjà relues dans le dépôt")
    assert procedural.aiguiller(analyse.analyser("le COD et le COI, CM1").requete) is None


@pytest.mark.parametrize("phrase, generateur, titres", [
    ("le COD et le COI, CM1", "fonctions", ["les compléments d'objet"]),
    ("les compléments circonstanciels, CM2", "fonctions", ["les compléments circonstanciels"]),
    ("le sujet du verbe, CM1", "fonctions", ["le sujet"]),
    ("le sujet inversé, CM2", "fonctions", ["le sujet"]),
    ("l'attribut du sujet, CM2", "fonctions", ["l'attribut du sujet"]),
    ("le nom noyau, CM1", "fonctions", ["le nom noyau"]),
    ("l'épithète, CM1", "fonctions", ["l'épithète"]),
    ("le complément du nom, CM2", "fonctions", ["le complément du nom"]),
    ("phrase simple et phrase complexe, CM2", "fonctions", ["la phrase complexe"]),
    ("identifier le verbe conjugué, CM1", "fonctions", ["le verbe conjugué"]),
    ("les fonctions dans la phrase, CM1", "fonctions", []),
    # le partage : l'accord (les accords), les pronoms (la phrase)
    ("l'accord de l'attribut du sujet, CM2", "accords", ["l'attribut du sujet"]),
    ("l'accord du sujet et du verbe, CM1", "accords", ["l'accord du sujet et du verbe"]),
    ("l'accord dans le groupe nominal, CM1", "accords", ["l'accord dans le groupe nominal"]),
    ("les pronoms personnels sujets, CM1", "phrase", ["les pronoms personnels"]),
])
def test_l_aiguillage(relues, phrase, generateur, titres):
    requete = analyse.analyser(phrase).requete
    assert procedural.aiguiller(requete) == generateur
    assert procedural.selection(procedural.notions()[generateur], requete, requete["niveau"]).titres == titres


def test_le_cod_au_ce2_part_au_modele(relues):
    assert procedural.aiguiller(analyse.analyser("le COD, CE2").requete) is None


@pytest.mark.parametrize("phrase, nombre", [("les fonctions dans la phrase, CM1", 10), ("le COD et le COI, CM2", 8),
                                            ("le groupe nominal, CM2", 8)])
def test_un_exercice_de_bout_en_bout(relues, dossiers, phrase, nombre):
    demande = {**analyse.analyser(phrase).requete, "nb_questions": nombre}
    instance = generation.generer(demande, "qcm", "maquette", mode="procedural", graine=2)
    valider(instance, registre.charger("qcm").schema, meta_autorise=True)
    meta = instance["meta"]
    assert (meta["origine"], meta["generateur"]) == ("procedural", "fonctions") and meta["validation"]["n3"]
    assert len({q["enonce"] for q in instance["questions"]}) == nombre
