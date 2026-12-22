"""Générateur procédural du CM1 et du CM2, lot 8 : le CM1 et le CM2 dans toute l'application, et l'histoire des arts
(docs/Generateur-Procedural/cycle-3-cm1-cm2.md ; décisions du 21/12) : la migration 007 (la table des classes
reconstruite sans rien perdre), les classes d'accord partout, la connexion par 4 images, la page en style « enfant »
et lue sur demande, le référentiel, la phrase de l'enseignant ; aucun générateur encore (tout va au modèle)."""

import json
import re
import shutil
import sqlite3
import typing
from pathlib import Path

import pytest

from generateur import procedural, programmes
from generateur.donnees import base as module_base
from generateur.donnees import classes
from generateur.interface import api
from generateur.moteur import analyse, banque, config, generation, registre, rendu

RACINE = Path(__file__).resolve().parent.parent
MIGRATIONS = Path(module_base.__file__).parent / "migrations"
ECOLE = ("CP", "CE1", "CE2", "CM1", "CM2")


# --- la migration 007 ------------------------------------------------------------------------------

def base_avant_007(dossier: Path) -> sqlite3.Connection:
    """Une base arrêtée à la migration 006, avec une classe de CE2, deux élèves, un groupe et une publication."""
    anciennes = dossier / "migrations"
    anciennes.mkdir()
    for fichier in sorted(MIGRATIONS.glob("00[1-6]_*.sql")):
        shutil.copy(fichier, anciennes / fichier.name)
    conn = sqlite3.connect(dossier / "arrera.sqlite3", isolation_level=None)
    conn.execute("PRAGMA foreign_keys = ON")
    module_base.migrer(conn, anciennes)
    conn.execute("INSERT INTO enseignant (id, identifiant, nom, role, empreinte, cree) "
                 "VALUES (1, 'prof', 'Prof', 'admin', 'x', '2026-12-21')")
    conn.execute("INSERT INTO classe (id, enseignant_id, nom, niveau, annee, creee, connexion, dernier_numero) "
                 "VALUES (7, 1, 'CE2 A', 'CE2', '2026-2027', '2026-12-21', 'images', 2)")
    for numero, prenom in ((1, "Léa"), (2, "Hugo")):
        conn.execute("INSERT INTO eleve (classe_id, numero, nom, prenom, code, cree) VALUES (7, ?, 'ARNAUD', ?, 'e', "
                     "'2026-12-21')", (numero, prenom))
    conn.execute("INSERT INTO groupe (id, classe_id, nom, nature, cree) VALUES (3, 7, 'G', 'consolider', '2026-12-21')")
    conn.execute("INSERT INTO publication (classe_id, exercice, creee) VALUES (7, 'qcm-x', '2026-12-21')")
    with pytest.raises(sqlite3.IntegrityError):  # avant 007 : pas de classe de CM1
        conn.execute("INSERT INTO classe (enseignant_id, nom, niveau, annee, creee) VALUES (1, 'CM1 A', 'CM1', "
                     "'2026-2027', '2026-12-21')")
    return conn


def test_la_migration_007_garde_tout_et_ouvre_le_cm1_et_le_cm2(tmp_path):
    conn = base_avant_007(tmp_path)
    assert module_base.migrer(conn, MIGRATIONS) == ["007_classes_cm1_cm2"]
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1  # remises comme avant
    assert conn.execute("SELECT id, nom, niveau, connexion, dernier_numero FROM classe").fetchall() == \
        [(7, "CE2 A", "CE2", "images", 2)]
    assert [conn.execute(f"SELECT COUNT(*) FROM {t} WHERE classe_id = 7").fetchone()[0]
            for t in ("eleve", "groupe", "publication")] == [2, 1, 1]
    assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
    assert conn.execute("SELECT name FROM sqlite_master WHERE type = 'index' AND tbl_name = 'classe' "
                        "AND name = 'classe_enseignant'").fetchone()
    # le CM1 et le CM2 entrent ; une classe inconnue, non
    for niveau in ("CM1", "CM2"):
        conn.execute("INSERT INTO classe (enseignant_id, nom, niveau, annee, creee) VALUES (1, ?, ?, '2026-2027', "
                     "'2026-12-21')", (f"{niveau} A", niveau))
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO classe (enseignant_id, nom, niveau, annee, creee) VALUES (1, 'CM3 A', 'CM3', "
                     "'2026-2027', '2026-12-21')")
    # les clés étrangères tiennent toujours : supprimer la classe emporte ses élèves, ses groupes, ses publications
    conn.execute("DELETE FROM classe WHERE id = 7")
    assert [conn.execute(f"SELECT COUNT(*) FROM {t} WHERE classe_id = 7").fetchone()[0]
            for t in ("eleve", "groupe", "publication")] == [0, 0, 0]


