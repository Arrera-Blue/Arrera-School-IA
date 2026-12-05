"""Phase 7, étape 7.2 : la relecture par des personnes extérieures (generateur/outils/relecture_externe.py) — le tirage
(à l'aveugle : ni titre, ni difficulté, les propositions mélangées, les deux versions loin l'une de l'autre ; jamais
l'anglais du CP et du CE1), la page, le fichier renvoyé (une donnée extérieure, vérifiée), les résultats et l'accord.
La page elle-même s'essaie dans Chrome : tests/navigateur/relecture.mjs."""

import json
import re
from pathlib import Path

import pytest

from generateur.entrainement import aveugle
from generateur.moteur import banque
from generateur.outils import evaluation, relecture_externe as rx


def exercice(n: int, chemin: str, matiere: str, statut: str, motifs=None) -> dict:
    questions = [{"enonce": f"Question {k} de la demande {n} ?", "propositions": ["a", "b", "c", "d"],
                  "index_correct": 0, "explication": "Parce que.", **({"difficulte": "facile"} if chemin == "modele" else {})}
                 for k in range(1, 4)]
    decision = {"statut": statut, "date": "2026-12-05", "motif": "Décision déléguée."} | ({"motifs": motifs} if motifs else {})
    return {"type": "qcm", "titre": f"Titre du {chemin}", "matiere": matiere, "questions": questions,
            "meta": {"statut": statut, "decisions": [decision]}}


