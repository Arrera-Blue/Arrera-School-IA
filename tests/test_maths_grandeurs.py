"""Lot 5, étape 5.4 : les grandeurs du CP au CE2 (generateur/procedural/maths/grandeurs.py et estimer.py ;
docs/Generateur-Procedural/lot-5-maths-cycle-2.md §9.5) — les unités de chaque classe, la monnaie, les durées, chaque
question calculée **confirmée par N4** (validation/n4_cycle_2.py) ; l'estimation, lue dans une table sourcée qui doit
être relue avant que le générateur soit proposé ; l'aiguillage et l'analyse des demandes ; un exercice de bout en bout."""

import random
import re
from collections import defaultdict

import pytest

from generateur import procedural
from generateur.moteur import analyse, config, generation, registre
from generateur.moteur.validation import n3_pedagogie as n3
from generateur.moteur.validation.n2_schema import valider
from generateur.moteur.validation.n3_pedagogie import cle_de_comparaison
from generateur.moteur.validation.n4_calcul import FAUX, VERIFIE, verifier_question
from generateur.procedural import Retirer, tables
from generateur.procedural.maths import estimer as e
from generateur.procedural.maths import grandeurs as m

TIRAGES = 300
GENRES = [(g, c) for g in m.GENRES for c in m.CLASSES_DU_GENRE[g.__name__]]
ESTIMER = [(g, c) for g in e.GENRES for c in e.CLASSES_DU_GENRE[g.__name__]]
SYMBOLES = {"mm", "cm", "dm", "m", "km", "g", "kg", "t", "cL", "dL", "L", "h", "min"}
NOMBRE = re.compile(r"\d{1,3}(?:[  ]\d{3})*")


@pytest.fixture
def dossiers(tmp_path, monkeypatch):
    vrai_chemin = config.chemin
    monkeypatch.setattr(config, "chemin", lambda nom: vrai_chemin(nom) if nom == "types" else tmp_path / nom)
    return tmp_path


@pytest.fixture
def table_relue(monkeypatch):
    """La table des ordres de grandeur, comme si l'enseignant l'avait relue."""
    vraie = tables.relues
    monkeypatch.setattr(tables, "relues", lambda matiere, noms: matiere == "maths" or vraie(matiere, noms))


def nombres(texte: str) -> list[int]:
    return [int(re.sub(r"\D", "", n)) for n in NOMBRE.findall(texte)]


def controles_communs(s, q, niveau: str) -> None:
    assert len(set(q["propositions"])) == len(q["propositions"]) == 4
    assert len({cle_de_comparaison(p) for p in q["propositions"]}) == 4, q["propositions"]
    bloquants = [c.message for regle in n3.REGLES_PAR_QUESTION for c in regle(1, q) if c.bloquant]
    assert not bloquants, (q, bloquants)
    # au plus 12 mots ; une mesure (« 1 h 50 min », « 4 kg ») se lit comme un nombre : ses symboles ne comptent pas
    mots = [w for w in re.findall(r"[^\W\d_]+(?:['’-][^\W\d_]+)*", s.enonce) if w not in SYMBOLES]
    assert len(mots) <= 12, s.enonce
    # le champ numérique de la classe, dans l'énoncé et dans chaque proposition
    assert all(n <= m.MAXIMUM[niveau] for t in (s.enonce, *q["propositions"]) for n in nombres(t)), (s.enonce, q)


@pytest.mark.parametrize("a, b", [(260, "2,60 €"), (1600, "16 €"), (5, "0,05 €")])
def test_les_montants(a, b):
    assert m.euros(a) == b


@pytest.mark.parametrize("minutes, heure, duree", [(510, "8 h 30", "8 h 30 min"), (540, "9 h", "9 h"), (45, "0 h 45", "45 min")])
def test_les_heures_et_les_durees(minutes, heure, duree):
    assert (m.heure(minutes), m.duree(minutes)) == (heure, duree)


