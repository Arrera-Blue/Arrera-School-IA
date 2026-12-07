"""Lot 3, étape 3.4 : la voix anglaise (generateur/moteur/lecture.py ; docs/Generateur-Procedural/lot-3-anglais.md
§8) — dans un exercice d'anglais du générateur, ce qui est entre guillemets et les propositions en anglais sont lus
par une voix anglaise de Piper, le reste par la voix française ; la page marque l'anglais (lang="en-GB") pour la voix
du navigateur et les lecteurs d'écran. Chaque générateur dit si ses propositions sont en anglais. Des fausses voix
servent aux tests ; un dernier test essaie les vraies, si elles sont installées (modeles/piper/)."""

import base64
import random
import re
import shutil

import pytest

from generateur import procedural
from generateur.moteur import config, generation, lecture, rendu
from generateur.procedural import tables
from generateur.procedural.anglais import dialogue, mots, nombres

VRAIE_VOIX, VRAIE_VOIX_ANGLAISE = lecture.voix, lecture.voix_anglaise  # conftest.py les remplace par « aucune voix »


def exercice_d_anglais(origine: str = "procedural") -> dict:
    """Deux questions du générateur : la première, propositions en français ; la seconde, en anglais."""
    return {
        "type": "qcm", "titre": "Les nombres et le temps en anglais", "matiere": "anglais", "niveau": "CE2",
        "notion": "les nombres et le temps en anglais",
        "questions": [
            {"enonce": "Que veut dire « Tuesday » ?", "propositions": ["mardi", "jeudi", "lundi", "samedi"],
             "index_correct": 0, "explication": "« Tuesday » veut dire mardi. Attention : « Thursday », c'est jeudi."},
            {"enonce": "Comment dit-on mardi en anglais ?", "propositions": ["Tuesday", "Thursday", "Monday", "Friday"],
             "index_correct": 0, "explication": "« Tuesday » veut dire mardi."},
        ],
        "meta": {"origine": origine, "generateur": "nombres",
                 "questions": [{"genre": "nombres.jour"}, {"genre": "nombres.jour", "propositions_en_anglais": True}]},
    }


@pytest.fixture
def deux_voix(tmp_path, monkeypatch):
    """Une voix française et une voix anglaise qui « prononcent » en recopiant ; les morceaux collés, recopiés aussi."""
    appels = {"fr": [], "en": []}

    def voix(langue):
        def synthetiser(texte):
            appels[langue].append(texte)
            return f"MP3:{texte}".encode()

        def son(texte):
            appels[langue].append(texte)
            return f"{langue.upper()}:{texte}", 22050

        return lecture.Voix(langue, synthetiser, son)

    francaise, anglaise = voix("fr"), voix("en")
    vrai_chemin = config.chemin
    monkeypatch.setattr(config, "chemin", lambda nom: tmp_path / "lecture" if nom == "lecture" else vrai_chemin(nom))
    monkeypatch.setattr(lecture, "voix", lambda: francaise)
    monkeypatch.setattr(lecture, "voix_anglaise", lambda: anglaise)
    monkeypatch.setattr(lecture, "_coller", lambda sons: ("MP3:" + " + ".join(s for s, _ in sons)).encode())
    return appels


def lu(audio: dict, cle: str) -> str:
    return base64.b64decode(audio["clips"][cle]).decode().removeprefix("MP3:")


# --- les morceaux d'un texte et leur langue -------------------------------------------------------------------

@pytest.mark.parametrize("texte, attendu", [
    ("Que veut dire « Tuesday » ?", [("fr", "Que veut dire"), ("en", "Tuesday")]),
    ("On te demande « How old are you? ». Que réponds-tu ?",
     [("fr", "On te demande"), ("en", "How old are you?"), ("fr", "Que réponds-tu ?")]),
    ("« shirt » veut dire chemise. Attention : « skirt », c'est jupe.",
     [("en", "shirt"), ("fr", "veut dire chemise. Attention :"), ("en", "skirt"), ("fr", "c'est jupe.")]),
    ("Comment dit-on mardi en anglais ?", [("fr", "Comment dit-on mardi en anglais ?")]),
    ("Il est 8 heures.", [("fr", "Il est 8 heures.")]),
])
def test_l_anglais_est_entre_guillemets(texte, attendu):
    assert lecture.parties(texte, guillemets=True) == attendu
    assert lecture.parties(texte) == [("fr", texte)]  # hors d'un exercice d'anglais du générateur : tout en français


def test_une_proposition_en_anglais_est_lue_toute_en_anglais():
    assert lecture.parties("It's eight o'clock.", tout_en_anglais=True) == [("en", "It's eight o'clock.")]


