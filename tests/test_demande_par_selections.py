"""Lot A1 : la demande par sélections (docs/Lots-A/lot-A1-demande-par-selections.md) — les notions que les
générateurs savent faire, classe par classe et matière par matière (`procedural.notions_de`, `GET /api/notions`) ; une
notion choisie dans les listes (le générateur, une ou plusieurs notions précises) va à ce générateur et à ces notions,
sans rien deviner ; les 20 demandes du critère de fin du lot 9, refaites par les listes ; l'ancien chemin (la phrase)
inchangé."""

import shutil
import sys
from pathlib import Path

import pytest

from generateur import procedural, programmes
from generateur.moteur import analyse, config, generation
from generateur.procedural import tables

sys.path.insert(0, str(Path(__file__).parent))
import test_critere_lot_9 as critere_9  # noqa: E402
from test_api import MOT_DE_PASSE, Modele  # noqa: E402

MATIERES = sorted({m.MATIERE for m in procedural.notions().values()})


@pytest.fixture
def relues(tmp_path, monkeypatch):
    copie = tmp_path / "donnees"
    shutil.copytree(tables.DOSSIER, copie)
    monkeypatch.setattr(tables, "DOSSIER", copie)
    for matiere, nom in tables.lister():
        tables.relire(matiere, nom, "Essai")
    return copie


def par_les_listes(matiere, niveau, generateur, precisions, **reste) -> dict:
    notion = ", ".join(precisions) or procedural.notions()[generateur].TITRE
    return {"type": "qcm", "matiere": matiere, "niveau": niveau, "notion": notion, "generateur": generateur,
            "precisions": precisions, **reste}


# --- les notions des listes --------------------------------------------------------------------------

def test_chaque_notion_des_listes_va_a_son_generateur_et_a_sa_notion(relues):
    total = 0
    for niveau in programmes.NIVEAUX:
        for matiere in MATIERES:
            for n in procedural.notions_de(matiere, niveau):
                total += 1
                demande = par_les_listes(matiere, niveau, n["generateur"], [n["precision"]] if n["precision"] else [])
                assert procedural.aiguiller(demande) == n["generateur"], (niveau, n)
                choix = procedural.selection(procedural.notions()[n["generateur"]], demande, niveau)
                assert choix.genres and choix.titres == ([] if n["toutes"] else [n["titre"]]), (niveau, n)
                assert all(a.startswith(f"{matiere}.{programmes.segment(niveau)}.") for a in n["attendus"]), (niveau, n)
    assert total > 800


def test_une_liste_par_generateur_et_ses_notions(relues):
    notions = procedural.notions_de("francais", "CM2")
    generateurs = [n["generateur"] for n in notions if n["toutes"]]
    assert generateurs == ["conjugaison", "accords", "phrase", "vocabulaire", "fonctions"]
    passe_simple = next(n for n in notions if n["titre"] == "le passé simple")
    assert passe_simple["generateur"] == "conjugaison" and passe_simple["attendus"]
    assert not [n for n in notions if "{}" in n["titre"]]  # « la table de {} » : le nombre se lit dans la phrase
    # la polysémie au CM2, pas au CM1 ; rien au CP qui ne soit du cycle 2
    assert "la polysémie" in [n["titre"] for n in notions]
    assert "la polysémie" not in [n["titre"] for n in procedural.notions_de("francais", "CM1")]
    # le chemin que la page annonce : des réponses lues dans des tables relues, ou calculées (les maths de 6e)
    assert all(n["tables"] for n in notions)
    assert not any(n["tables"] for n in procedural.notions_de("maths", "6e"))


def test_les_matieres_de_chaque_classe():
    """La liste « Matière » de la demande : les matières de la classe (docs/plans/matieres-cp-3e.md)."""
    assert "sciences-et-technologie" in programmes.matieres_de("CE1") and "svt" not in programmes.matieres_de("CE1")
    assert "histoire-des-arts" not in programmes.matieres_de("CE2") and "histoire-des-arts" in programmes.matieres_de("CM1")
    assert "svt" in programmes.matieres_de("6e") and "sciences-et-technologie" not in programmes.matieres_de("6e")
    assert "questionner-le-monde" not in {m for n in programmes.NIVEAUX for m in programmes.matieres_de(n)}
    assert programmes.matieres_de("Terminale") == ()
    # rien de ce que savent faire les générateurs ou le référentiel n'est caché par la liste
    for niveau in programmes.NIVEAUX:
        for matiere in MATIERES:
            if procedural.notions_de(matiere, niveau):
                assert matiere in programmes.matieres_de(niveau), (matiere, niveau)
    for document in programmes.documents():
        assert document["matiere"] in programmes.matieres_de(document["niveau"]), document["matiere"]