@pytest.mark.parametrize("genre, niveau", GENRES, ids=[f"{g.__name__}-{c}" for g, c in GENRES])
def test_chaque_genre_est_confirme_par_n4(genre, niveau):
    rng, cles, tires = random.Random(f"grandeurs-{genre.__name__}-{niveau}"), defaultdict(set), 0
    for _ in range(TIRAGES):
        try:
            s = procedural._appeler(genre, rng, niveau)
        except Retirer:
            continue
        tires += 1
        q = procedural.question(s, s.enonce, rng)
        assert verifier_question(1, q).statut == VERIFIE, (s.enonce, q["propositions"], verifier_question(1, q))
        q_fausse = {**q, "index_correct": (q["index_correct"] + 1) % 4}
        assert verifier_question(1, q_fausse).statut == FAUX, q_fausse
        controles_communs(s, q, niveau)
        cles[n3.ce_qui_est_demande(q)].add(s.cle)  # l'énoncé, et la figure s'il y en a une (étape 5.7)
    assert tires > TIRAGES * 0.6
    assert all(len(c) == 1 for c in cles.values())


@pytest.mark.parametrize("niveau", ["CP", "CE1", "CE2"])
def test_les_unites_de_la_classe(niveau):
    """Au CP, le mètre et le centimètre ; le gramme et le kilomètre au CE1 ; le millimètre, la tonne, le litre au CE2."""
    permises = {u for unites in m.PAR_CLASSE[niveau].values() for u in unites}
    rng = random.Random(niveau)
    for _ in range(TIRAGES):
        for genre in (m.conversions, m.comparer):
            try:
                s = procedural._appeler(genre, rng, niveau)
            except Retirer:
                continue
            ecrites = set(re.findall(r"\d (mm|cm|dm|km|m|kg|g|t|cL|dL|L)\b", " ".join((s.enonce, s.reponse, *s.distracteurs))))
            assert ecrites <= permises, (s.enonce, ecrites - permises)


def test_au_cp_ni_centimes_ni_durees():
    rng = random.Random(5)
    for _ in range(TIRAGES):
        try:
            s = procedural._appeler(m.monnaie, rng, "CP")
        except Retirer:
            continue
        assert "centime" not in s.enonce and "," not in s.reponse, s
    assert "CP" not in m.CLASSES_DU_GENRE["durees"]


@pytest.mark.parametrize("enonce, propositions, juste", [
    ("Combien de centimètres font 3 m ?", ["300", "30", "3 000", "3"], 0),
    ("Combien de grammes font 2 kg ?", ["200", "2 000", "20", "2"], 1),
    ("Combien de centimètres manque-t-il à 70 cm pour faire 1 m ?", ["70", "30", "40", "20"], 1),
    ("Quelle est la plus grande longueur : 1 m, 90 cm, 120 cm ou 75 cm ?", ["1 m", "90 cm", "120 cm", "75 cm"], 2),
    ("Tu paies 10 € un objet à 7,60 €. Combien te rend-on ?", ["3,40 €", "2,40 €", "3,60 €", "17,60 €"], 1),
    ("Combien font 2 billets de 5 € et 3 pièces de 2 € ?", ["16 €", "7 €", "5 €", "12 €"], 0),
    ("Comment écrit-on 3 € et 5 centimes ?", ["3,5 €", "3,05 €", "305 €", "5,03 €"], 1),
    ("Il est 8 h 45. Quelle heure sera-t-il dans un quart d'heure ?", ["9 h", "8 h 15", "9 h 15", "8 h 30"], 0),
    ("Combien de temps s'écoule entre 8 h 30 et 9 h 15 ?", ["45 min", "1 h 15 min", "85 min", "15 min"], 0),
    ("15 h, c'est quelle heure de l'après-midi ou du soir ?", ["5 h", "3 h", "13 h", "2 h"], 1),
    ("Quelle est la plus longue durée : 2 h, 130 min, 1 h 45 min ou 100 min ?", ["2 h", "130 min", "1 h 45 min", "100 min"], 1),
])
def test_n4_relit_des_questions_ecrites_a_la_main(enonce, propositions, juste):
    q = {"enonce": enonce, "propositions": propositions, "index_correct": juste}
    assert verifier_question(1, q).statut == VERIFIE, verifier_question(1, q)
    assert verifier_question(1, {**q, "index_correct": (juste + 1) % 4}).statut == FAUX


