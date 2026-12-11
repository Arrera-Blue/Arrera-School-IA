"""Le critère de fin du lot 7 (docs/Generateur-Procedural/lot-7-education-musicale.md §6.7) : les 20 demandes réelles
(scripts/essais/criteres/lot-7-education-musicale.json : 6 au CP, 7 au CE1, 7 au CE2) vont au bon générateur et à la
bonne notion, par le chemin de l'interface (l'analyse par les règles, l'objectif proposé gardé, le formulaire non
complété), chacune avec assez de questions et sans avertissement ; les sons fabriqués, confirmés par N4 ; les 5 demandes
de pratique et d'œuvres partent au modèle (décisions 4 et 5 du 11/12) ; et ce que le premier passage a trouvé ne revient
pas : trop peu de questions dans une notion précise (l'intensité, la durée et la voix au CP ; les paramètres du son et
comment on joue d'un instrument au CE1), « le vocabulaire musical » lu comme du français, « la hauteur, l'intensité et
la durée d'un son » sans matière, deux questions qui se répondent l'une l'autre dans un même exercice."""

import json
import shutil
from pathlib import Path

import pytest

from generateur import procedural
from generateur.moteur import analyse, config, generation
from generateur.procedural import tables

DEMANDES = json.loads((Path(__file__).parents[1] / "scripts/essais/criteres/lot-7-education-musicale.json").read_text(encoding="utf-8"))
AIGU, FORT, LONG, RAPIDE = ["aigu et grave"], ["fort et doux"], ["long et court"], ["rapide et lent"]
VOIX, TEMPO, PARAMETRES = ["la voix"], ["le tempo"], ["les paramètres du son"]
FAMILLES, JEU = ["les familles d'instruments"], ["comment on en joue"]
# le générateur et les notions précises de chaque demande, dans l'ordre du fichier
ATTENDU = [("son", AIGU), ("son", FORT), ("ecoute", AIGU), ("son", VOIX), ("ecoute", LONG), ("son", []),
           ("instruments", FAMILLES), ("son", TEMPO), ("ecoute", []), ("son", VOIX), ("instruments", JEU),
           ("son", AIGU + FORT + LONG), ("ecoute", RAPIDE),
           ("instruments", FAMILLES), ("son", PARAMETRES), ("son", PARAMETRES), ("ecoute", FORT), ("son", []),
           ("instruments", JEU), ("ecoute", AIGU + LONG)]
PRATIQUE = ["les grands compositeurs, CE2", "les grandes œuvres du patrimoine musical, CE1", "inventer une petite mélodie, CE1",
            "les émotions ressenties en écoutant une musique, CE2", "la pulsation et le rythme, CP"]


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
    assert requete["matiere"] == "education-musicale"
    exercice = generation.generer({"type": "qcm", **requete}, "qcm", "maquette", mode="auto", graine=demande["graine"])
    meta = exercice["meta"]
    assert meta["origine"] == "procedural" and meta["avertissements"] == []
    assert len(exercice["questions"]) == requete["nb_questions"]
    assert not any("retiree" in q for q in meta["questions"])
    # les sons fabriqués : la réponse refaite par N4 ; des tables relues : rien ne se recalcule
    assert set(meta["validation"]["n4_questions"]) == ({"verifie"} if attendu[0] == "ecoute" else {"a_relire"})


@pytest.mark.parametrize("phrase", PRATIQUE)
def test_la_pratique_et_les_oeuvres_partent_au_modele(phrase):
    requete = analyse.analyser(phrase).requete
    assert requete["matiere"] == "education-musicale" and procedural.aiguiller(requete) is None