def test_un_generateur_dont_une_table_n_est_pas_relue_n_est_pas_propose(tmp_path, monkeypatch):
    import yaml
    copie = tmp_path / "donnees"
    shutil.copytree(tables.DOSSIER, copie)
    monkeypatch.setattr(tables, "DOSSIER", copie)
    for matiere, nom in tables.lister():
        tables.relire(matiere, nom, "Essai")
    relectures = yaml.safe_load((copie / tables.RELECTURES).read_text(encoding="utf-8"))
    del relectures["francais/synonymes"]  # la table des synonymes pas (ou plus) relue
    (copie / tables.RELECTURES).write_text(yaml.safe_dump(relectures, allow_unicode=True), encoding="utf-8")
    assert "vocabulaire" not in {n["generateur"] for n in procedural.notions_de("francais", "CM2")}
    # choisi quand même : au modèle, jamais à un autre générateur
    assert procedural.aiguiller(par_les_listes("francais", "CM2", "vocabulaire", ["les synonymes"])) is None


def test_plusieurs_notions_d_un_meme_generateur(relues):
    demande = par_les_listes("francais", "CM1", "conjugaison", ["l'imparfait", "le futur"], nb_questions=10)
    assert procedural.aiguiller(demande) == "conjugaison"
    assert procedural.selection(procedural.notions()["conjugaison"], demande, "CM1").titres == ["l'imparfait", "le futur"]


@pytest.mark.parametrize("demande, attendu", list(zip(critere_9.DEMANDES, critere_9.ATTENDU)),
                         ids=[d["phrase"] for d in critere_9.DEMANDES])
def test_les_20_demandes_du_lot_9_par_les_listes(relues, tmp_path, monkeypatch, demande, attendu):
    """Ce que l'analyse de la phrase trouvait, les listes le donnent : le même générateur, les mêmes notions, et un
    exercice sans avertissement."""
    vrai_chemin = config.chemin
    monkeypatch.setattr(config, "chemin", lambda nom: vrai_chemin(nom) if nom == "types" else tmp_path / nom)
    generateur, titres = attendu
    r = analyse.analyser(demande["phrase"]).requete
    listes = par_les_listes(r["matiere"], r["niveau"], generateur, titres, nb_questions=r["nb_questions"])
    assert procedural.aiguiller(listes) == generateur
    assert procedural.selection(procedural.notions()[generateur], listes, r["niveau"]).titres == titres
    exercice = generation.generer(listes, "qcm", "maquette", mode="auto", graine=demande["graine"])
    assert exercice["meta"]["origine"] == "procedural" and exercice["meta"]["avertissements"] == []
    assert len(exercice["questions"]) == r["nb_questions"]


# --- l'API ------------------------------------------------------------------------------------------