# --- estimer : la table sourcée --------------------------------------------------------------------------------------

def test_la_table_est_sourcee_et_tient_dans_les_classes():
    table = tables.charger("maths", "ordres-de-grandeur")
    assert len(table.lignes) >= 20
    for ligne in table.lignes:
        assert ligne["source"] in table.sources and ligne.get("note"), ligne
        g, u, classe = ligne["grandeur"], ligne["unite"], ligne["classe"]
        assert u in m.PAR_CLASSE[classe][g] and ligne["valeur"] <= m.MAXIMUM[classe], ligne


@pytest.mark.parametrize("genre, niveau", ESTIMER, ids=[f"{g.__name__}-{c}" for g, c in ESTIMER])
def test_estimer_une_seule_reponse_possible(genre, niveau):
    rng, tires = random.Random(f"estimer-{genre.__name__}-{niveau}"), 0
    for _ in range(TIRAGES):
        try:
            s = procedural._appeler(genre, rng, niveau)
        except Retirer:
            continue
        tires += 1
        q = procedural.question(s, s.enonce, rng)
        controles_communs(s, q, niveau)
        assert s.reponse not in s.enonce
        if genre is e.plutot:  # chaque mauvaise mesure : au moins 10 fois trop grande ou trop petite
            g, juste = procedural.valeur(s.reponse)
            for d in s.distracteurs:
                g2, v = procedural.valeur(d)
                assert g2 == g and max(v, juste) >= 10 * min(v, juste), (s.enonce, s.reponse, d)
    assert tires > TIRAGES * 0.9


def test_choisir_l_unite_jamais_discutable():
    """Pas « le centimètre » pour un lit (200 cm se dit), ni « le gramme » pour un paquet de sucre (1 000 g)."""
    rng = random.Random(7)
    for niveau in ("CE1", "CE2"):
        for _ in range(TIRAGES):
            s = procedural._appeler(e.unite, rng, niveau)
            if "lit" in s.enonce:
                assert "le centimètre" not in s.distracteurs
            if "sucre" in s.enonce:
                assert "le gramme" not in s.distracteurs


# --- l'aiguillage et l'analyse --------------------------------------------------------------------------------------

@pytest.mark.parametrize("notion, niveau, generateur, genres", [
    ("les conversions de longueurs", "CE1", "grandeurs", ["conversions"]),
    ("les longueurs : le mètre et le centimètre", "CP", "grandeurs", ["conversions", "comparer"]),
    ("comparer des masses", "CE2", "grandeurs", ["comparer"]),
    ("la monnaie : rendre la monnaie", "CE1", "grandeurs", ["monnaie"]),
    ("les euros et les centimes", "CE1", "grandeurs", ["monnaie"]),
    ("additions de montants en euros", "CE2", "grandeurs", ["monnaie"]),
    ("lire l'heure et calculer des durées", "CE1", "grandeurs", ["durees", "horloge"]),
    ("lire l'heure sur une horloge", "CE2", "grandeurs", ["horloge"]),
    ("comparer des durées", "CE2", "grandeurs", ["durees"]),
    ("les contenances : litre, décilitre, centilitre", "CE2", "grandeurs", ["conversions", "comparer"]),
    ("les unités de longueur", "CE2", "grandeurs", ["conversions"]),
    ("les dizaines et les unités", "CE1", "numeration", None),         # « unités » : la numération
    ("des fractions selon le programme de CE1", "CE1", "fractions_cycle_2", None),  # « programme » n'est pas « gramme »
    ("les durées", "CP", None, None),                                  # pas au programme du CP (l'horloge : « lire l'heure »)
    ("estimer des longueurs", "CE1", None, None),                      # la table n'est pas relue : le modèle
])
def test_l_aiguillage(notion, niveau, generateur, genres):
    demande = {"matiere": "maths", "niveau": niveau, "notion": notion}
    assert procedural.aiguiller(demande) == generateur
    if genres:
        assert [g.__name__ for g in procedural.selection(m, demande, niveau).genres] == genres


