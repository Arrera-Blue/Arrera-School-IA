"""Le critère de fin du lot 6 (docs/Generateur-Procedural/lot-6-arts-plastiques.md §6.8) : les 20 demandes réelles
(scripts/essais/criteres/lot-6-arts-plastiques.json : 6 au CP, 7 au CE1, 7 au CE2) vont au bon générateur et à la bonne
notion, par le chemin de l'interface (l'analyse par les règles, l'objectif proposé gardé, le formulaire non complété),
chacune avec assez de questions et sans avertissement ; les 5 demandes de pratique partent au modèle (décisions 7 et 9
du 10/12) ; et ce que le premier passage a trouvé ne revient pas : trop peu de questions dans une notion précise (les
primaires, les mélanges, les domaines, éclaircir et foncer au CP ; les couleurs chaudes et froides, les secondaires, les
outils), « quelles couleurs mélanger » lu comme des sciences, les outils pour « dessiner » qui tiraient les domaines."""

import json
import shutil
from pathlib import Path

import pytest

from generateur import procedural
from generateur.moteur import analyse, config, generation
from generateur.procedural import tables

DEMANDES = json.loads((Path(__file__).parents[1] / "scripts/essais/criteres/lot-6-arts-plastiques.json").read_text(encoding="utf-8"))
PRIMAIRES, MELANGES, NUANCES = ["les couleurs primaires"], ["les mélanges"], ["éclaircir et foncer"]
CHAUDES, SECONDAIRES = ["les couleurs chaudes et froides"], ["les couleurs secondaires"]
DOMAINES, OUTILS = ["les domaines"], ["les outils et les matériaux"]
# le générateur et les notions précises de chaque demande, dans l'ordre du fichier
ATTENDU = [("couleurs", PRIMAIRES), ("couleurs", MELANGES), ("techniques", DOMAINES), ("couleurs", NUANCES),
           ("techniques", OUTILS), ("couleurs", []),
           ("couleurs", PRIMAIRES + SECONDAIRES), ("couleurs", CHAUDES), ("couleurs", MELANGES), ("techniques", []),
           ("techniques", DOMAINES), ("couleurs", MELANGES), ("couleurs", []),
           ("couleurs", SECONDAIRES), ("couleurs", CHAUDES), ("techniques", DOMAINES), ("couleurs", []),
           ("couleurs", PRIMAIRES), ("techniques", OUTILS), ("techniques", [])]
PRATIQUE = ["les œuvres d'art au CE2", "les peintres célèbres, CE1", "décrire une œuvre d'art, CE2",
            "les couleurs complémentaires, CE2", "les contrastes de couleurs en arts plastiques, CE1"]


@pytest.fixture(autouse=True)
def relues(tmp_path, monkeypatch):
    """Les tables tenues pour relues, sur une copie : le critère juge le générateur, pas l'état de la relecture."""
    copie = tmp_path / "donnees"
    shutil.copytree(tables.DOSSIER, copie)
    monkeypatch.setattr(tables, "DOSSIER", copie)
    for matiere, nom in tables.lister():
        tables.relire(matiere, nom, "Essai")


@pytest.fixture
def dossiers(tmp_path, monkeypatch):
    vrai_chemin = config.chemin
    monkeypatch.setattr(config, "chemin", lambda nom: vrai_chemin(nom) if nom == "types" else tmp_path / nom)


def suivre(phrase: str) -> tuple[str | None, list[str]]:
    requete = analyse.analyser(phrase).requete
    generateur = procedural.aiguiller(requete)
    if generateur is None:
        return None, []
    return generateur, procedural.selection(procedural.notions()[generateur], requete, requete["niveau"]).titres


def test_les_classes_des_demandes():
    classes = [analyse.analyser(d["phrase"]).requete["niveau"] for d in DEMANDES]
    assert {c: classes.count(c) for c in set(classes)} == {"CP": 6, "CE1": 7, "CE2": 7}


@pytest.mark.parametrize("demande, attendu", list(zip(DEMANDES, ATTENDU)), ids=[d["phrase"] for d in DEMANDES])
def test_chaque_demande_donne_son_exercice(dossiers, demande, attendu):
    assert suivre(demande["phrase"]) == attendu
    requete = analyse.analyser(demande["phrase"]).requete
    assert requete["matiere"] == "arts-plastiques"
    exercice = generation.generer({"type": "qcm", **requete}, "qcm", "maquette", mode="auto", graine=demande["graine"])
    meta = exercice["meta"]
    assert meta["origine"] == "procedural" and meta["avertissements"] == []
    assert len(exercice["questions"]) == requete["nb_questions"]
    assert not any("retiree" in q for q in meta["questions"])
    assert set(meta["validation"]["n4_questions"]) == {"a_relire"}  # des tables relues : rien ne se recalcule


@pytest.mark.parametrize("phrase", PRATIQUE)
def test_la_pratique_part_au_modele(phrase):
    requete = analyse.analyser(phrase).requete
    assert requete["matiere"] == "arts-plastiques" and procedural.aiguiller(requete) is None


@pytest.mark.parametrize("phrase, generateur, titres", [
    ("Bonjour, je voudrais un QCM sur les couleurs primaires pour mes CE1. Merci !", "couleurs", PRIMAIRES),
    ("le mélange des couleurs, CE2", "couleurs", MELANGES),
    ("couleurs chaudes, couleurs froides, CE2", "couleurs", CHAUDES),
    ("foncer une couleur avec du noir, CE1", "couleurs", NUANCES),
    ("Quelles sont les couleurs primaires ? CE2", "couleurs", PRIMAIRES),
    ("les arts visuels : les couleurs, CE1", "couleurs", []),
    ("les couleurs de la peinture, CP", "couleurs", []),
    ("le collage et le modelage au CE2", "techniques", DOMAINES),
    ("les gestes des arts plastiques, CE2", "techniques", ["les gestes"]),
    ("la craie, le pinceau et la gomme, CP", "techniques", OUTILS),
    ("un QCM sur la photographie, CE1", "techniques", DOMAINES),
    ("les outils du peintre, CP", "techniques", OUTILS),
    ("le dessin et la peinture en arts visuels, CE1", "techniques", DOMAINES),
    ("les techniques de la sculpture, CE2", "techniques", DOMAINES),
    # ce que le générateur ne fait pas : au modèle
    ("les couleurs secondaires au CP", None, []),
    ("les couleurs chaudes au CP", None, []),
    ("les couleurs complémentaires, CE1", None, []),
    ("les peintres célèbres, CE1", None, []),
    ("les œuvres de Van Gogh, CE2", None, []),
    ("décrire un tableau, CE2", None, []),
])
def test_d_autres_facons_de_demander(phrase, generateur, titres):
    assert suivre(phrase) == (generateur, titres)