def test_seuls_les_exercices_d_anglais_du_generateur_marquent_l_anglais():
    assert lecture.anglais_entre_guillemets(exercice_d_anglais())
    assert not lecture.anglais_entre_guillemets(exercice_d_anglais(origine="modele"))  # le modèle seul : rien
    assert not lecture.anglais_entre_guillemets({**exercice_d_anglais(), "matiere": "francais"})
    assert lecture.propositions_en_anglais(exercice_d_anglais()) == [False, True]
    sans_meta = {k: v for k, v in exercice_d_anglais().items() if k != "meta"}
    assert lecture.propositions_en_anglais(sans_meta) == [False, False]


# --- chaque générateur dit si ses propositions sont en anglais ------------------------------------------------

def anglais_des_tables() -> set[str]:
    """Tout l'anglais que les générateurs proposent, lu dans les tables (et les nombres et les heures formés)."""
    mots_anglais = {nombres.en_lettres(n) for n in range(1, 101)}
    mots_anglais |= {f"It's {nombres.en_lettres(h)} o'clock." for h in range(1, 12)}
    mots_anglais |= {l["anglais"] for l in tables.charger("anglais", "calendrier").lignes}
    mots_anglais |= {l["anglais"] for t in mots.TABLES for l in tables.charger("anglais", t).lignes}
    mots_anglais |= {l["anglais"] for l in tables.charger("anglais", "formules").lignes}
    mots_anglais |= {l[c] for l in tables.charger("anglais", "questions").lignes for c in ("question", "reponse")}
    return mots_anglais


@pytest.mark.parametrize("module", [nombres, mots, dialogue], ids=lambda m: m.NOM)
def test_chaque_generateur_dit_si_ses_propositions_sont_en_anglais(module):
    anglais = anglais_des_tables()
    for genre in module.GENRES:
        rng, vus = random.Random(f"tests-anglais-voix-{genre.__name__}"), set()
        for _ in range(150):
            s = genre(rng, "CE2")
            propositions = {s.reponse, *s.distracteurs}
            assert propositions <= anglais if s.propositions_en_anglais else not propositions & anglais, s
            vus.add(s.propositions_en_anglais)
        assert vus == ({True, False} if genre.__name__ not in ("date", "reponses", "questions")
                       else {genre.__name__ != "date"}), genre.__name__


@pytest.fixture
def relues(tmp_path, monkeypatch):
    copie = tmp_path / "donnees"
    shutil.copytree(tables.DOSSIER, copie)
    monkeypatch.setattr(tables, "DOSSIER", copie)
    for matiere, nom in tables.lister():
        tables.relire(matiere, nom, "Essai")


def test_l_exercice_genere_garde_la_langue_de_chaque_question(relues, tmp_path, monkeypatch):
    vrai_chemin = config.chemin
    monkeypatch.setattr(config, "chemin", lambda nom: vrai_chemin(nom) if nom == "types" else tmp_path / nom)
    demande = {"type": "qcm", "matiere": "anglais", "niveau": "CE2", "notion": "les mots familiers en anglais",
               "nb_questions": 12}
    instance = generation.generer(demande, "qcm", "maquette", mode="procedural", graine=7)
    anglais = anglais_des_tables()
    drapeaux = lecture.propositions_en_anglais(instance)
    assert lecture.anglais_entre_guillemets(instance) and True in drapeaux and False in drapeaux
    for q, en_anglais in zip(instance["questions"], drapeaux):
        assert set(q["propositions"]) <= anglais if en_anglais else not set(q["propositions"]) & anglais


# --- la voix de la page ---------------------------------------------------------------------------------------

def test_l_anglais_est_lu_par_la_voix_anglaise(deux_voix):
    audio = lecture.pour_la_page(exercice_d_anglais())
    q1, q2 = audio["questions"]
    assert lu(audio, q1["titre"]) == "Question 1 sur 2."
    assert lu(audio, q1["enonce"]) == "FR:Que veut dire + EN:Tuesday."
    assert [lu(audio, k) for k in q1["propositions"]] == ["mardi", "jeudi", "lundi", "samedi"]
    assert lu(audio, q1["explication"]) == ("EN:Tuesday. + FR:veut dire mardi. Attention : + EN:Thursday. + "
                                            "FR:c'est jeudi.")
    assert lu(audio, q2["enonce"]) == "Comment dit-on mardi en anglais ?"
    assert [lu(audio, k) for k in q2["propositions"]] == ["EN:Tuesday.", "EN:Thursday.", "EN:Monday.", "EN:Friday."]
    assert lu(audio, audio["fixes"]["lettre_A"]) == "A :"
    assert "Tuesday" not in deux_voix["fr"] and "mardi" not in deux_voix["en"]


def test_le_francais_d_un_morceau_bilingue_est_rendu_prononcable(deux_voix):
    instance = exercice_d_anglais()
    instance["questions"][0]["enonce"] = "Que veut dire « forty » (3/4) ?"
    audio = lecture.pour_la_page(instance)
    assert lu(audio, audio["questions"][0]["enonce"]) == "FR:Que veut dire + EN:forty. + FR:(3 quarts) ?"  # une fraction par son nom (lot 5)


