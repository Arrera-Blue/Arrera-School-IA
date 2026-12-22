"""Lot 9, étape 9.4 : la conjugaison prolongée au CM1 et au CM2 (generateur/procedural/francais/conjugaison.py ;
docs/Generateur-Procedural/lot-9-francais-cm1-cm2.md §6.2) — les tables à part (conjugaisons_cm, terminaisons_cm,
marques), chaque genre juste par construction, ce que chaque classe a le droit de voir, N4 qui ne refuse jamais une
forme des tables, l'aiguillage (seulement si les tables du CM sont relues ; le CP-CE2 ne les attend pas), un exercice de
bout en bout."""

import random
import shutil

import pytest

from generateur import procedural
from generateur.moteur import analyse, config, generation, registre
from generateur.moteur.validation import n3_pedagogie as n3, n4_francais
from generateur.moteur.validation.n2_schema import valider
from generateur.procedural import tables
from generateur.procedural.francais import conjugaison as c

CM = ("CM1", "CM2")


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


def toutes() -> list[dict]:
    return tables.charger("francais", "conjugaisons").lignes + tables.charger("francais", "conjugaisons_cm").lignes


def forme(infinitif, temps, personne):
    return next(l["forme"] for l in toutes() if (l["infinitif"], l["temps"], l["personne"]) == (infinitif, temps, personne))


# --- les tables ----------------------------------------------------------------------------------

def test_les_tables_du_cm_sont_a_part_et_completes():
    cm = tables.charger("francais", "conjugaisons_cm")
    assert set(cm.sources) == {"verbiste"} and {l["depuis"] for l in cm.lignes} == {"CM1", "CM2"}
    # la table du cycle 2 ne contient rien du CM
    assert {l["depuis"] for l in tables.charger("francais", "conjugaisons").lignes} == {"CP", "CE1", "CE2"}
    verbes = {l["infinitif"] for l in toutes()}
    assert len(verbes) == 34
    for verbe in verbes:  # au CM2, le passé simple et le plus-que-parfait de chaque verbe
        ps = [l for l in cm.lignes if l["infinitif"] == verbe and l["temps"] == "passe_simple"]
        pqp = [l for l in cm.lignes if l["infinitif"] == verbe and l["temps"] == "plus_que_parfait"]
        assert len(ps) == 6 and {l["depuis"] for l in ps} == {"CM2"}
        assert len(pqp) in (2, 6) and {l["depuis"] for l in pqp} == {"CM2"}  # avec être : il et ils seulement
    deuxieme = {l["infinitif"] for l in cm.lignes if l["groupe"] == "2"}
    assert deuxieme == {"finir", "choisir", "grandir", "réussir", "remplir"}
    assert not [l for l in cm.lignes if l["infinitif"] == "céder" and l["temps"] == "futur"]  # deux graphies justes


@pytest.mark.parametrize("infinitif, temps, personne, attendue", [
    ("être", "passe_simple", "ils", "furent"), ("avoir", "passe_simple", "nous", "eûmes"),
    ("venir", "passe_simple", "nous", "vînmes"), ("aller", "passe_simple", "ils", "allèrent"),
    ("manger", "passe_simple", "ils", "mangèrent"), ("commencer", "passe_simple", "il", "commença"),
    ("finir", "present", "nous", "finissons"), ("finir", "passe_simple", "vous", "finîtes"),
    ("appeler", "present", "ils", "appellent"), ("appeler", "futur", "je", "appellerai"), ("jeter", "present", "je", "jette"),
    ("acheter", "futur", "nous", "achèterons"), ("lever", "present", "tu", "lèves"), ("céder", "present", "il", "cède"),
    ("nettoyer", "futur", "ils", "nettoieront"), ("essuyer", "present", "je", "essuie"),
    ("aller", "plus_que_parfait", "ils", "étaient allés"), ("prendre", "plus_que_parfait", "nous", "avions pris"),
])
def test_des_formes_connues(infinitif, temps, personne, attendue):
    assert forme(infinitif, temps, personne) == attendue


def test_les_marques_retombent_sur_chaque_forme():
    marques = {(l["temps"], l["personne"]): l for l in tables.charger("francais", "marques").lignes}
    for l in toutes():
        if l["temps"] in ("imparfait", "futur"):
            m = marques[(l["temps"], l["personne"])]
            assert l["forme"].endswith(m["marque_de_temps"].strip("-") + m["marque_de_personne"].strip("-")), l


def test_n4_ne_refuse_aucune_forme_des_tables():
    """Lexique 3.83 n'a pas toutes les formes rares (« vous vîntes », « ils nettoieront ») : celles des tables, comparées à
    Verbiste, sont de vraies formes ; une forme inventée reste refusée."""
    for l in toutes():
        assert not n4_francais.formes_inventees(f"ils {l['forme']}"), l
    assert n4_francais.formes_inventees("nous allâmons") == ["allâmons"]


# --- chaque genre, juste par construction ------------------------------------------------------------

@pytest.mark.parametrize("genre, niveau", [(g, n) for g in c.GENRES for n in CM if n in c.CLASSES_DU_GENRE[g.__name__]],
                         ids=lambda x: getattr(x, "__name__", x))
