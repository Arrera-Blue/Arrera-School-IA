"""Lot 5, étape 5.5 : les problèmes du CP au CE2 (generateur/procedural/maths/problemes.py ;
docs/Generateur-Procedural/lot-5-maths-cycle-2.md §9.6) — les structures du programme classe par classe, chaque
problème **confirmé par N4** (validation/n4_problemes.py, qui retrouve l'opération par les mots de l'énoncé), le champ
numérique (au CP, 30 pour deux étapes et le multiplicatif), les prénoms et leurs pronoms, trois tables sourcées à relire
avant que le générateur soit proposé, l'aiguillage, l'analyse, un exercice de bout en bout."""

import random
import re
from collections import defaultdict

import pytest

from generateur import procedural
from generateur.moteur import analyse, config, generation, registre
from generateur.moteur.validation import n3_pedagogie as n3
from generateur.moteur.validation.n2_schema import valider
from generateur.moteur.validation.n3_pedagogie import cle_de_comparaison
from generateur.moteur.validation.n4_calcul import A_RELIRE, FAUX, VERIFIE, verifier_question
from generateur.procedural import Retirer, tables
from generateur.procedural.maths import problemes as m

TIRAGES = 300
GENRES = [(g, c) for g in m.GENRES for c in m.CLASSES_DU_GENRE[g.__name__]]
NOMBRE = re.compile(r"\d{1,3}(?:[  ]\d{3})*")
PRENOMS = {l["prenom"]: l["pronom"] for l in tables.charger("maths", "prenoms").lignes}


@pytest.fixture
def dossiers(tmp_path, monkeypatch):
    vrai_chemin = config.chemin
    monkeypatch.setattr(config, "chemin", lambda nom: vrai_chemin(nom) if nom == "types" else tmp_path / nom)
    return tmp_path


@pytest.fixture
def tables_relues(monkeypatch):
    vraie = tables.relues
    monkeypatch.setattr(tables, "relues", lambda matiere, noms: matiere == "maths" or vraie(matiere, noms))


def plafond(genre: str, niveau: str) -> int:
    return 30 if niveau == "CP" and genre in ("deux_etapes", "multiplicatif") else m.MAXIMUM[niveau]


@pytest.mark.parametrize("genre, niveau", GENRES, ids=[f"{g.__name__}-{c}" for g, c in GENRES])
def test_chaque_genre_est_confirme_par_n4(genre, niveau):
    rng, cles, tires = random.Random(f"problemes-{genre.__name__}-{niveau}"), defaultdict(set), 0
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
        assert len(set(q["propositions"])) == len(q["propositions"]) == 4
        assert len({cle_de_comparaison(p) for p in q["propositions"]}) == 4, q["propositions"]
        bloquants = [c.message for regle in n3.REGLES_PAR_QUESTION for c in regle(1, q) if c.bloquant]
        assert not bloquants, (q, bloquants)
        # le champ numérique de la classe (hors heures : « 14 h 05 »), dans l'énoncé et dans chaque proposition
        if genre is not m.durees:
            nombres = [int(re.sub(r"\D", "", n)) for t in (s.enonce, *q["propositions"]) for n in NOMBRE.findall(t)]
            assert max(nombres) <= plafond(genre.__name__, niveau), (s.enonce, q["propositions"])
        cles[n3.ce_qui_est_demande(q)].add(s.cle)  # l'énoncé, et la figure s'il y en a une (étape 5.7)
    assert tires > TIRAGES * 0.6
    assert all(len(c) == 1 for c in cles.values())


@pytest.mark.parametrize("niveau", ["CP", "CE1", "CE2"])
def test_la_langue_des_enonces(niveau):
    """« qu'Anna », « d'images » ; le pronom de chaque prénom (« Elsa… Elle », « Noé a-t-il »)."""
    rng = random.Random(niveau)
    for _ in range(TIRAGES):
        for genre in m.GENRES:
            if niveau not in m.CLASSES_DU_GENRE[genre.__name__]:
                continue
            try:
                s = procedural._appeler(genre, rng, niveau)
            except Retirer:
                continue
            assert not re.search(r"\b(?:que|de) [AEIOUÉaeiouéœ]", s.enonce), s.enonce
            for prenom, pronom in PRENOMS.items():
                # « Abi a 429 bonbons. Elle en a… » ; « Combien de bonbons Elsa a-t-elle ? » (« Il lui en reste » :
                # impersonnel)
                for suivant in re.findall(rf"(?:^|\. ){prenom} [^.?]*\. (Il|Elle) (?!lui en reste)", s.enonce):
                    assert suivant.lower() == pronom, s.enonce
                for inverse in re.findall(rf"{prenom} a-t-(il|elle)\b", s.enonce):
                    assert inverse == pronom, s.enonce


@pytest.mark.parametrize("enonce, propositions, juste", [
    ("Anna avait 43 cerises. Elle en a mangé et il lui en reste 25. Combien en a-t-elle mangé ?", ["18", "68", "25", "17"], 0),
    ("Léa a 53 € dans son portemonnaie. Elle achète un livre à 7 €. Combien lui reste-t-il ?", ["60 €", "46 €", "47 €", "7 €"], 1),
    ("Noé a 188 billes. Lucie en a 75 de plus que Noé. Combien de billes Lucie a-t-elle ?", ["113", "263", "75", "253"], 1),
    ("Abi achète 7 litres d’huile. Un litre d’huile coute 2 €. Elle donne 20 €. Combien lui rend-on ?", ["14 €", "18 €", "6 €", "8 €"], 2),
    ("Marc a 75 œufs. Il les range par boites de 6. Combien de boites peut-il remplir entièrement ?", ["13", "12", "3", "69"], 1),
    ("Jan veut ranger 189 photos par pages de 10. Combien de pages lui faut-il pour tout ranger ?", ["18", "19", "9", "20"], 1),
    ("Elsa a 32 timbres. Enzo en a 4 fois plus. Combien de timbres Enzo a-t-il ?", ["36", "128", "8", "160"], 1),
    ("Lucie part de chez elle à 8 h 30. Elle rentre à 12 h 30. Combien de temps dure sa sortie ?", ["4 h", "3 h", "5 h", "4 h 30 min"], 0),
])
def test_n4_relit_des_problemes_ecrits_a_la_main(enonce, propositions, juste):
    q = {"enonce": enonce, "propositions": propositions, "index_correct": juste}
    assert verifier_question(1, q).statut == VERIFIE, verifier_question(1, q)
    assert verifier_question(1, {**q, "index_correct": (juste + 1) % 4}).statut == FAUX


