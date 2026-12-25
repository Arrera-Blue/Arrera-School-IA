"""Lot 9, étape 9.5 : les accords prolongés au CM1 et au CM2 (generateur/procedural/francais/accords.py ;
docs/Generateur-Procedural/lot-9-francais-cm1-cm2.md §6.3) — les tables à part (determinants, adjectifs_cm, participes,
participes_avoir), chaque genre juste par construction, ce que chaque classe a le droit de voir, l'aiguillage
(seulement si les tables du CM sont relues ; le CP-CE2 ne les attend pas), un exercice de bout en bout."""

import random
import shutil

import pytest

from generateur import procedural
from generateur.moteur import analyse, config, generation, registre
from generateur.moteur.validation import n3_pedagogie as n3, n4_francais
from generateur.moteur.validation.n2_schema import valider
from generateur.procedural import tables
from generateur.procedural.francais import accords as a

CM = ("CM1", "CM2")
FORMES = ("ms", "fs", "mp", "fp")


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

@pytest.mark.parametrize("sorte, personne, genre, nombre, voyelle, forme", [
    ("demonstratif", "aucune", "m", "s", "oui", "cet"), ("demonstratif", "aucune", "m", "s", "non", "ce"),
    ("demonstratif", "aucune", "f", "s", "oui", "cette"), ("demonstratif", "aucune", "f", "p", "non", "ces"),
    ("possessif", "moi", "f", "s", "oui", "mon"), ("possessif", "moi", "f", "s", "non", "ma"),
    ("possessif", "nous", "m", "p", "non", "nos"), ("possessif", "eux", "f", "p", "oui", "leurs"),
    ("article_defini", "aucune", "f", "s", "oui", "l'"),
])
def test_les_determinants(sorte, personne, genre, nombre, voyelle, forme):
    assert t("determinants").filtrer(sorte=sorte, personne=personne, genre=genre, nombre=nombre, voyelle=voyelle)[0]["forme"] == forme


def test_les_adjectifs_du_cm():
    lignes = t("adjectifs_cm").lignes
    assert all(len({l[f] for f in FORMES}) == 4 for l in lignes)  # quatre formes différentes
    assert not {l["ms"] for l in lignes} & {"beau", "nouveau", "vieux"}  # bel, nouvel, vieil devant une voyelle
    assert not {l["ms"] for l in lignes} & {l["ms"] for l in t("adjectifs").lignes}  # la table du cycle 2 ne change pas


def test_les_participes_et_les_phrases_avec_avoir():
    participes = {p["infinitif"]: p for p in t("participes").lignes}
    assert participes["partir"]["fp"] == "parties" and participes["prendre"]["mp"] == "pris"
    assert {p["auxiliaire"] for p in participes.values()} == {"être", "avoir"}
    phrases = t("participes_avoir").lignes
    assert {p["place"] for p in phrases} == {"avant", "apres"}
    for p in phrases:
        assert p["phrase"].count("…") == 1 and participes[p["infinitif"]]["auxiliaire"] == "avoir"
        forme = {("m", "s"): "ms", ("f", "s"): "fs", ("m", "p"): "mp", ("f", "p"): "fp"}[(p["genre"], p["nombre"])]
        assert p["reponse"] == (participes[p["infinitif"]][forme] if p["place"] == "avant" else participes[p["infinitif"]]["ms"])


# --- chaque genre, juste par construction -------------------------------------------------------------

def _conjugue(niveau, infinitif, temps, personne):
    from generateur.procedural.francais import conjugaison as c
    return c.lignes(niveau, infinitif=infinitif, temps=temps, personne=personne)[0]["forme"]


@pytest.mark.parametrize("genre, niveau", [(g, n) for g in a.GENRES for n in CM if n in a.CLASSES_DU_GENRE[g.__name__]],
                         ids=lambda x: getattr(x, "__name__", x))
def test_chaque_genre_est_juste_au_cm(genre, niveau):
    rng = random.Random(8)
    noms = {n["nom"]: n for n in t("noms").lignes}
    participes = {p["infinitif"]: p for p in t("participes").lignes}
    vus = set()
    for _ in range(250):
        try:
            s = genre(rng, niveau=niveau)
        except procedural.Retirer:
            continue
        q = procedural.question(s, s.enonce, rng)
        assert len(set(s.distracteurs)) >= 2 and s.reponse not in s.distracteurs
        assert not [x for r in n3.REGLES_PAR_QUESTION for x in r(1, q)], s.enonce
        assert n4_francais.verifier_question(1, q, a.TITRE).statut != "faux", s.enonce
        nom = s.cle[0]
        if nom == "participe_etre":
            _, infinitif, sujet, nombre, temps = s.cle
            assert s.reponse == participes[infinitif][a.FORME[(noms[sujet]["genre"], nombre)]]
            assert niveau == "CM2" or temps == "passe_compose"
        elif nom == "participe_avoir":
            assert s.reponse == t("participes_avoir").filtrer(phrase=s.cle[1])[0]["reponse"]
        elif nom == "attribut":
            _, sujet, nombre, adjectif, _temps = s.cle
            ligne = next(l for l in [*t("adjectifs").lignes, *t("adjectifs_cm").lignes] if l["ms"] == adjectif)
            assert s.reponse == ligne[a.FORME[(noms[sujet]["genre"], nombre)]]
        elif nom == "sujet_verbe":
            _, sujet, pluriel, infinitif, temps = s.cle
            assert s.reponse == _conjugue(niveau, infinitif, temps, "ils" if pluriel else "il")
            assert niveau == "CM2" or temps != "passe_simple"
        elif nom == "variation":
            assert s.reponse in a.CRITERES.values() and set(s.distracteurs) == set(a.CRITERES.values()) - {s.reponse}
        elif nom == "determinant_cm":
            assert s.reponse in {l["forme"] for l in t("determinants").lignes}
        elif nom == "transformer_gn":
            assert "→ …" in s.enonce and len(s.reponse.split()) == 3
        vus.add(s.cle)
    assert len(vus) >= 15


