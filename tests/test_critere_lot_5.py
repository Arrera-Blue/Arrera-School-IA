"""Le critère de fin du lot 5 (docs/Generateur-Procedural/lot-5-maths-cycle-2.md §9.9) : les 20 demandes réelles
(scripts/essais/criteres/lot-5-maths.json : 6 au CP, 7 au CE1, 7 au CE2) vont au bon générateur et à la bonne notion,
par le chemin de l'interface (l'analyse par les règles, l'objectif proposé gardé, le formulaire non complété) ; N4
confirme chaque question calculée ; et ce que les deux passages ont trouvé ne revient pas : « les compléments à 10 » lus
comme du français, « les conversions » parties à l'estimation, les tables nommées non suivies, « 45 min » à côté de
« 1 h 45 min »."""

import json
import random
from pathlib import Path

import pytest

from generateur import procedural
from generateur.moteur import analyse, config, generation
from generateur.moteur.validation.n4_calcul import VERIFIE
from generateur.procedural.maths import calcul, grandeurs

DEMANDES = json.loads((Path(__file__).parents[1] / "scripts/essais/criteres/lot-5-maths.json").read_text(encoding="utf-8"))
# le générateur et les notions précises de chaque demande, dans l'ordre du fichier
ATTENDU = [("numeration", ["jusqu'à 100"]), ("calcul", ["les compléments à 10"]), ("grandeurs", ["lire l'heure"]),
           ("problemes", ["les problèmes additifs"]), ("geometrie", ["les figures planes"]),
           ("numeration", ["la décomposition des nombres"]), ("calcul", ["les tables de 2, 3, 4 et 5"]),
           ("fractions_cycle_2", []), ("grandeurs", ["la monnaie"]), ("numeration", ["jusqu'à 1000", "comparer", "ranger"]),
           ("problemes", ["les problèmes multiplicatifs"]), ("geometrie", ["les solides"]),
           ("numeration", ["la demi-droite graduée"]), ("grandeurs", ["les longueurs", "les masses", "les conversions"]),
           ("calcul", ["les opérations posées", "la multiplication"]), ("problemes", ["fois plus, fois moins"]),
           ("grandeurs", ["lire l'heure", "les durées"]), ("geometrie", ["les figures planes", "les axes de symétrie"]),
           ("estimer", ["les longueurs", "les masses"]), ("fractions_cycle_2", ["les égalités de fractions"])]


@pytest.fixture
def dossiers(tmp_path, monkeypatch):
    vrai_chemin = config.chemin
    monkeypatch.setattr(config, "chemin", lambda nom: vrai_chemin(nom) if nom == "types" else tmp_path / nom)


def suivre(phrase: str) -> tuple[str | None, list[str]]:
    """Le générateur et les notions précises, depuis la phrase de l'enseignant."""
    requete = analyse.analyser(phrase).requete
    generateur = procedural.aiguiller(requete)
    if generateur is None:
        return None, []
    return generateur, procedural.selection(procedural.notions()[generateur], requete, requete["niveau"]).titres


def test_les_classes_des_demandes():
    classes = [analyse.analyser(d["phrase"]).requete["niveau"] for d in DEMANDES]
    assert {c: classes.count(c) for c in set(classes)} == {"CP": 6, "CE1": 7, "CE2": 7}  # §7


@pytest.mark.parametrize("demande, attendu", list(zip(DEMANDES, ATTENDU)), ids=[d["phrase"] for d in DEMANDES])
def test_chaque_demande_donne_son_exercice(dossiers, demande, attendu):
    assert suivre(demande["phrase"]) == attendu
    requete = analyse.analyser(demande["phrase"]).requete
    assert requete["matiere"] == "maths"
    exercice = generation.generer({"type": "qcm", **requete}, "qcm", "maquette", mode="auto", graine=demande["graine"])
    meta = exercice["meta"]
    assert meta["origine"] == "procedural" and meta["avertissements"] == []
    assert len(exercice["questions"]) == requete["nb_questions"]
    assert not any("retiree" in q for q in meta["questions"])  # aucune question refusée sans bruit
    # N4 : jamais faux ; les questions calculées (un générateur sans table) toutes vérifiées
    statuts = meta["validation"]["n4_questions"]
    assert "faux" not in statuts
    if not getattr(procedural.notions()[attendu[0]], "TABLES", ()):
        assert set(statuts) == {VERIFIE}


# --- d'autres façons de demander ------------------------------------------------------------------------------------