# --- les classes, d'accord partout --------------------------------------------------------------------

def test_le_cm1_et_le_cm2_sont_partout_entre_le_ce2_et_la_6e():
    schema = registre.charger("qcm").schema["properties"]
    for liste in (programmes.NIVEAUX, classes.NIVEAUX, schema["niveau"]["enum"],
                  typing.get_args(api.NouvelleClasse.model_fields["niveau"].annotation)):
        assert list(liste)[2:6] == ["CE2", "CM1", "CM2", "6e"]
    page = (RACINE / "generateur/interface/statique/index.html").read_text(encoding="utf-8")
    ecole = re.search(r'<optgroup label="École">(.*?)</optgroup>', page, re.S)[1]
    assert re.findall(r'<option value="(\w+)"', ecole) == list(ECOLE)
    assert programmes.ECOLE == ECOLE
    assert api.NouvelleClasse(nom="CM1 A", niveau="CM1").niveau == "CM1"


@pytest.mark.parametrize("niveau", ["CM1", "CM2"])
def test_les_eleves_de_cm1_et_de_cm2_se_connectent_avec_4_images(niveau):
    assert classes.connexion_du_niveau(niveau) == "images"
    eleve = (RACINE / "generateur/classe/statique/eleve.js").read_text(encoding="utf-8")
    assert niveau in re.search(r"const ENFANT = \[(.*?)\]", eleve)[1]


@pytest.mark.parametrize("niveau", ["CM1", "CM2"])
def test_un_exercice_de_cm1_se_rend_en_style_enfant_lu_sur_demande(niveau):
    instance = json.loads(json.dumps(registre.charger("qcm").exemple))
    instance.update(matiere="histoire-des-arts", niveau=niveau)
    html = rendu.rendre(instance, "qcm")
    assert '<body data-style="enfant">' in html and "Histoire des arts" in html
    assert 'id="ecran-depart"' not in html  # pas lu d'office : seulement au CP et au CE1 (décision 2)


@pytest.mark.parametrize("niveau", ["CM1", "CM2"])
def test_un_exercice_de_cm1_entre_dans_la_banque(tmp_path, monkeypatch, niveau):
    vrai_chemin = config.chemin
    monkeypatch.setattr(config, "chemin", lambda nom: vrai_chemin(nom) if nom == "types" else tmp_path / nom)
    instance = json.loads(json.dumps(registre.charger("qcm").exemple))
    instance.update(matiere="francais", niveau=niveau, notion="Le passé simple")
    ident = generation.identifiant("qcm", instance)
    assert re.fullmatch(rf"qcm-le-passe-simple-{niveau.lower()}-\d{{8}}-\d{{6}}", ident)
    instance["meta"] = {"id": ident, "statut": banque.GENERE}
    banque.ecrire(instance)
    assert banque.charger(ident)["niveau"] == niveau


# --- le référentiel ---------------------------------------------------------------------------------

def test_le_cm1_et_le_cm2_dans_le_referentiel():
    assert [programmes.cycle(n) for n in ("CM1", "CM2", "6e")] == [3, 3, 3]
    assert programmes.rang("CE2") < programmes.rang("CM1") < programmes.rang("CM2") < programmes.rang("6e")
    assert [programmes.segment(n) for n in ("CM1", "CM2")] == ["cm1", "cm2"]
    assert programmes.ID_ATTENDU.match("francais.cm1.conjugaison.03")
    assert not programmes.ID_ATTENDU.match("francais.CM1.conjugaison.03")
    assert len(programmes.lister("francais", "CM1")) == 94  # relevé au lot 9 (test_programmes.py)
    assert programmes.verifier() == []


