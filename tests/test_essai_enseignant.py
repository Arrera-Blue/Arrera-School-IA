"""Phase 7, étape 7.3 : l'essai de l'application par un enseignant (generateur/outils/essai_enseignant.py) — le SUS (ses
10 phrases mot pour mot, son calcul, ses qualificatifs), la page, le fichier d'une séance (une donnée extérieure, vérifiée),
le bilan et la synthèse. La page elle-même s'essaie dans Chrome : tests/navigateur/essai_enseignant.mjs."""

import json
import re

import pytest

from generateur.moteur import banque
from generateur.outils import essai_enseignant as ee
from generateur.outils import evaluation


def test_le_sus_mot_pour_mot():
    """La traduction française validée (Gronier et Baudet, 2021) : la recopier, pas la reformuler."""
    assert len(ee.SUS) == 10 and ee.SUS[0] == "Je voudrais utiliser ce système fréquemment."
    assert ee.SUS[6] == "La plupart des gens apprendront à utiliser ce système très rapidement."
    assert ee.SUS[8] == "Je me suis senti·e très confiant·e en utilisant ce système."
    assert ee.ECHELLE == ("pas du tout d’accord", "très peu d’accord", "moyennement d’accord", "assez d’accord",
                          "tout à fait d’accord")


@pytest.mark.parametrize("reponses, score", [([5, 1] * 5, 100), ([1, 5] * 5, 0), ([3] * 10, 50), ([4, 2] * 5, 75),
                                              ([5] * 10, 50), ([4, 1, 5, 2, 4, 1, 4, 2, 4, 3], 80)])
def test_le_score(reponses, score):
    assert ee.score_sus(reponses) == score


@pytest.mark.parametrize("score, texte", [
    (75, "entre « bonne » (71,4) et « excellente » (85,5)"), (20, "sous « la pire qu’on puisse imaginer » (25)"),
    (95, "au-dessus de « la meilleure qu’on puisse imaginer » (90,9)"), (50.9, "entre « acceptable » (50,9) et « bonne » (71,4)")])
def test_les_qualificatifs(score, texte):
    assert ee.qualifier(score) == texte


def test_la_page():
    html = ee.page()
    assert all(item in html for item in ee.SUS[:3]) and "J&#39;aurais" not in html.replace("J’aurais", "")
    assert "default-src 'none'" in html and not re.search(r"<(?:script|link|img)[^>]+(?:src|href)=", html)
    assert html.count('name="sus-') == 50 and "Gronier et Baudet (2021)" in html


def seance(**changements) -> dict:
    base = {"version": 1, "code": "E1", "consentement": True,
            "profil": {"enseignant": True, "classes": ["CE2"], "anciennete": "plus de 15 ans"},
            "taches": {"preparer": {"reussite": "seul", "minutes": 4, "remarques": ""},
                       "relire": {"reussite": "aide", "minutes": 6.5, "remarques": "Le bouton | <b>Modifier</b>"},
                       "essayer": {"reussite": "seul", "minutes": 3, "remarques": ""}},
            "exercices": ["qcm-essai-1", "qcm-essai-2"], "sus": [4, 2] * 5,
            "ouvertes": {"plu": "Rapide.", "gene": "", "servirait": "oui", "pourquoi": "Gain de temps.",
                         "minutes_habituelles": 30}, "date": "2026-12-06T10:00:00Z"}
    return base | changements


def test_une_bonne_seance():
    propre = ee.verifier(seance())
    assert propre["code"] == "E1" and propre["ouvertes"]["minutes_habituelles"] == 30
    assert ee.verifier(seance(profil={"enseignant": False}, ouvertes={}))["ouvertes"]["servirait"] is None


@pytest.mark.parametrize("changement, message", [
    ({"code": "R1"}, "le code"), ({"consentement": False}, "le consentement"), ({"profil": {"enseignant": True}}, "le profil"),
    ({"taches": {"preparer": {"reussite": "bof", "minutes": 4}}}, "la tâche"),
    ({"taches": {"preparer": {"reussite": "seul", "minutes": 0}}}, "la tâche"),
    ({"taches": {"preparer": {"reussite": "seul", "minutes": True}}}, "la tâche"),
    ({"taches": {"autre": {}}}, "les tâches"), ({"exercices": ["../../etc/passwd"]}, "les identifiants"),
    ({"sus": [4, 2] * 4}, "le questionnaire"), ({"sus": [6] + [4] * 9}, "le questionnaire"),
    ({"ouvertes": {"servirait": "jamais"}}, "les questions ouvertes"),
    ({"ouvertes": {"minutes_habituelles": -3}}, "le temps habituel"),
    ({"ouvertes": {"plu": "x" * 601}}, "plu"), ({"nom": "Martin"}, "pas un fichier de séance")])
def test_une_mauvaise_seance_est_refusee(changement, message):
    with pytest.raises(ee.SeanceInvalide, match=message):
        ee.verifier(seance(**changement))


def test_importer_et_bilan(tmp_path):
    ici, la_banque = tmp_path / "essai", tmp_path / "banque"
    assert ee.bilan(ici, la_banque) is None
    for contenu, message in ((b"pas du json", "JSON illisible"), (b"x" * 100_001, "trop gros")):
        (tmp_path / "mauvais.json").write_bytes(contenu)
        with pytest.raises(ee.SeanceInvalide, match=message):
            ee.importer(tmp_path / "mauvais.json", ici)
    la_banque.mkdir()
    (la_banque / "qcm-essai-1.json").write_text(json.dumps({"meta": {"id": "qcm-essai-1", "statut": banque.ACCEPTE,
                                                                     "origine": "procedural", "modifications": [{}]}}),
                                                 encoding="utf-8")
    (la_banque / "qcm-essai-3.json").write_text(json.dumps({"meta": {"id": "qcm-essai-3", "statut": banque.REJETE,
                                                                     "origine": "modele"}}), encoding="utf-8")
    for code, sus, faits in (("E1", [4, 2] * 5, ["qcm-essai-1", "qcm-essai-2"]), ("E2", [5, 1] * 5, ["qcm-essai-1", "qcm-essai-3"])):
        (tmp_path / f"{code}.json").write_text(json.dumps(seance(code=code, sus=sus, exercices=faits)), encoding="utf-8")
        ee.importer(tmp_path / f"{code}.json", ici)
    texte = ee.bilan(ici, la_banque)
    assert ("| E1 | enseignant (CE2 ; plus de 15 ans) | 75 | réussie seul(e), 4 min | réussie avec une aide, 6,5 min | "
            "réussie seul(e), 3 min | oui | 30 min |") in texte
    assert "**Le SUS** : médiane 87,5 sur 100 (2 séance(s)), entre « excellente » (85,5) et « la meilleure" in texte
    assert "| E1 | qcm-essai-1 | le programme | accepte | 1 | 0 |" in texte
    assert "| E1 | qcm-essai-2 | — | introuvable | 0 | 0 |" in texte
    assert "| E2 | qcm-essai-3 | le modèle | rejete | 0 | 0 |" in texte
    assert "Écrits par le programme : **2 sur 3**" in texte  # l'introuvable ne compte pas
    assert "<b>" not in texte and "E1, tâche 2 : Le bouton    b Modifier /b" in texte
    synthese = evaluation.rapport(tmp_path / "rien", la_banque, tmp_path / "banque", None, None, ici)
    assert "## 8. L'essai de l'application" in synthese and "- L'essai de l'application : 2 séance(s) (§8)." in synthese