@pytest.mark.parametrize("phrase, generateur, titres", [
    ("Bonjour, je voudrais un exercice sur les doubles et les moitiés pour mes CE1. Merci !", "calcul",
     ["les doubles et les moitiés"]),
    ("les nombres jusqu'à 50 au CP", "numeration", ["jusqu'à 50"]),
    ("la table de 4 pour des CE1", "calcul", ["la table de 4"]),
    ("les soustractions posées au CE2", "calcul", ["les opérations posées", "la soustraction"]),
    ("rendre la monnaie, CE2", "grandeurs", ["la monnaie"]),
    ("des problèmes avec la monnaie pour mes CE1", "problemes", ["les achats"]),
    ("les fractions coloriées, CE1", "fractions_cycle_2", ["les fractions coloriées"]),
    ("comparer des fractions au CE2", "fractions_cycle_2", ["comparer"]),
    ("les problèmes en deux étapes, CE2", "problemes", ["plusieurs étapes"]),
    ("le produit cartésien, CE2", "problemes", ["le produit cartésien"]),
    ("les solides en maths au CP", "geometrie", ["les solides"]),
    ("les unités de longueur, CE1", "grandeurs", ["les longueurs", "les conversions"]),
    ("l'ordre de grandeur des masses, CE2", "estimer", ["les masses"]),
    ("les nombres pairs et impairs, CE1", "numeration", ["pair ou impair"]),
    ("Pourriez-vous me faire un QCM sur la demi-droite graduée pour des CE2 ? Merci", "numeration", ["la demi-droite graduée"]),
    ("lire l'heure, CE1, 8 questions", "grandeurs", ["lire l'heure"]),
    ("les compléments à 10 pour des CP, 6 questions", "calcul", ["les compléments à 10"]),
    ("écrire les nombres en lettres jusqu'à 100, CE1", "numeration", ["jusqu'à 100", "écrire les nombres"]),
    ("le vocabulaire de la géométrie, CE2", "geometrie", ["le vocabulaire"]),
    ("le vocabulaire géométrique au CE1", "geometrie", ["le vocabulaire"]),
])
def test_d_autres_facons_de_demander(phrase, generateur, titres):
    assert suivre(phrase) == (generateur, titres)
    assert analyse.analyser(phrase).requete["matiere"] == "maths"


@pytest.mark.parametrize("phrase", ["la table de 7 au CE1",            # pas au programme du CE1 (2, 3, 4, 5, 10)
                                    "les compléments à 100, CP"])      # au CP : à 10 et à la dizaine supérieure
def test_ce_qui_part_au_modele(phrase):
    assert suivre(phrase) == (None, [])


@pytest.mark.parametrize("phrase, matiere", [("les compléments à 10, CP", "maths"), ("le complément du nom, CE2", "francais"),
                                             ("les compléments circonstanciels, CE2", "francais"),
                                             ("la demi-droite graduée, CE1", "maths"),
                                             ("le vocabulaire des émotions, CE1", "francais")])
def test_l_analyse(phrase, matiere):
    assert analyse.analyser(phrase).requete["matiere"] == matiere


# --- ce que les passages ont trouvé ---------------------------------------------------------------------------------

def test_les_tables_nommees_sont_suivies():
    rng = random.Random(1)
    for _ in range(200):
        s = procedural._appeler(calcul.tables_multiplication, rng, "CE1", {"table": ("2", "3", "4", "5")})
        assert not any(f"{t} ×" in s.enonce for t in (10, 6, 7, 8, 9)), s.enonce


def test_les_complements_a_10():
    rng = random.Random(2)
    for _ in range(200):
        s = procedural._appeler(calcul.complement, rng, "CP", {"cible": ("10",)})
        assert s.enonce.endswith("pour arriver à 10 ?") and 1 <= int(s.reponse) <= 9


@pytest.mark.parametrize("a, b, recoupe", [("45 min", "1 h 45 min", True), ("9 h", "9 h 30", True), ("2 h", "12 h", False),
                                           ("1 h 15 min", "1 h 45 min", False), ("3 h", "13 h", False)])
def test_une_duree_qui_se_lit_dans_une_autre(a, b, recoupe):
    assert grandeurs._recoupe(a, b) is recoupe


def test_jamais_une_duree_dans_une_autre():
    rng = random.Random(3)
    for niveau in ("CE1", "CE2"):
        for genre in (grandeurs.durees, grandeurs.horloge):
            for _ in range(200):
                try:
                    s = procedural._appeler(genre, rng, niveau)
                except procedural.Retirer:
                    continue
                propositions = [s.reponse, *s.distracteurs]
                assert not any(grandeurs._recoupe(x, y) for x in propositions for y in propositions), propositions