@pytest.fixture
def client(relues, tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from generateur.donnees import comptes
    from generateur.interface.api import creer_application, decrire_erreur
    from generateur.interface.taches import File
    vrai_chemin = config.chemin
    monkeypatch.setattr(config, "chemin", lambda nom: vrai_chemin(nom) if nom == "types" else tmp_path / nom)
    monkeypatch.setattr(generation, "creer", lambda nom, reglages: Modele())
    app = creer_application(File(decrire_erreur=decrire_erreur))
    comptes.creer(app.state.base, "prof", "Professeur Essai", MOT_DE_PASSE, "admin")
    c = TestClient(app, base_url="http://127.0.0.1:8000")
    c.file = app.state.file
    assert c.post("/api/session", json={"identifiant": "prof", "mot_de_passe": MOT_DE_PASSE}).status_code == 200
    return c


def test_l_api_donne_les_matieres_de_chaque_classe(client):
    par_niveau = client.get("/api/types").json()["matieres_par_niveau"]
    assert set(par_niveau) == set(programmes.NIVEAUX)
    assert par_niveau["CM2"][0] == "francais" and "histoire-des-arts" in par_niveau["CM2"]
    assert "sciences-et-technologie" in par_niveau["CP"] and "svt" in par_niveau["4e"]


@pytest.mark.parametrize("demande, attendu", list(zip(critere_9.DEMANDES, critere_9.ATTENDU)),
                         ids=[d["phrase"] for d in critere_9.DEMANDES])
def test_l_analyse_remplit_les_listes(relues, demande, attendu):
    """L'ancien chemin : la phrase analysée montre son générateur et ses notions, telles que la génération les tirera, et
    elles sont dans les listes de la classe (les 20 demandes du lot 9)."""
    from generateur.interface.api import _procedural
    r = analyse.analyser(demande["phrase"]).requete
    trouve = _procedural(r)
    assert (trouve["nom"], trouve["precisions"]) == attendu
    dans_les_listes = {(n["generateur"], n["precision"]) for n in procedural.notions_de(r["matiere"], r["niveau"])}
    assert (trouve["nom"], "") in dans_les_listes
    assert all((trouve["nom"], p) in dans_les_listes for p in trouve["precisions"])


def test_l_api_donne_les_notions(client):
    reponse = client.get("/api/notions", params={"matiere": "francais", "niveau": "CM1"}).json()
    titres = [n["titre"] for n in reponse["notions"]]
    assert "le sujet" in titres and "les synonymes" in titres and reponse["niveau"] == "CM1"


def test_l_api_genere_ce_qui_est_choisi_dans_les_listes(client):
    corps = {"type": "qcm", "matiere": "francais", "niveau": "CM2", "notion": "le passé simple", "nb_questions": 5,
             "generateur": "conjugaison", "precisions": ["le passé simple"], "fournisseur": "maquette"}
    tache = client.post("/api/generations", json=corps)
    assert tache.status_code == 202, tache.text
    fini = client.file.attendre(tache.json()["id"], 20)
    vue = client.get(f"/api/exercices/{fini['exercice']}").json()["exercice"]
    assert vue["meta"]["origine"] == "procedural" and vue["meta"]["generateur"] == "conjugaison"
    assert vue["meta"]["precision"]["titres"] == ["le passé simple"]
    inconnu = client.post("/api/generations", json={**corps, "generateur": "inconnu"})
    assert inconnu.status_code == 422


def test_l_api_accepte_chaque_generateur_des_listes(client):
    """Le nom de chaque générateur passe la demande (« fractions_cycle_2 » était refusé : critère du lot A1)."""
    from generateur.interface.api import Demande
    for nom in procedural.notions():
        assert Demande(generateur=nom).generateur == nom
    corps = {"type": "qcm", "matiere": "maths", "niveau": "CE1", "notion": "Les fractions", "nb_questions": 8,
             "generateur": "fractions_cycle_2", "precisions": [], "fournisseur": "maquette"}
    tache = client.post("/api/generations", json=corps)
    assert tache.status_code == 202, tache.text
    fini = client.file.attendre(tache.json()["id"], 20)
    vue = client.get(f"/api/exercices/{fini['exercice']}").json()["exercice"]
    assert vue["meta"]["generateur"] == "fractions_cycle_2" and len(vue["questions"]) == 8


def test_l_api_d_analyse_donne_les_notions_de_la_phrase(client):
    resultat = client.post("/api/analyser", json={"phrase": "un QCM de 5 questions sur le passé simple pour des CM2"}).json()
    assert resultat["procedural"]["nom"] == "conjugaison" and resultat["procedural"]["precisions"] == ["le passé simple"]
    # « la table de 3 » : un titre à compléter, hors des listes ; la page garde alors le texte libre
    resultat = client.post("/api/analyser", json={"phrase": "un QCM de maths sur la table de 3 pour des CE1"}).json()
    titres = {n["titre"] for n in client.get("/api/notions", params={"matiere": "maths", "niveau": "CE1"}).json()["notions"]}
    assert resultat["procedural"] and not set(resultat["procedural"]["precisions"]) <= titres