def test_n4_ne_devine_pas_un_probleme_inconnu():
    q = {"enonce": "Léa a 12 billes. Elle en perd la moitié. Combien lui en reste-t-il ?", "propositions": ["6", "24", "10", "8"],
         "index_correct": 0}
    assert verifier_question(1, q).statut == A_RELIRE


# --- les tables -----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("nom", m.TABLES)
def test_les_tables_sont_sourcees(nom):
    table = tables.charger("maths", nom)
    assert all(l["source"] in table.sources and l.get("note") for l in table.lignes)


def test_chaque_prenom_a_le_pronom_que_lui_donne_le_programme():
    for ligne in tables.charger("maths", "prenoms").lignes:
        assert ligne["prenom"] in ligne["note"] and re.search(rf"\b{ligne['pronom']}\b|\b{ligne['pronom'].capitalize()}\b|frère",
                                                               ligne["note"]), ligne


def test_deux_achats_du_meme_rayon():
    rng = random.Random(3)
    rayons = {l["article"]: l["rayon"] for l in tables.charger("maths", "achats").lignes}
    for _ in range(TIRAGES):
        a1, a2 = m._paire(rng)
        assert rayons[a1["article"]] == rayons[a2["article"]] != "autre"


# --- l'aiguillage et l'analyse ----------------------------------------------------------------------------------------

def test_pas_propose_tant_que_les_tables_ne_sont_pas_relues(monkeypatch):
    monkeypatch.setattr(tables, "relues", lambda matiere, noms: matiere != "maths")
    assert procedural.aiguiller({"matiere": "maths", "niveau": "CE1", "notion": "les problèmes"}) is None


@pytest.mark.parametrize("notion, niveau, genres", [
    ("les problèmes", "CE1", ["parties_tout", "comparaison", "deux_etapes", "multiplicatif", "mixte"]),
    ("les problèmes additifs", "CP", ["parties_tout", "deux_etapes"]),
    ("problèmes de comparaison", "CE1", ["comparaison"]),
    ("les problèmes en deux étapes", "CE2", ["deux_etapes", "mixte"]),
    ("problèmes de partage", "CE1", ["multiplicatif"]),
    ("fois plus, fois moins", "CE2", ["fois_plus"]),
    ("le produit cartésien", "CE2", ["cartesien"]),
    ("problèmes de durées", "CE2", ["durees"]),
    ("problèmes avec la monnaie", "CE1", ["parties_tout", "deux_etapes", "multiplicatif", "mixte"]),
])
def test_l_aiguillage(tables_relues, notion, niveau, genres):
    demande = {"matiere": "maths", "niveau": niveau, "notion": notion}
    assert procedural.aiguiller(demande) == "problemes"
    assert [g.__name__ for g in procedural.selection(m, demande, niveau).genres] == genres


@pytest.mark.parametrize("notion, niveau", [("problèmes de fractions", "CE2"), ("problèmes de comparaison", "CP")])
def test_ce_qui_part_au_modele(tables_relues, notion, niveau):
    assert procedural.aiguiller({"matiere": "maths", "niveau": niveau, "notion": notion}) is None


@pytest.mark.parametrize("phrase, matiere", [("Des problèmes additifs pour mes CE1", "maths"),
                                             ("Résoudre des problèmes, CE2", "maths"),
                                             ("Fois plus et fois moins, CE2", "maths"),
                                             ("Les problèmes pour des CE2", None)])  # seuls, ils ne tranchent pas
def test_l_analyse(phrase, matiere):
    assert analyse.lire_matiere(phrase, list(analyse.MATIERES_RE)) == matiere


def test_l_attendu_des_problemes_de_durees_va_aux_problemes(tables_relues):
    demande = {"matiere": "maths", "niveau": "CE2", "attendu": "maths.ce2.durees.04"}
    assert procedural.aiguiller(demande) == "problemes"


# --- de bout en bout --------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("notion, niveau, nombre", [("les problèmes", "CE1", 10), ("les problèmes additifs", "CP", 8),
                                                    ("problèmes multiplicatifs", "CE2", 10),
                                                    ("problèmes avec la monnaie", "CE1", 8),
                                                    ("fois plus, fois moins", "CE2", 8)])
def test_un_exercice_de_bout_en_bout(dossiers, tables_relues, notion, niveau, nombre):
    demande = {"type": "qcm", "matiere": "maths", "niveau": niveau, "notion": notion, "nb_questions": nombre}
    instance = generation.generer(demande, "qcm", "maquette", mode="procedural", graine=7)
    valider(instance, registre.charger("qcm").schema, meta_autorise=True)
    assert (instance["meta"]["origine"], instance["meta"]["generateur"]) == ("procedural", "problemes")
    assert len({q["enonce"] for q in instance["questions"]}) == nombre
    assert set(instance["meta"]["validation"]["n4_questions"]) == {VERIFIE}
