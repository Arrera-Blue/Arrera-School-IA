"""Phase 7, étape 7.1 : la synthèse des mesures (generateur/outils/evaluation.py) — chaque chiffre relu dans les données,
et chaque décision dite prise par l'utilisateur ou déléguée."""

import json
from pathlib import Path

import pytest

from generateur.entrainement import aveugle
from generateur.moteur import banque
from generateur.outils import evaluation

DELEGUEE = f"{aveugle.DELEGUEE}. Juste."


def exercice(ident: str, statut: str | None = None, motif: str | None = None, motifs=None, **meta) -> dict:
    """Un exercice, et sa dernière décision s'il en a une."""
    decisions = [{"statut": statut, "date": "2026-12-05T10:00:00", "motif": motif} | ({"motifs": motifs} if motifs else {})]
    return {"type": "qcm", "titre": "Essai", "questions": [],
            "meta": {"id": ident, "statut": statut or banque.GENERE, **({"decisions": decisions} if statut else {}), **meta}}


def ecrire(dossier: Path, instances: list[dict]) -> None:
    dossier.mkdir(parents=True, exist_ok=True)
    for i in instances:
        (dossier / f"{i['meta']['id']}.json").write_text(json.dumps(i, ensure_ascii=False), encoding="utf-8")


def comparaison(racine: Path, nom: str, plan: dict, exercices: dict[tuple[str, int], dict | None]) -> None:
    """Une comparaison mélangée : (côté, demande) → l'exercice relu (None : jamais produit)."""
    dossier = racine / nom
    dossier.mkdir(parents=True)
    (dossier / "plan.json").write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
    cle = {i["meta"]["id"]: {"modele": m, "n": n} for (m, n), i in exercices.items() if i}
    (dossier / "cle.json").write_text(json.dumps(cle), encoding="utf-8")
    ecrire(aveugle.chemins(dossier)["banque"], [i for i in exercices.values() if i])


@pytest.fixture
def donnees(tmp_path):
    racine = tmp_path / "aveugle"
    accepte, rejete = banque.ACCEPTE, banque.REJETE
    comparaison(racine, "chemins", {"date": "2026-12-04", "nature": "chemins", "cotes": ["modele", "procedural"],
                                    "demandes": [{"n": 1, "demande": {"matiere": "anglais", "niveau": "CP"}},
                                                 {"n": 2, "demande": {"matiere": "francais", "niveau": "CE2"}},
                                                 {"n": 3, "demande": {"matiere": "anglais", "niveau": "CE2"}}]}, {
        ("modele", 1): exercice("aveugle-01", rejete, DELEGUEE, ["hors_programme"]),
        ("modele", 2): exercice("aveugle-02", rejete, DELEGUEE, ["reponse_fausse", "plusieurs_justes"]),
        ("modele", 3): exercice("aveugle-03", accepte, DELEGUEE),
        ("procedural", 1): exercice("aveugle-04", accepte, DELEGUEE),
        ("procedural", 2): exercice("aveugle-05", accepte, DELEGUEE),
        ("procedural", 3): exercice("aveugle-06", accepte, DELEGUEE)})
    comparaison(racine, "modeles", {"date": "2026-11-06", "adaptateur": {"nom": "essai.gguf"},
                                    "demandes": [{"n": 1, "demande": {"matiere": "maths", "niveau": "6e"}},
                                                 {"n": 2, "demande": {"matiere": "maths", "niveau": "5e"}}]}, {
        ("base", 1): exercice("aveugle-11", accepte), ("base", 2): exercice("aveugle-12", rejete),
        ("entraine", 1): exercice("aveugle-13", rejete), ("entraine", 2): None})  # rejeté par N1 → N4
    ecrire(tmp_path / "banque", [
        exercice("qcm-1", accepte, None, origine="procedural"),
        exercice("qcm-2", accepte, "Accepté par Claude à la demande de l'utilisateur", origine="procedural"),
        exercice("qcm-3", accepte, DELEGUEE, origine="procedural"), exercice("qcm-4", origine="procedural"),
        exercice("qcm-5", accepte, None, regenerations=[{}, {}], fournisseur="llamacpp")])
    (tmp_path / "rejets").mkdir()
    ecrire(tmp_path / "lot", [exercice("lot-1", accepte, None, modifications=[{}]), exercice("lot-2", rejete, None),
                              exercice("lot-3")])
    return evaluation.rapport(racine, tmp_path / "banque", tmp_path / "rejets", tmp_path / "lot")


@pytest.mark.parametrize("motif, qui", [
    (None, evaluation.UTILISATEUR), ("Trop facile.", evaluation.UTILISATEUR), (DELEGUEE, evaluation.DELEGUEE),
    ("Décision de Claude (Opus 5.5) (relecture déléguée)", evaluation.DELEGUEE),
    ("Accepté par Claude à la demande de l'utilisateur", evaluation.DELEGUEE)])
def test_qui_a_juge(motif, qui):
    assert evaluation.auteur(exercice("x", banque.ACCEPTE, motif)) == qui
    assert evaluation.auteur(exercice("x")) == evaluation.auteur(None) == evaluation.PAS_DECIDE


def test_les_deux_chemins(donnees):
    assert ("| chemins | anglais 2, français 1 (CP, CE2) | 3 | 1 sur 3 | 3 sur 3 | 1 | 0 | déléguée |" in donnees)
    # au CP et au CE1, l'anglais s'entend : le modèle seul ne pouvait pas réussir, la dernière ligne retire la demande
    assert "| **Sans l'anglais du CP et du CE1** | français 1, anglais 1 (CE2) | 2 | 1 sur 2 | 2 sur 2 | 1 | 0 |" in donnees
    assert "ne pouvait pas réussir cette demande. La dernière ligne la retire." in donnees


def test_les_deux_modeles(donnees):
    # un exercice jamais produit ne compte ni accepté ni faux ; un rejet sans motif : on ne sait pas s'il est faux
    assert ("| modeles | `essai.gguf` | 2 | 1 sur 2 | 0 sur 2 | inconnu (1 rejet sans motif) | "
            "inconnu (1 rejet sans motif) | l'utilisateur |") in donnees


def test_les_banques(donnees):
    assert "| Générateur procédural | 4 | 3 | 0 | 1 | déléguée (2), l'utilisateur (1) | 0 | 0 |" in donnees
    assert "| Modèle seul | 1 | 1 | 0 | 0 | l'utilisateur | 0 | 2 |" in donnees
    assert "| Lot d'entraînement | 3 | 1 | 1 | 1 | l'utilisateur | 1 | 0 |" in donnees


def test_ce_qui_manque(donnees):
    # de l'utilisateur : 2 dans la banque, 2 dans le lot, 3 dans la comparaison des modèles ; déléguées : 6 + 2
    assert "Décisions prises : 7 par l'utilisateur, 8 déléguées ; **aucune par un relecteur extérieur au projet**" in donnees


def test_la_commande(tmp_path, monkeypatch, capsys, donnees):
    from generateur.moteur import config
    monkeypatch.setattr(config, "chemin", lambda nom: {"entrainement": tmp_path, "banque": tmp_path / "banque",
                                                       "rejets": tmp_path / "rejets"}[nom])
    monkeypatch.setattr("sys.argv", ["evaluation", "--sortie", str(tmp_path / "evaluation.md")])
    evaluation.main()
    assert "rapport écrit" in capsys.readouterr().out
    assert (tmp_path / "evaluation.md").read_text(encoding="utf-8").startswith("# Évaluation : la synthèse des mesures")