def test_au_cm1_ni_l_attribut_ni_le_participe_avec_avoir():
    assert a.CLASSES_DU_GENRE["attribut"] == a.CLASSES_DU_GENRE["participe_avoir"] == ("CM2",)
    rng = random.Random(2)
    for s in procedural.tirer("accords", 15, rng, niveau="CM1"):
        assert "passé simple" not in s.enonce and "plus-que-parfait" not in s.enonce


@pytest.mark.parametrize("graine", range(20))
def test_transformer_le_groupe_nominal(graine):
    """Le pluriel : le nom prend sa marque et l'adjectif s'accorde ; jamais « l'petit », jamais « des petits »."""
    s = a.transformer_gn(random.Random(graine), "CM1")
    assert "l' " not in s.reponse and "l'" + "petit" not in s.reponse
    if s.cle[1] == "pluriel":
        adjectif = next(l for l in [*t("adjectifs").lignes, *t("adjectifs_cm").lignes] if l["ms"] == s.cle[3])
        nom = next(n for n in t("noms").lignes if n["nom"] == s.cle[2])
        assert nom["pluriel"] in s.reponse.split() and adjectif[nom["genre"] + "p"] in s.reponse.split()
        assert not (adjectif["place"] == "avant" and s.reponse.startswith("des "))


# --- l'aiguillage, et un exercice de bout en bout ------------------------------------------------------

def test_le_cm_attend_ses_tables_et_le_cycle_2_non():
    if tables.relues("francais", a.TABLES_PAR_CLASSE["CM1"]):  # celles que lit le CM1
        pytest.skip("les tables du CM1 sont déjà relues dans le dépôt")
    assert procedural.aiguiller(analyse.analyser("les accords au CM1").requete) is None
    if tables.relues("francais", a.TABLES):
        assert procedural.aiguiller(analyse.analyser("l'accord dans le groupe nominal, CE2").requete) == "accords"


@pytest.mark.parametrize("phrase, titres", [
    ("l'accord du participe passé avec être, CM1", ["le participe passé avec être"]),
    ("le participe passé avec avoir, CM2", ["le participe passé avec avoir"]),
    ("l'accord du participe passé, CM2", ["l'accord du participe passé"]),
    ("l'accord de l'attribut du sujet, CM2", ["l'attribut du sujet"]),  # « l'attribut du sujet » seul : les fonctions
    ("les déterminants possessifs et démonstratifs, CM1", ["les déterminants possessifs et démonstratifs"]),
    ("les critères de variation : genre, nombre, personne, temps, CM1", ["les critères de variation"]),
    ("l'accord sujet-verbe au CM2", ["l'accord du sujet et du verbe"]),
    ("les accords au CM1", []),
])
def test_l_aiguillage(relues, phrase, titres):
    requete = analyse.analyser(phrase).requete
    assert procedural.aiguiller(requete) == "accords"
    assert procedural.selection(a, requete, requete["niveau"]).titres == titres


def test_l_accord_du_participe_au_ce2_part_au_modele(relues):
    assert procedural.aiguiller(analyse.analyser("l'accord du participe passé, CE2").requete) is None


@pytest.mark.parametrize("phrase, nombre", [("les accords au CM1", 10), ("l'accord du participe passé, CM2", 8),
                                            ("l'accord de l'attribut du sujet, CM2", 6)])
def test_un_exercice_de_bout_en_bout(relues, dossiers, phrase, nombre):
    demande = {**analyse.analyser(phrase).requete, "nb_questions": nombre}
    instance = generation.generer(demande, "qcm", "maquette", mode="procedural", graine=6)
    valider(instance, registre.charger("qcm").schema, meta_autorise=True)
    meta = instance["meta"]
    assert (meta["origine"], meta["generateur"]) == ("procedural", "accords") and meta["validation"]["n3"]
    assert len({q["enonce"] for q in instance["questions"]}) == nombre
    assert {"francais/determinants", "francais/participes"} <= set(meta["tables"])
