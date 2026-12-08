"""Lot 5, étape 5.7 : les figures dessinées par le programme (generateur/moteur/figures.py ;
docs/Generateur-Procedural/lot-5-maths-cycle-2.md §9.8) — une figure faite de nombres, bornée par le schéma, que le
modèle ne voit jamais ; un SVG sûr, dont le libellé ne dit pas la réponse ; N4 qui relit la figure ; N3 qui ne prend pas
pour des doublons deux questions au même énoncé et aux figures différentes ; la page, la relecture de l'enseignant, une
question modifiée à la main ; les formes dessinées ont bien leurs propriétés ; un exercice de bout en bout."""

import copy
import json
import math
import random
import re
import xml.etree.ElementTree as ET

import jsonschema
import pytest

from generateur import procedural
from generateur.moteur import banque, config, figures, generation, registre, rendu
from generateur.moteur.validation import n3_pedagogie as n3
from generateur.moteur.validation.n4_calcul import A_RELIRE, FAUX, VERIFIE, verifier_question

FIGURES = [
    {"genre": "horloge", "heures": 8, "minutes": 30},
    {"genre": "droite", "debut": 300, "pas": 100, "graduations": 8, "etiquettes": [0, 2], "fleche": 5},
    {"genre": "base_dix", "centaines": 3, "dizaines": 4, "unites": 7},
    {"genre": "forme", "nom": "triangle rectangle", "rotation": 45, "variante": 1},
    {"genre": "forme", "nom": "cercle", "rotation": 0, "variante": 0},
    {"genre": "parts", "forme": "disque", "parts": 8, "coloriees": 3},
    {"genre": "parts", "forme": "bande", "parts": 5, "coloriees": 2},
]


@pytest.fixture
def dossiers(tmp_path, monkeypatch):
    vrai_chemin = config.chemin
    monkeypatch.setattr(config, "chemin", lambda nom: vrai_chemin(nom) if nom == "types" else tmp_path / nom)
    return tmp_path


def schema_question() -> dict:
    return registre.charger("qcm").schema["properties"]["questions"]["items"]


# --- le format ---------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("figure", FIGURES, ids=lambda f: f["genre"])
def test_le_schema_accepte_chaque_figure(figure):
    q = {"enonce": "Quelle heure indique l'horloge ?", "figure": figure, "propositions": ["a", "b", "c"], "index_correct": 0,
         "explication": "Une explication assez longue."}
    jsonschema.validate(q, schema_question())


@pytest.mark.parametrize("figure", [
    {"genre": "horloge", "heures": 13, "minutes": 0},                         # hors du cadran
    {"genre": "horloge", "heures": 8, "minutes": 7},                          # de 5 en 5
    {"genre": "horloge", "heures": 8, "minutes": 0, "svg": "<script>"},       # rien d'autre que des nombres
    {"genre": "forme", "nom": "étoile", "rotation": 0, "variante": 0},        # une forme inconnue
    {"genre": "dessin", "svg": "<svg onload='alert(1)'/>"},                   # un genre inconnu
])
def test_le_schema_refuse_le_reste(figure):
    q = {"enonce": "Quelle heure indique l'horloge ?", "figure": figure, "propositions": ["a", "b", "c"], "index_correct": 0,
         "explication": "Une explication assez longue."}
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(q, schema_question())


def test_le_modele_ne_voit_jamais_la_figure():
    schema = registre.charger("qcm").schema
    assert "figure" not in generation.schema_de_sortie(schema, {})["properties"]["questions"]["items"]["properties"]
    assert "figure" in generation.schema_de_sortie(schema, {}, ecoute=True)["properties"]["questions"]["items"]["properties"]