# --- la phrase de l'enseignant ------------------------------------------------------------------------

@pytest.mark.parametrize("phrase, niveau", [
    ("le passé simple pour mes CM2", "CM2"), ("des cm1 : les nombres décimaux", "CM1"), ("au CM 1 : le présent", "CM1"),
    ("cours moyen 1re année : les fractions", "CM1"), ("cours moyen deuxième année", "CM2"),
    # « cm2 » est aussi l'unité d'aire
    ("les aires en cm2, CE2", "CE2"), ("l'aire d'un carré de 9 cm2, 5e", "5e"), ("4 cm2 pour des 6e", "6e"),
])
def test_la_classe_lue_dans_la_phrase(phrase, niveau):
    assert analyse.lire_classe(phrase) == niveau


@pytest.mark.parametrize("phrase, matiere, niveau", [
    ("le passé simple au CM2", "francais", "CM2"),
    ("les fractions décimales pour mes CM1", "maths", "CM1"),
    # à l'école, jusqu'au CM2, les sciences sont « sciences et technologie »
    ("les SVT : la digestion, CM1", "sciences-et-technologie", "CM1"), ("le corps humain, CM2", "sciences-et-technologie", "CM2"),
    ("des CM2 : la Révolution française", "histoire-geo", "CM2"),
    # l'histoire des arts n'est pas de l'histoire-géographie
    ("l'histoire des arts au CM2", "histoire-des-arts", "CM2"), ("l'histoire de France au CM1", "histoire-geo", "CM1"),
    # au collège, rien ne change
    ("la digestion en 6e", "svt", "6e"),
    # la grammaire du cycle 3 (lot 9, étape 9.1)
    ("les prépositions, CM2", "francais", "CM2"), ("l'attribut du sujet au CM2", "francais", "CM2"),
    ("la polysémie au CM2", "francais", "CM2"), ("les conjonctions de coordination, CM1", "francais", "CM1"),
    ("phrase simple et phrase complexe, CM2", "francais", "CM2"), ("l'épithète, CM1", "francais", "CM1"),
])
def test_la_matiere_de_la_classe(phrase, matiere, niveau):
    requete = analyse.analyser(phrase).requete
    assert (requete["matiere"], requete["niveau"]) == (matiere, niveau)


# la conjugaison est prolongée au CM1 et au CM2 depuis le lot 9 (étape 9.4, tables relues le 22/12) : plus dans cette liste
@pytest.mark.parametrize("phrase", ["les fractions, CM2", "le calcul mental en CM1", "les familles d'instruments, CM2",
                                    "les symboles de la République, CM1"])
def test_aucun_generateur_encore(phrase):
    """Ni ceux du cycle 2, ni ceux du collège : au CM1 et au CM2, tout va au modèle jusqu'au lot de la matière."""
    assert procedural.aiguiller(analyse.analyser(phrase).requete) is None


@pytest.mark.parametrize("phrase, attendu", [
    ("le passé simple pour mes CM2", "francais.cm2.accord-sujet-verbe.03"),
    ("les compléments d'objet direct et indirect, CM2", "francais.cm2.phrase-simple.05"),
    ("le complément du nom, CM2", "francais.cm2.groupe-nominal.02"),
    ("les synonymes et les antonymes, CM1", "francais.cm1.relations-mots.02"),
    ("l'accord du participe passé avec être, CM1", "francais.cm1.accord-sujet-verbe.02"),
])
def test_l_objectif_du_programme_propose(phrase, attendu):
    """Le français du CM1 et du CM2 relevé (lot 9, étape 9.1) : l'objectif proposé, à vérifier, comme en 6e."""
    assert analyse.analyser(phrase).requete["attendu"] == attendu