@pytest.mark.parametrize("notion, niveau, genres", [("estimer des longueurs", "CE1", ["plutot", "unite"]),
                                                    ("choisir l'unité adaptée", "CE2", ["unite"]),
                                                    ("les ordres de grandeur des masses", "CE2", ["plutot", "unite"]),
                                                    ("estimer des longueurs", "CP", ["plutot"])])
def test_estimer_une_fois_la_table_relue(table_relue, notion, niveau, genres):
    demande = {"matiere": "maths", "niveau": niveau, "notion": notion}
    assert procedural.aiguiller(demande) == "estimer"
    assert [g.__name__ for g in procedural.selection(e, demande, niveau).genres] == genres


@pytest.mark.parametrize("phrase, matiere", [
    ("Les conversions de longueurs pour mes CE2", "maths"), ("Rendre la monnaie, CE1", "maths"),
    ("Lire l'heure au CE1", "maths"), ("Les contenances au CE2", "maths"),
    ("La masse volumique en 4e", "physique-chimie"), ("Les contes de fées au CE1", "francais"),
    ("La Préhistoire, durée 30 minutes, CE2", "histoire-geo"),
])
def test_l_analyse_reconnait_les_grandeurs(phrase, matiere):
    assert analyse.lire_matiere(phrase, list(analyse.MATIERES_RE)) == matiere


@pytest.mark.parametrize("phrase", ["Les conversions de longueurs pour mes CE2", "Un QCM pour rendre la monnaie, CE1"])
def test_une_phrase_d_enseignant_arrive_aux_grandeurs(phrase):
    requete = analyse.analyser(phrase).requete
    assert requete["matiere"] == "maths" and procedural.aiguiller(requete) == "grandeurs", requete


# --- de bout en bout ------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("notion, niveau, nombre", [("les longueurs", "CP", 10), ("la monnaie", "CE1", 12),
                                                    ("les durées", "CE2", 10), ("les conversions", "CE2", 12)])
def test_un_exercice_de_bout_en_bout(dossiers, notion, niveau, nombre):
    demande = {"type": "qcm", "matiere": "maths", "niveau": niveau, "notion": notion, "nb_questions": nombre}
    instance = generation.generer(demande, "qcm", "maquette", mode="procedural", graine=10)
    valider(instance, registre.charger("qcm").schema, meta_autorise=True)
    assert (instance["meta"]["origine"], instance["meta"]["generateur"]) == ("procedural", "grandeurs")
    assert len({n3.ce_qui_est_demande(q) for q in instance["questions"]}) == nombre  # l'énoncé et la figure
    assert set(instance["meta"]["validation"]["n4_questions"]) == {VERIFIE}


def test_un_exercice_d_estimation_une_fois_la_table_relue(dossiers, table_relue):
    demande = {"type": "qcm", "matiere": "maths", "niveau": "CE2", "notion": "estimer des mesures", "nb_questions": 10}
    instance = generation.generer(demande, "qcm", "maquette", mode="procedural", graine=3)
    valider(instance, registre.charger("qcm").schema, meta_autorise=True)
    assert instance["meta"]["generateur"] == "estimer"
    assert len({q["enonce"] for q in instance["questions"]}) == 10