def test_chaque_genre_est_juste_au_cm(genre, niveau):
    rng = random.Random(9)
    lignes = {(l["infinitif"], l["temps"], l["personne"]): l for l in toutes()}
    vus = set()
    for _ in range(250):
        try:
            s = genre(rng, niveau=niveau)
        except procedural.Retirer:
            continue
        q = procedural.question(s, s.enonce, rng)
        assert len(set(s.distracteurs)) == 3 and s.reponse not in s.distracteurs
        assert not [x for r in n3.REGLES_PAR_QUESTION for x in r(1, q)], s.enonce
        assert n4_francais.verifier_question(1, q, c.TITRE).statut != "faux", s.enonce
        nom = s.cle[0]
        if niveau == "CM1":  # le passé simple et le plus-que-parfait : au CM2 seulement
            assert "passé simple" not in s.enonce + " ".join(s.distracteurs) and "plus-que-parfait" not in s.enonce
        if nom == "temps":
            _, infinitif, temps, qui = s.cle
            assert s.reponse == c.TEMPS[temps][1] and set(s.distracteurs) <= {c.TEMPS[t][1] for t in c.temps_de_la_classe(niveau)}
        elif nom == "composition":
            _, sorte, infinitif, temps, qui = s.cle
            auxiliaire, participe = lignes[(infinitif, temps, qui)]["forme"].split(" ", 1)
            attendu = {"auxiliaire": "être" if auxiliaire in c.AUXILIAIRES_ETRE else "avoir", "participe": participe,
                       "temps de l'auxiliaire": "au présent" if temps == "passe_compose" else "à l'imparfait"}[sorte]
            assert s.reponse == attendu
        elif nom == "marque":
            _, sorte, infinitif, temps, qui = s.cle
            m = tables.charger("francais", "marques").filtrer(temps=temps, personne=qui)[0]
            assert s.reponse == m[f"marque_de_{sorte}"]
        vus.add(s.cle)
    assert len(vus) >= 20


def test_au_cm1_jamais_le_passe_simple():
    rng = random.Random(3)
    for s in procedural.tirer("conjugaison", 15, rng, niveau="CM1"):
        assert "passé simple" not in s.explication and "plus-que-parfait" not in s.explication


# --- l'aiguillage, et un exercice de bout en bout ------------------------------------------------------

def test_le_cm_attend_ses_tables_et_le_cycle_2_non():
    """Les tables du CM pas relues : le CM1 et le CM2 vont au modèle ; du CP au CE2, rien ne change."""
    if tables.relues("francais", c.TABLES_CM):
        pytest.skip("les tables du CM sont déjà relues dans le dépôt")
    assert procedural.aiguiller(analyse.analyser("la conjugaison au CM1").requete) is None
    if tables.relues("francais", c.TABLES):
        assert procedural.aiguiller(analyse.analyser("la conjugaison au présent, CE1").requete) == "conjugaison"


@pytest.mark.parametrize("phrase, titres", [
    ("le passé simple pour mes CM2", ["le passé simple"]),
    ("le plus-que-parfait, CM2", ["le plus-que-parfait"]),
    ("les verbes du 2e groupe, CM1", ["les verbes du 2e groupe"]),
    ("les marques de temps et de personne, CM1", ["les marques de temps et de personne"]),
    ("l'auxiliaire et le participe passé, CM1", ["l'auxiliaire et le participe passé"]),
    ("les verbes en -eler et -eter, CM1", ["les verbes dont le radical change"]),
    ("la conjugaison au CM1", []),
])
def test_l_aiguillage(relues, phrase, titres):
    requete = analyse.analyser(phrase).requete
    assert procedural.aiguiller(requete) == "conjugaison"
    assert procedural.selection(c, requete, requete["niveau"]).titres == titres


# l'accord du participe passé : les accords (étape 9.5, tests/test_accords_cm.py) ; le passé simple au CE2 : le modèle
@pytest.mark.parametrize("phrase", ["l'accord du participe passé avec être, CM1", "le passé simple, CE2"])
def test_ce_qui_ne_part_pas_a_la_conjugaison(relues, phrase):
    assert procedural.aiguiller(analyse.analyser(phrase).requete) != "conjugaison"


@pytest.mark.parametrize("phrase, nombre", [("la conjugaison au CM1", 10), ("le passé simple pour mes CM2", 8),
                                            ("le plus-que-parfait, CM2", 6)])
def test_un_exercice_de_bout_en_bout(relues, dossiers, phrase, nombre):
    demande = {**analyse.analyser(phrase).requete, "nb_questions": nombre}
    instance = generation.generer(demande, "qcm", "maquette", mode="procedural", graine=4)
    valider(instance, registre.charger("qcm").schema, meta_autorise=True)
    meta = instance["meta"]
    assert (meta["origine"], meta["generateur"]) == ("procedural", "conjugaison") and meta["validation"]["n3"]
    assert len({q["enonce"] for q in instance["questions"]}) == nombre
    # l'exercice dit de quelles tables il vient : celles du CM en plus
    assert {"francais/conjugaisons", "francais/conjugaisons_cm", "francais/marques"} <= set(meta["tables"])
