"""Lot 5, étape 5.6 : la géométrie sans figure, du CP au CE2 (generateur/procedural/maths/geometrie.py ;
docs/Generateur-Procedural/lot-5-maths-cycle-2.md §9.7) — les solides, les figures, la symétrie, le vocabulaire, les
positions ; quatre tables sourcées, contrôlées ici contre les faits connus, et relues avant que le générateur soit
proposé ; jamais un cas particulier face à son cas général ; l'aiguillage (« la géométrie » du cycle 2 n'est plus « une
autre notion ») ; un exercice de bout en bout."""

import random
from collections import defaultdict

import pytest

from generateur import procedural
from generateur.moteur import analyse, config, generation, registre
from generateur.moteur.validation import n3_pedagogie as n3
from generateur.moteur.validation.n2_schema import valider
from generateur.moteur.validation.n3_pedagogie import cle_de_comparaison
from generateur.procedural import Retirer, tables
from generateur.procedural.maths import geometrie as m

TIRAGES = 300
GENRES = [(g, c) for g in m.GENRES for c in m.CLASSES_DU_GENRE[g.__name__]]
SOLIDES = {l["nom"]: l for l in tables.charger("maths", "solides").lignes}
FIGURES = {l["nom"]: l for l in tables.charger("maths", "figures").lignes}
POSITIONS = {l["mot"]: l for l in tables.charger("maths", "positions").lignes}


@pytest.fixture
def dossiers(tmp_path, monkeypatch):
    vrai_chemin = config.chemin
    monkeypatch.setattr(config, "chemin", lambda nom: vrai_chemin(nom) if nom == "types" else tmp_path / nom)
    return tmp_path


@pytest.fixture
def tables_relues(monkeypatch):
    vraie = tables.relues
    monkeypatch.setattr(tables, "relues", lambda matiere, noms: matiere == "maths" or vraie(matiere, noms))


def nom_de(proposition: str) -> str:
    return proposition.split(" ", 1)[1]  # « un cube » → « cube »


def lies(a: dict, b: dict) -> bool:
    return b["nom"] in m._jamais(a) or a["nom"] in m._jamais(b)


@pytest.mark.parametrize("genre, niveau", GENRES, ids=[f"{g.__name__}-{c}" for g, c in GENRES])
def test_chaque_genre(genre, niveau):
    rng, cles, tires = random.Random(f"geometrie-{genre.__name__}-{niveau}"), defaultdict(set), 0
    for _ in range(TIRAGES):
        try:
            s = procedural._appeler(genre, rng, niveau)
        except Retirer:
            continue
        tires += 1
        q = procedural.question(s, s.enonce, rng)
        assert 3 <= len(set(q["propositions"])) == len(q["propositions"]) <= 4
        assert len({cle_de_comparaison(p) for p in q["propositions"]}) == len(q["propositions"])
        bloquants = [c.message for regle in n3.REGLES_PAR_QUESTION for c in regle(1, q) if c.bloquant]
        assert not bloquants, (q, bloquants)
        # jamais un cas particulier face à son cas général (le carré et le rectangle, le cube et le pavé)
        table = SOLIDES if s.enonce.startswith("Quel solide") or "a la forme" in s.enonce else FIGURES
        if s.enonce.startswith(("Quel solide", "Quelle figure")) or "a la forme" in s.enonce:
            juste = table[nom_de(s.reponse)]
            assert not any(lies(juste, table[nom_de(d)]) for d in s.distracteurs), (s.enonce, s.reponse, s.distracteurs)
            # ni deux mauvaises réponses qui se confondent (le cercle et le disque)
            mauvaises = [table[nom_de(d)] for d in s.distracteurs]
            assert not any(lies(x, y) for i, x in enumerate(mauvaises) for y in mauvaises[i + 1:]), s.distracteurs
        # les positions : jamais un mot de même sens que la réponse
        if genre is m.positions:
            assert all(POSITIONS[d]["sens"] != POSITIONS[s.reponse]["sens"] for d in s.distracteurs), s
        cles[n3.ce_qui_est_demande(q)].add(s.cle)  # l'énoncé, et la figure s'il y en a une (étape 5.7)
    assert tires > TIRAGES * 0.9
    assert all(len(c) == 1 for c in cles.values())


def test_au_cp_le_programme_du_cp():
    """Au CP : les faces du cube et du pavé seulement, pas la pyramide, ni « près » et « loin »."""
    rng = random.Random(1)
    for _ in range(TIRAGES):
        s = procedural._appeler(m.solides, rng, "CP")
        assert "sommets" not in s.enonce and "arêtes" not in s.enonce and "pyramide" not in s.enonce + str(s.distracteurs)
        p = procedural._appeler(m.positions, rng, "CP")
        assert not {"près", "loin"} & {p.reponse, *p.distracteurs}
        f = procedural._appeler(m.figures, rng, "CP")
        assert not {"losange", "triangle rectangle", "cercle"} & {f.reponse.removeprefix("un "), *(d.removeprefix("un ") for d in f.distracteurs)}


# --- les tables, contrôlées contre les faits ---------------------------------------------------------------------------

@pytest.mark.parametrize("nom, faces, sommets, aretes", [("cube", 6, 8, 12), ("pavé", 6, 8, 12),
                                                         ("pyramide à base carrée", 5, 5, 8),
                                                         ("pyramide à base triangulaire", 4, 4, 6)])