# --- le dessin ---------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("figure", FIGURES, ids=lambda f: f["genre"])
def test_un_svg_sur_et_accessible(figure):
    dessin = str(figures.svg(figure))
    racine = ET.fromstring(dessin)  # du XML bien formé
    assert racine.get("role") == "img" and racine.get("aria-label") == figures.libelle(figure)
    assert "<script" not in dessin and not re.search(r"\son\w+=", dessin) and "href" not in dessin
    # le libellé ne dit pas la réponse : aucun nombre
    assert not re.search(r"\d", figures.libelle(figure))


def test_la_petite_aiguille_avance_avec_les_minutes():
    """8 h 30 : la petite aiguille est entre le 8 et le 9 (255°), la grande sur le 6 (180°)."""
    lignes = re.findall(r'<line x1="100" y1="100" x2="([\d.-]+)" y2="([\d.-]+)"',
                        str(figures.svg({"genre": "horloge", "heures": 8, "minutes": 30})))
    angles = [round(math.degrees(math.atan2(float(x) - 100, 100 - float(y))) % 360) for x, y in lignes]
    assert angles == [255, 180]


def _angles(points):
    """Les angles d'un polygone, en degrés."""
    n, angles = len(points), []
    for i in range(n):
        (ax, ay), (bx, by), (cx, cy) = points[i - 1], points[i], points[(i + 1) % n]
        u, v = (ax - bx, ay - by), (cx - bx, cy - by)
        angles.append(math.degrees(math.acos((u[0] * v[0] + u[1] * v[1]) / (math.hypot(*u) * math.hypot(*v)))))
    return angles


def _cotes(points):
    return [math.dist(points[i - 1], points[i]) for i in range(len(points))]


@pytest.mark.parametrize("variante", [0, 1, 2])
def test_les_formes_dessinees_ont_leurs_proprietes(variante):
    F = {nom: formes[variante] for nom, formes in figures.FORMES.items()}
    droit = lambda a: abs(a - 90) < 0.5  # noqa: E731
    assert all(droit(a) for a in _angles(F["carré"])) and len({round(c) for c in _cotes(F["carré"])}) == 1
    assert all(droit(a) for a in _angles(F["rectangle"])) and len({round(c) for c in _cotes(F["rectangle"])}) == 2
    assert sum(droit(a) for a in _angles(F["triangle rectangle"])) == 1 and droit(_angles(F["triangle rectangle"])[0])
    # un triangle quelconque : aucun angle presque droit, rien qui ressemble à un triangle rectangle
    assert all(abs(a - 90) > 12 for a in _angles(F["triangle"]))
    assert len({round(c) for c in _cotes(F["losange"])}) == 1 and not any(droit(a) for a in _angles(F["losange"]))
    assert all(abs(a - 90) > 12 for a in _angles(F["quadrilatère"]))
    assert len(F["pentagone"]) == 5 and len(F["hexagone"]) == 6


# --- N4 et N3 -----------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("enonce, figure, propositions, juste", [
    ("Quelle heure indique l'horloge ?", FIGURES[0], ["8 h 30", "6 h 40", "9 h 30", "8 h 06"], 0),
    ("Quel nombre la flèche montre-t-elle ?", FIGURES[1], ["305", "800", "700", "500"], 1),
    ("Quel nombre est représenté ?", FIGURES[2], ["14", "347", "374", "77"], 1),
    ("Quelle est cette figure ?", FIGURES[3], ["un triangle rectangle", "un carré", "un disque"], 0),
    ("Quelle fraction de la figure est coloriée ?", FIGURES[5], ["5/8", "3/5", "3/8", "8/3"], 2),
])
def test_n4_relit_la_figure(enonce, figure, propositions, juste):
    q = {"enonce": enonce, "figure": figure, "propositions": propositions, "index_correct": juste}
    assert verifier_question(1, q).statut == VERIFIE, verifier_question(1, q)
    assert verifier_question(1, {**q, "index_correct": (juste + 1) % len(propositions)}).statut == FAUX