def test_hors_de_l_anglais_la_voix_anglaise_ne_sert_pas(deux_voix, monkeypatch):
    monkeypatch.setattr(lecture, "voix_anglaise", lambda: pytest.fail("la voix anglaise n'a pas à servir"))
    audio = lecture.pour_la_page(exercice_d_anglais(origine="modele"))  # le modèle seul : lu comme avant
    assert lu(audio, audio["questions"][0]["enonce"]) == "Que veut dire « Tuesday » ?"
    assert deux_voix["en"] == []


def test_sans_voix_anglaise_la_page_garde_la_voix_du_navigateur(deux_voix, monkeypatch):
    monkeypatch.setattr(lecture, "voix_anglaise", lambda: None)
    assert lecture.pour_la_page(exercice_d_anglais()) is None  # elle lira l'anglais avec une voix anglaise
    assert lecture.pour_la_page(exercice_d_anglais(origine="modele")) is not None
    assert lecture.morceau_base64("« Tuesday » veut dire mardi.", guillemets=True) is None


def test_l_explication_du_serveur_de_classe(deux_voix):
    son = lecture.morceau_base64("« Tuesday » veut dire mardi.", guillemets=True)
    assert base64.b64decode(son).decode() == "MP3:EN:Tuesday. + FR:veut dire mardi."
    assert base64.b64decode(lecture.morceau_base64("« Tuesday » veut dire mardi.")).decode() == (
        "MP3:« Tuesday » veut dire mardi.")


def test_un_morceau_bilingue_n_est_pas_refait(deux_voix):
    lecture.pour_la_page(exercice_d_anglais())
    avant = len(deux_voix["en"])
    lecture.pour_la_page(exercice_d_anglais())
    assert avant > 0 and len(deux_voix["en"]) == avant


# --- la page marque l'anglais (lang="en-GB") ------------------------------------------------------------------

def sans_balises(html: str) -> str:
    return re.sub(r"<[^>]+>", "", html)


def test_la_page_marque_l_anglais():
    html = rendu.rendre(exercice_d_anglais(), "qcm")
    assert 'data-anglais="guillemets"' in html
    assert 'Que veut dire « <span lang="en-GB">Tuesday</span> » ?' in html
    assert '<span class="texte" lang="en-GB">Thursday</span>' in html and '<span class="texte">jeudi</span>' in html
    assert ('« <span lang="en-GB">Tuesday</span> » veut dire mardi. Attention : « <span lang="en-GB">Thursday</span> »'
            in html)
    # le texte affiché ne change pas
    assert "Que veut dire « Tuesday » ?" in sans_balises(html)


def test_hors_de_l_anglais_rien_n_est_marque():
    html = rendu.rendre(exercice_d_anglais(origine="modele"), "qcm")
    assert '<span lang="en-GB">' not in html and 'class="texte" lang=' not in html
    assert 'data-anglais="guillemets"' not in html


def test_l_anglais_marque_reste_echappe():
    instance = exercice_d_anglais()
    instance["questions"][0]["enonce"] = "Que veut dire « <script>alert(1)</script> » ?"
    html = rendu.rendre(instance, "qcm")
    assert "<script>alert(1)</script>" not in html
    assert '« <span lang="en-GB">&lt;script&gt;alert(1)&lt;/script&gt;</span> »' in html


# --- les vraies voix, si elles sont installées ----------------------------------------------------------------

def test_les_vraies_voix(tmp_path, monkeypatch):
    reglage = config.charger().get("lecture") or {}
    francaise = config.RACINE / (reglage.get("voix") or "absente")
    anglaise = config.RACINE / ((reglage.get("anglais") or {}).get("voix") or "absente")
    if not (francaise.is_file() and anglaise.is_file()):
        pytest.skip("voix de Piper absentes (config.yaml, section lecture)")
    vrai_chemin = config.chemin
    monkeypatch.setattr(config, "chemin", lambda nom: tmp_path / "lecture" if nom == "lecture" else vrai_chemin(nom))
    monkeypatch.setattr(lecture, "voix", VRAIE_VOIX)
    monkeypatch.setattr(lecture, "voix_anglaise", VRAIE_VOIX_ANGLAISE)
    import io

    import soundfile
    duree = lambda mp3: soundfile.info(io.BytesIO(mp3)).duration  # noqa: E731
    seul = duree(lecture._lu("Que veut dire")[1])
    bilingue = duree(lecture._lu("Que veut dire « Tuesday » ?", guillemets=True)[1])
    assert bilingue > seul + lecture.PAUSE_S  # les deux voix, l'une après l'autre
    audio = lecture.pour_la_page(exercice_d_anglais())
    assert audio and len(audio["clips"]) > 10