def comparaison(racine: Path, nom: str, demandes: list[tuple[str, str]]) -> None:
    """Une comparaison des deux chemins : (matière, classe) par demande ; le modèle rejeté une fois sur deux."""
    dossier = racine / nom
    (dossier / "originaux").mkdir(parents=True)
    plan = {"date": "2026-12-04", "nature": "chemins", "cotes": ["modele", "procedural"],
            "demandes": [{"n": n, "phrase": f"demande {nom}-{n}", "demande": {"matiere": m, "niveau": c}}
                         for n, (m, c) in enumerate(demandes, start=1)]}
    (dossier / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    cle, instances = {}, aveugle.chemins(dossier)["banque"]
    instances.mkdir(parents=True)
    for n, (matiere, _) in enumerate(demandes, start=1):
        for chemin in rx.CHEMINS:
            rejet = chemin == "modele" and n % 2
            x = exercice(n, chemin, matiere, banque.REJETE if rejet else banque.ACCEPTE, ["reponse_fausse"] if rejet else None)
            (dossier / "originaux" / f"{chemin}-{n:02d}.json").write_text(json.dumps(x), encoding="utf-8")
            ident = f"aveugle-{len(cle) + 1:02d}"
            cle[ident] = {"modele": chemin, "n": n}
            (instances / f"{ident}.json").write_text(json.dumps(x | {"meta": x["meta"] | {"id": ident}}), encoding="utf-8")
    (dossier / "cle.json").write_text(json.dumps(cle), encoding="utf-8")


@pytest.fixture
def racine(tmp_path):
    r = tmp_path / "aveugle"
    comparaison(r, "francais", [("francais", "CE1")] * 6)
    comparaison(r, "sciences", [("sciences-et-technologie", "CP")] * 6)
    comparaison(r, "anglais", [("anglais", "CP"), ("anglais", "CE1")] * 3 + [("anglais", "CE2")] * 5)
    return r


@pytest.fixture
def tirage(racine):
    return rx.tirer(racine)


def test_le_tirage(tirage):
    exercices, cle = tirage
    assert len(exercices) == 24 and [e["id"] for e in exercices] == [f"R{i:02d}" for i in range(1, 25)]
    assert sum(c["chemin"] == "modele" for c in cle.values()) == 12  # chaque demande, par les deux chemins
    assert {c["comparaison"] for c in cle.values()} == {"francais", "sciences", "anglais"}
    # l'anglais du CP et du CE1 : jamais (le modèle écrit l'anglais, que ces classes ne lisent pas)
    assert all(e["classe"] == "CE2" for e in exercices if cle[e["id"]]["matiere"] == "anglais")
    # les deux versions d'une même demande, loin l'une de l'autre
    rangs = {}
    for rang, e in enumerate(exercices):
        rangs.setdefault((cle[e["id"]]["comparaison"], cle[e["id"]]["n"]), []).append(rang)
    assert all(len(r) == 2 and abs(r[0] - r[1]) >= rx.ECART_MIN for r in rangs.values())


def test_rien_ne_dit_le_chemin(tirage, racine):
    exercices, cle = tirage
    texte = json.dumps(exercices, ensure_ascii=False)
    assert "Titre du" not in texte and "difficulte" not in texte and "modele" not in texte
    # les propositions mélangées : la bonne réponse n'est plus toujours la première ; elle reste la même
    assert {q["bonne"] for e in exercices for q in e["questions"]} == {0, 1, 2, 3}
    assert all(q["propositions"][q["bonne"]] == "a" for e in exercices for q in e["questions"])
    assert {c["deleguee"] for c in cle.values()} == {banque.ACCEPTE, banque.REJETE}
    assert rx.tirer(racine) == tirage  # le même tirage, toujours


def test_preparer_une_fois_pour_toutes(racine, tmp_path):
    ici, sortie = tmp_path / "relecture", tmp_path / "sortie" / "relecture.html"
    rx.preparer(racine, ici, sortie)
    assert sortie.is_file() and (ici / "tirage.json").is_file()
    rx.preparer(racine, ici, sortie)  # refait : le même tirage, la page refaite
    (racine / "francais" / "originaux" / "modele-01.json").write_text(json.dumps(exercice(1, "modele", "francais", "rejete")
                                                                                | {"questions": []}), encoding="utf-8")
    tirage = json.loads((ici / "tirage.json").read_text(encoding="utf-8"))
    if any(c["comparaison"] == "francais" and c["n"] == 1 for c in tirage["cle"].values()):
        with pytest.raises(ValueError, match="le tirage a changé"):
            rx.preparer(racine, ici, sortie)


def test_la_page(tirage):
    exercices, _ = tirage
    html = rx.page(exercices)
    assert "24 exercices</b>, 72 questions en tout (environ 35 minutes)" in html
    assert "default-src 'none'" in html and not re.search(r"<(?:script|link|img)[^>]+(?:src|href)=", html)
    assert "Titre du" not in html


def test_un_texte_d_exercice_ne_sort_pas_du_json(tirage):
    exercices, _ = tirage
    exercices[0]["questions"][0]["enonce"] = "</script><script>alert(1)</script>"
    html = rx.page(exercices)
    assert "</script><script>alert(1)" not in html


# --- le fichier renvoyé : une donnée extérieure ----------------------------------------------------------------

IDS = {f"R{i:02d}" for i in range(1, 25)}


def fichier(**changements) -> dict:
    base = {"version": 1, "code": "R1", "profil": {"enseignant": True, "classes": ["CE1"], "anciennete": "5 à 15 ans"},
            "reponses": {"R01": {"avis": "tel_quel", "motifs": [], "commentaire": ""},
                         "R02": {"avis": "non", "motifs": ["plusieurs_justes"], "commentaire": " Deux justes. "}},
            "date": "2026-12-05T10:00:00Z"}
    return base | changements


def test_un_bon_fichier():
    propre = rx.verifier(fichier(), IDS)
    assert propre["code"] == "R1" and propre["reponses"]["R02"]["commentaire"] == "Deux justes."
    assert rx.verifier(fichier(profil={"enseignant": False}), IDS)["profil"] == {"enseignant": False}


@pytest.mark.parametrize("changement, message", [
    ({"code": "Lois"}, "le code"), ({"code": "R1; rm -rf"}, "le code"),
    ({"profil": {"enseignant": "oui"}}, "le profil"), ({"profil": {"enseignant": True}}, "les classes"),
    ({"profil": {"enseignant": True, "classes": ["CE1"], "anciennete": "longtemps"}}, "l'ancienneté"),
    ({"reponses": {}}, "aucune réponse"), ({"reponses": {"R99": {"avis": "non"}}}, "pas un exercice du tirage"),
    ({"reponses": {"R01": {"avis": "peut-être"}}}, "l'avis"),
    ({"reponses": {"R01": {"avis": "non", "motifs": ["autre chose"]}}}, "les motifs"),
    ({"reponses": {"R01": {"avis": "tel_quel", "motifs": ["reponse_fausse"]}}}, "les motifs"),
    ({"reponses": {"R01": {"avis": "non", "commentaire": "x" * 601}}}, "le commentaire"),
    ({"pirate": True}, "pas un fichier de relecture")])
def test_un_mauvais_fichier_est_refuse(changement, message):
    with pytest.raises(rx.ReponsesInvalides, match=message):
        rx.verifier(fichier(**changement), IDS)


def test_importer(racine, tmp_path):
    ici = tmp_path / "relecture"
    rx.preparer(racine, ici, tmp_path / "relecture.html")
    for contenu, message in ((b"\xff\xfe pas du json", "JSON illisible"), (b"x" * 200_001, "trop gros")):
        (tmp_path / "mauvais.json").write_bytes(contenu)
        with pytest.raises(rx.ReponsesInvalides, match=message):
            rx.importer(tmp_path / "mauvais.json", ici)
    (tmp_path / "relecture-R1.json").write_text(json.dumps(fichier()), encoding="utf-8")
    rx.importer(tmp_path / "relecture-R1.json", ici)
    assert json.loads((ici / "reponses" / "R1.json").read_text(encoding="utf-8"))["reponses"]["R01"]["avis"] == "tel_quel"


# --- les résultats ---------------------------------------------------------------------------------------------

def test_le_kappa_de_cohen():
    assert rx.kappa(["oui", "non", "oui", "non"], ["oui", "non", "oui", "non"]) == 1
    assert rx.kappa(["oui", "oui", "non", "non"], ["oui", "non", "oui", "non"]) == 0  # l'accord du hasard
    assert rx.kappa(["oui"] * 3, ["oui"] * 3) is None and rx.kappa([], []) is None
    # l'exemple classique : 20 accords « oui », 15 « non », 10 et 5 désaccords sur 50 → 0,4
    a = ["oui"] * 20 + ["oui"] * 5 + ["non"] * 10 + ["non"] * 15
    b = ["oui"] * 20 + ["non"] * 5 + ["oui"] * 10 + ["non"] * 15
    assert round(rx.kappa(a, b), 2) == 0.4


def test_le_bilan(racine, tmp_path):
    ici = tmp_path / "relecture"
    rx.preparer(racine, ici, tmp_path / "relecture.html")
    assert rx.bilan(ici) is None
    cle = json.loads((ici / "tirage.json").read_text(encoding="utf-8"))["cle"]
    # R1, enseignant : accepte le générateur, rejette le modèle (réponse fausse) ; R2, non-enseignant : tout « retouche »
    r1 = {i: {"avis": "tel_quel" if c["chemin"] == "procedural" else "non",
              "motifs": [] if c["chemin"] == "procedural" else ["reponse_fausse"],
              "commentaire": "Faux | <b>!</b>" if i == "R01" else ""} for i, c in cle.items()}
    r2 = {i: {"avis": "retouche", "motifs": ["enonce_ambigu"]} for i in cle}
    for code, profil, reponses in (("R1", {"enseignant": True, "classes": ["CP"], "anciennete": "plus de 15 ans"}, r1),
                                   ("R2", {"enseignant": False}, r2)):
        (tmp_path / f"{code}.json").write_text(json.dumps({"code": code, "profil": profil, "reponses": reponses}), encoding="utf-8")
        rx.importer(tmp_path / f"{code}.json", ici)
    texte = rx.bilan(ici)
    assert "| enseignants (1) | Générateur procédural | 12 | 12 | 0 | 0 | 0 |" in texte
    assert "| enseignants (1) | Modèle seul | 12 | 0 | 0 | 12 | 12 |" in texte
    assert "| non-enseignants (1) | Modèle seul | 12 | 0 | 12 | 0 | 0 |" in texte
    assert "| R1 et R2 | 24 | 0 | 0,00 | 12 | 0,00 |" in texte
    # la relecture déléguée : le modèle rejeté une fois sur deux, le générateur toujours accepté
    deleguee = [c["deleguee"] == banque.ACCEPTE for c in cle.values()]
    accords = sum((c["chemin"] == "procedural") == d for c, d in zip(cle.values(), deleguee))
    assert f"| R1 et la relecture déléguée | 24 | — | — | {accords} |" in texte
    assert "<b>" not in texte and "Faux    b ! /b" in texte  # un commentaire ne casse pas le tableau
    # dans la synthèse de l'étape 7.1
    (tmp_path / "rejets").mkdir()
    (tmp_path / "banque").mkdir()
    synthese = evaluation.rapport(racine, tmp_path / "banque", tmp_path / "rejets", None, ici)
    assert "## 7. La relecture par des personnes extérieures au projet" in synthese
    assert "48 avis de relecteurs extérieurs (§7)." in synthese