def test_n4_sans_la_figure_annoncee():
    q = {"enonce": "Quelle heure indique l'horloge ?", "propositions": ["8 h 30", "6 h 40", "9 h 30"], "index_correct": 0}
    assert verifier_question(1, q).statut == A_RELIRE
    assert verifier_question(1, {**q, "figure": FIGURES[2]}).statut == A_RELIRE  # une autre figure que celle annoncée


def test_n3_distingue_les_figures():
    q = {"enonce": "Quelle heure indique l'horloge ?", "figure": FIGURES[0], "propositions": ["8 h 30", "6 h 40", "9 h 30"],
         "index_correct": 0, "explication": "La petite aiguille est entre le 8 et le 9."}
    autre = {**q, "figure": {"genre": "horloge", "heures": 3, "minutes": 0}}
    assert not n3.enonces_dupliques([q, autre])
    assert [c.bloquant for c in n3.enonces_dupliques([q, copy.deepcopy(q)])] == [True]
    # « la figure ci-dessous » : avec la figure, plus de « figure absente »
    regarde = {**q, "enonce": "Observe la figure ci-dessous. Quelle heure est-il ?"}
    assert not n3.figure_absente(1, regarde)
    assert n3.figure_absente(1, {k: v for k, v in regarde.items() if k != "figure"})


# --- la page, la relecture, une modification à la main ------------------------------------------------------------------

def exercice_a_figures(dossiers) -> dict:
    demande = {"type": "qcm", "matiere": "maths", "niveau": "CE1", "notion": "lire l'heure", "nb_questions": 6}
    return generation.generer(demande, "qcm", "maquette", mode="procedural", graine=3)


def test_un_exercice_de_bout_en_bout(dossiers):
    instance = exercice_a_figures(dossiers)
    assert instance["meta"]["generateur"] == "grandeurs"
    assert all(q["figure"]["genre"] == "horloge" for q in instance["questions"])
    assert set(instance["meta"]["validation"]["n4_questions"]) == {VERIFIE}
    html = rendu.rendre(instance, "qcm", voix=False)
    assert html.count('class="figure-dessin"') == 6 and html.count('aria-label="Une horloge à aiguilles."') == 6


def test_l_enseignant_voit_la_figure_et_ne_la_modifie_pas(dossiers):
    instance = exercice_a_figures(dossiers)
    banque.ecrire(instance)
    ident = instance["meta"]["id"]
    relue = banque.relecture(banque.charger(ident))["questions"][0]
    assert relue["figure"].startswith("data:image/svg+xml;base64,")
    q = banque.charger(ident)["questions"][0]
    modifiee = {k: v for k, v in q.items() if k != "figure"} | {"explication": "On lit d'abord la petite aiguille, puis la grande."}
    apres = banque.modifier_question(ident, 1, modifiee)
    assert apres["questions"][0]["figure"] == q["figure"]


@pytest.mark.parametrize("niveau, notion, generateur, genre", [
    ("CP", "lire l'heure", "grandeurs", "horloge"),
    ("CE1", "la demi-droite graduée", "numeration", "droite"),
    ("CP", "les dizaines avec des barres de dix", "numeration", "base_dix"),
    ("CE1", "colorier des fractions", "fractions_cycle_2", "parts"),
    ("CP", "reconnaitre les formes", "geometrie", "forme"),
])
def test_chaque_figure_par_une_demande(dossiers, niveau, notion, generateur, genre):
    demande = {"type": "qcm", "matiere": "maths", "niveau": niveau, "notion": notion, "nb_questions": 5}
    instance = generation.generer(demande, "qcm", "maquette", mode="procedural", graine=random.Random(notion).randint(0, 99))
    assert instance["meta"]["generateur"] == generateur
    assert {q["figure"]["genre"] for q in instance["questions"]} == {genre}
    assert set(instance["meta"]["validation"]["n4_questions"]) == {VERIFIE}
    json.dumps(instance)  # la figure reste du JSON simple