def test_les_polyedres(nom, faces, sommets, aretes):
    s = SOLIDES[nom]
    assert (int(s["faces"]), int(s["sommets"]), int(s["aretes"])) == (faces, sommets, aretes)
    assert faces + sommets - aretes == 2  # la relation d'Euler, un contrôle de plus


@pytest.mark.parametrize("nom, cotes, angles_droits, axes", [("carré", "4", "4", "4"), ("rectangle", "4", "4", "2"),
                                                              ("triangle", "3", "non demandé", "non demandé"),
                                                              ("triangle rectangle", "3", "1", "non demandé"),
                                                              ("losange", "4", "non demandé", "2"), ("pentagone", "5", "non demandé", "non demandé"),
                                                              ("hexagone", "6", "non demandé", "non demandé")])
def test_les_figures(nom, cotes, angles_droits, axes):
    f = FIGURES[nom]
    assert (f["cotes"], f["sommets"], f["angles_droits"], f["axes"]) == (cotes, cotes, angles_droits, axes)


def test_les_cas_particuliers_sont_declares():
    assert lies(FIGURES["carré"], FIGURES["rectangle"]) and lies(FIGURES["carré"], FIGURES["losange"])
    assert lies(FIGURES["triangle"], FIGURES["triangle rectangle"]) and lies(FIGURES["cercle"], FIGURES["disque"])
    assert lies(SOLIDES["cube"], SOLIDES["pavé"])
    assert all(POSITIONS[POSITIONS[mot]["contraire"]]["contraire"] == mot for mot in POSITIONS)


@pytest.mark.parametrize("nom", m.TABLES)
def test_les_tables_sont_sourcees(nom):
    table = tables.charger("maths", nom)
    assert all(l["source"] in table.sources and l.get("note") for l in table.lignes)


# --- l'aiguillage et l'analyse ------------------------------------------------------------------------------------------

def test_pas_propose_tant_que_les_tables_ne_sont_pas_relues(monkeypatch):
    monkeypatch.setattr(tables, "relues", lambda matiere, noms: matiere != "maths")
    assert procedural.aiguiller({"matiere": "maths", "niveau": "CE1", "notion": "la géométrie"}) is None


@pytest.mark.parametrize("notion, niveau, genres", [
    ("les solides", "CP", ["solides"]),
    ("la géométrie", "CE1", ["solides", "figures", "vocabulaire", "positions", "reconnaitre"]),
    ("le carré, le rectangle et le triangle", "CP", ["figures", "reconnaitre"]),
    ("les faces, sommets et arêtes", "CE1", ["solides", "figures"]),
    ("les axes de symétrie", "CE2", ["symetrie"]),
    ("le diamètre et le rayon", "CE2", ["vocabulaire"]),
    ("les positions : devant, derrière", "CP", ["positions"]),
])
def test_l_aiguillage(tables_relues, notion, niveau, genres):
    demande = {"matiere": "maths", "niveau": niveau, "notion": notion}
    assert procedural.aiguiller(demande) == "geometrie"
    assert [g.__name__ for g in procedural.selection(m, demande, niveau).genres] == genres


@pytest.mark.parametrize("notion, niveau, generateur", [
    ("le périmètre du carré", "CE2", None), ("le volume d'un cube", "CE2", None),  # d'autres notions
    ("tracer un carré", "CP", None),                                              # pas un QCM
    ("la géométrie", "4e", None), ("le théorème de Pythagore", "4e", "pythagore"),  # le collège ne change pas
    ("la décomposition des nombres", "CE1", "numeration"),                         # « position » n'y est pas
    ("les conversions de longueurs", "CE1", "grandeurs"),
])
def test_ce_qui_ne_va_pas_a_la_geometrie(tables_relues, notion, niveau, generateur):
    assert procedural.aiguiller({"matiere": "maths", "niveau": niveau, "notion": notion}) == generateur


@pytest.mark.parametrize("phrase, matiere", [("Les cubes et les pavés, CP", "maths"), ("Le carré et le rectangle, CE1", "maths"),
                                             ("Les positions relatives au CP", "maths"),
                                             ("Les pyramides d'Égypte, CE2", "histoire-geo"),
                                             ("Les solides au CP", None)])  # seuls : aussi les états de la matière
def test_l_analyse(phrase, matiere):
    assert analyse.lire_matiere(phrase, list(analyse.MATIERES_RE)) == matiere


# --- de bout en bout --------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("notion, niveau, nombre", [("la géométrie", "CE1", 10), ("les solides", "CP", 6),
                                                    ("les figures planes", "CE2", 8)])
def test_un_exercice_de_bout_en_bout(dossiers, tables_relues, notion, niveau, nombre):
    demande = {"type": "qcm", "matiere": "maths", "niveau": niveau, "notion": notion, "nb_questions": nombre}
    instance = generation.generer(demande, "qcm", "maquette", mode="procedural", graine=4)
    valider(instance, registre.charger("qcm").schema, meta_autorise=True)
    assert (instance["meta"]["origine"], instance["meta"]["generateur"]) == ("procedural", "geometrie")
    assert len({n3.ce_qui_est_demande(q) for q in instance["questions"]}) == nombre  # l'énoncé et la figure
