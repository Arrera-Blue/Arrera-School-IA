"""Lot 3, étape 3.5 : l'anglais à l'écoute, au CP et au CE1 (docs/Generateur-Procedural/lot-3-anglais.md §7) — « Écoute.
Que veut dire ce mot ? » : l'anglais entendu (`ecoute`), jamais écrit ; les propositions en français. Les générateurs
(la réponse retrouvée depuis le seul mot entendu, par un autre chemin), N3, la banque, la voix, la page."""

import base64
import io
import json
import random
import re
import shutil

import pytest

from generateur import procedural
from generateur.entrainement import jeu
from generateur.moteur import analyse, banque, config, generation, lecture, registre, rendu
from generateur.moteur.validation import ErreurValidation, n3_pedagogie
from generateur.moteur.validation.n2_schema import valider
from generateur.outils import relire
from generateur.procedural import tables
from generateur.procedural.anglais import dialogue, mots, nombres
from tests.test_anglais_dialogue import FORMULES
from tests.test_anglais_mots import VOCABULAIRE
from tests.test_anglais_nombres import DIX_A_DIX_NEUF, DIZAINES, JOURS, UNITES

VRAIE_VOIX, VRAIE_VOIX_ANGLAISE = lecture.voix, lecture.voix_anglaise  # conftest.py les remplace par « aucune voix »
TIRAGES = 200
# l'autre chemin : les nombres écrits sans la table
NOMBRES = dict(enumerate(UNITES + DIX_A_DIX_NEUF, start=1))
NOMBRES |= {20: "twenty", 30: "thirty", **{d * 10 + u: f"{DIZAINES[d - 2]}-{UNITES[u - 1]}"
                                           for d in (2, 3) for u in range(1, 10)}}
# les genres de chaque classe (§5, §7, §11.6)
GENRES = {"CP": {"nombre", "jour", "couleurs", "corps", "emotions", "famille", "animaux", "nourriture", "ecole",
                 "formules"}}
GENRES["CE1"] = GENRES["CP"] | {"meteo"}
ENONCES = {"nombre": "Écoute. Quel nombre entends-tu ?", "jour": "Écoute. Quel jour entends-tu ?",
           "formules": "Écoute. Que veut dire ce que tu entends ?"}


def sens(genre: str, classe: str) -> dict[str, str]:
    """Ce qu'on entend → ce que cela veut dire, pour ce genre."""
    if genre == "nombre":
        return {NOMBRES[n]: str(n) for n in range(1, {"CP": 10, "CE1": 31}[classe] + 1)}
    if genre == "jour":
        return JOURS
    if genre == "formules":
        return {en: fr for en, (fr, _, _) in FORMULES.items()}
    return VOCABULAIRE[genre]


def ecrit(texte: str, anglais: str) -> bool:
    return bool(re.search(rf"(?<!\w){re.escape(anglais.lower())}(?!\w)", texte.lower()))


def a_l_ecoute(*entendus: tuple[str, str, tuple[str, ...]]) -> dict:
    """Un exercice à l'écoute : (l'anglais, la réponse, les mauvaises réponses)."""
    return {
        "type": "qcm", "titre": "Les mots familiers en anglais", "matiere": "anglais", "niveau": "CP",
        "notion": "les mots familiers en anglais",
        "questions": [{"enonce": "Écoute. Que veut dire ce mot ?", "ecoute": en, "propositions": [fr, *faux],
                       "index_correct": 0, "explication": f"Le mot que tu as entendu veut dire {fr}."}
                      for en, fr, faux in entendus],
        "meta": {"id": "essai", "origine": "procedural", "generateur": "mots", "statut": "genere",
                 "questions": [{"genre": "mots.animaux", "habillage": "gabarit"} for _ in entendus]},
    }


CHIEN = ("dog", "chien", ("canard", "vache", "lapin"))
VACHE = ("cow", "vache", ("mouton", "chien", "poule"))
POISSON = ("fish", "poisson", ("cochon", "chien", "ours"))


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


# --- les générateurs -----------------------------------------------------------------------------------------

@pytest.mark.parametrize("classe", ["CP", "CE1"])
def test_les_genres_de_chaque_classe(classe):
    assert {g.__name__ for m in (nombres, mots, dialogue) for g in m.GENRES
            if classe in procedural.classes_du_genre(m, g)} == GENRES[classe]


@pytest.mark.parametrize("classe, genre", [(c, g) for c in GENRES for g in sorted(GENRES[c])])
def test_l_anglais_s_entend_et_ne_s_ecrit_jamais(classe, genre):
    module = next(m for m in (nombres, mots, dialogue) if hasattr(m, genre) and genre in {g.__name__ for g in m.GENRES})
    traduction, rng, vus = sens(genre, classe), random.Random(f"tests-ecoute-{classe}-{genre}"), set()
    for _ in range(TIRAGES):
        s = getattr(module, genre)(rng, classe)
        assert s.enonce == ENONCES.get(genre, "Écoute. Que veut dire ce mot ?")
        # la réponse, retrouvée depuis le seul mot entendu ; les mauvaises : le sens d'autres mots du même thème
        assert s.reponse == traduction[s.ecoute]
        assert len({s.reponse, *s.distracteurs}) == 4 and set(s.distracteurs) <= set(traduction.values()), s
        assert not s.propositions_en_anglais
        # rien d'anglais n'est écrit : ni le mot entendu, ni un autre (six s'écrit pareil : jamais demandé)
        for texte in (s.enonce, s.explication, s.reponse, *s.distracteurs):
            assert not ecrit(texte, s.ecoute) and "«" not in texte, s
        assert s.ecoute != "six" and s.reponse in s.explication
        q = procedural.question(s, s.enonce, rng)
        instance = {**a_l_ecoute(CHIEN), "questions": [q, {**a_l_ecoute(POISSON)["questions"][0], "ecoute": "autre"}]}
        assert [c.message for c in n3_pedagogie.verifier(instance) if c.bloquant] == [], s
        vus.add(s.ecoute)
    assert vus == set(traduction) - {"six"}  # tout ce qui est dans la table s'entend


def test_thirteen_et_thirty_au_ce1():
    rng = random.Random("tests-ecoute-thirteen")
    faux = {s.reponse: s.distracteurs[0] for s in (nombres.nombre(rng, "CE1") for _ in range(400))}
    assert faux["13"] == "30" and faux["30"] == "13"  # la confusion à l'oreille d'abord


def test_le_ce2_reste_a_l_ecrit():
    for module in (nombres, mots, dialogue):
        for genre in module.GENRES:
            rng = random.Random("tests-ecoute-ce2")
            assert all(genre(rng, "CE2").ecoute is None for _ in range(30)), genre.__name__


# --- l'aiguillage, et un exercice de bout en bout ---------------------------------------------------------------

@pytest.mark.parametrize("notion, classe, generateur", [
    ("les couleurs en anglais", "CP", "mots"), ("les animaux en anglais", "CE1", "mots"),
    ("la famille en anglais", "CP", "mots"), ("les nombres en anglais", "CP", "nombres"),
    ("les jours de la semaine en anglais", "CE1", "nombres"), ("saluer en anglais", "CP", "dialogue"),
    ("la météo en anglais", "CE1", "mots"),
    # ce que la classe n'a pas : au modèle
    ("la météo en anglais", "CP", None), ("les vêtements en anglais", "CE1", None), ("les mois en anglais", "CE1", None),
    ("l'heure en anglais", "CP", None), ("les questions ritualisées en anglais", "CE1", None),
    ("les comptines en anglais", "CP", None)])
def test_l_aiguillage(relues, notion, classe, generateur):
    assert procedural.aiguiller({"notion": notion, "matiere": "anglais", "niveau": classe}) == generateur


@pytest.mark.parametrize("attendu, generateur", [
    ("anglais.cp.mots-familiers.01", "nombres"), ("anglais.cp.mots-familiers.08", "mots"),
    ("anglais.cp.conversation.02", "dialogue"), ("anglais.ce1.suivre-histoire.04", "nombres"),
    ("anglais.ce1.mots-familiers.02", "mots"), ("anglais.ce1.conversation.06", "dialogue"),
    ("anglais.cp.mots-familiers.04", None)])  # les pronoms interrogatifs
def test_l_objectif_mene_au_generateur(relues, attendu, generateur):
    demande = {"attendu": attendu, "matiere": "anglais", "niveau": attendu.split(".")[1].upper()}
    assert procedural.aiguiller(demande) == generateur


@pytest.mark.parametrize("phrase, generateur", [
    ("les couleurs en anglais pour des CP", "mots"), ("les nombres en anglais pour des CE1", "nombres"),
    ("saluer et remercier en anglais au CP", "dialogue")])
def test_de_la_phrase_de_l_enseignant_a_l_exercice(relues, dossiers, phrase, generateur):
    requete = {**analyse.analyser(phrase).requete, "nb_questions": 5}
    instance = generation.generer(requete, "qcm", "maquette", mode="auto", graine=11)
    valider(instance, registre.charger("qcm").schema, meta_autorise=True)
    assert (instance["meta"]["origine"], instance["meta"]["generateur"]) == ("procedural", generateur)
    assert len({q["ecoute"] for q in instance["questions"]}) == 5  # le même énoncé, cinq mots différents
    assert len({q["enonce"] for q in instance["questions"]}) <= 2


def test_trop_de_questions_a_l_ecoute_ne_part_pas_au_modele(relues, dossiers):
    """7 jours : 7 questions au plus ; le modèle écrirait l'anglais, que le CP ne lit pas."""
    demande = {"type": "qcm", "matiere": "anglais", "niveau": "CP", "notion": "les jours de la semaine en anglais"}
    with pytest.raises(procedural.PasAssezDeQuestions, match=r"demander moins de questions \(7 trouvées sur 10\)"):
        generation.generer({**demande, "nb_questions": 10}, "qcm", "maquette", mode="auto", graine=1)
    assert len(generation.generer({**demande, "nb_questions": 7}, "qcm", "maquette", mode="auto", graine=1)["questions"]) == 7


def test_une_question_regeneree_fait_entendre_un_autre_mot(relues, dossiers):
    demande = {"type": "qcm", "matiere": "anglais", "niveau": "CP", "notion": "les animaux en anglais", "nb_questions": 5}
    instance = generation.generer(demande, "qcm", "maquette", mode="auto", graine=2)
    nouvelle = generation.regenerer_question(instance, 3)
    assert nouvelle["questions"][2]["ecoute"] not in {q["ecoute"] for q in instance["questions"]}


# --- le format, N3, la banque ----------------------------------------------------------------------------------

def test_le_modele_ne_voit_jamais_le_champ():
    schema = registre.charger("qcm").schema
    assert "ecoute" in schema["properties"]["questions"]["items"]["properties"]
    assert "ecoute" not in json.dumps(generation.schema_de_sortie(schema, {"niveau": "CP"}))
    assert "ecoute" in generation.schema_de_sortie(schema, {}, ecoute=True)["properties"]["questions"]["items"]["properties"]
    messages = generation.construire_messages(registre.charger("qcm"), {"notion": "les couleurs en anglais", "niveau": "CP"})
    assert "ecoute" not in json.dumps(messages, ensure_ascii=False)


def bloquants(instance: dict) -> list[str]:
    return [c.message for c in n3_pedagogie.verifier(instance) if c.bloquant]


def test_n3_compare_le_mot_entendu_pas_le_seul_enonce():
    assert bloquants(a_l_ecoute(CHIEN, VACHE, POISSON)) == []
    assert bloquants(a_l_ecoute(CHIEN, VACHE, CHIEN)) == ["question 3 : même énoncé que la question 1"]


@pytest.mark.parametrize("champ, valeur", [
    ("enonce", "Écoute. Que veut dire « dog » ?"), ("explication", "Le mot « Dog » veut dire chien."),
    ("propositions", ["chien", "dog", "vache"])])
def test_n3_refuse_l_anglais_ecrit(champ, valeur):
    instance = a_l_ecoute(CHIEN, VACHE, POISSON)
    instance["questions"][0][champ] = valeur
    assert any("s'entend, il ne se lit pas" in m for m in bloquants(instance))


def test_n3_veut_un_enonce_qui_dit_d_ecouter():
    instance = a_l_ecoute(CHIEN, VACHE, POISSON)
    instance["questions"][1]["enonce"] = "Que veut dire ce mot ?"
    assert any("ne dit pas d'écouter" in m for m in bloquants(instance))


def test_n3_lit_aussi_ce_qui_s_entend():
    assert any("lien web" in m for m in bloquants(a_l_ecoute(("www.exemple.fr", "chien", CHIEN[2]), VACHE, POISSON)))


def test_la_banque_garde_le_mot_a_ecouter(dossiers):
    instance = a_l_ecoute(CHIEN, VACHE, POISSON)
    banque.ecrire(instance)
    assert banque.correspond(instance, "dog") and not banque.correspond(instance, "horse")
    question = {**{k: v for k, v in instance["questions"][0].items() if k != "ecoute"},
                "propositions": ["chien", "canard", "vache", "souris"]}  # le formulaire n'envoie pas « ecoute »
    assert banque.modifier_question("essai", 1, question)["questions"][0]["ecoute"] == "dog"
    with pytest.raises(ErreurValidation):  # l'enseignant ne peut pas écrire l'anglais à la main sans être prévenu
        banque.modifier_question("essai", 1, {**question, "explication": "« dog » veut dire chien."})


def test_l_outil_de_relecture_montre_ce_qui_s_entend():
    assert "À écouter : « dog »" in relire.presenter(a_l_ecoute(CHIEN, VACHE, POISSON))


def test_le_jeu_d_entrainement_n_en_prend_pas():
    assert "à l'écoute" in jeu._ecarter(a_l_ecoute(CHIEN, VACHE, POISSON), [])


# --- la voix et la page ------------------------------------------------------------------------------------------

@pytest.fixture
def deux_voix(tmp_path, monkeypatch):
    def voix(langue):
        return lecture.Voix(langue, lambda texte: f"MP3:{texte}".encode(), lambda texte: (f"{langue.upper()}:{texte}", 22050))
    francaise, anglaise = voix("fr"), voix("en")
    vrai_chemin = config.chemin
    monkeypatch.setattr(config, "chemin", lambda nom: tmp_path / "lecture" if nom == "lecture" else vrai_chemin(nom))
    monkeypatch.setattr(lecture, "voix", lambda: francaise)
    monkeypatch.setattr(lecture, "voix_anglaise", lambda: anglaise)
    monkeypatch.setattr(lecture, "_coller", lambda sons: ("MP3:" + " + ".join(s for s, _ in sons)).encode())


def test_le_mot_est_un_morceau_de_la_voix_anglaise(deux_voix, monkeypatch):
    audio = lecture.pour_la_page(a_l_ecoute(CHIEN, VACHE))
    dit = lambda cle: base64.b64decode(audio["clips"][cle]).decode().removeprefix("MP3:")  # noqa: E731
    assert [dit(q["ecoute"]) for q in audio["questions"]] == ["EN:dog.", "EN:cow."]  # un point : la fin n'est pas coupée
    assert [dit(k) for k in audio["questions"][0]["propositions"]] == ["chien", "canard", "vache", "lapin"]
    assert "ecoute" not in lecture.pour_la_page({**a_l_ecoute(CHIEN), "questions": [
        {k: v for k, v in a_l_ecoute(CHIEN)["questions"][0].items() if k != "ecoute"}]})["questions"][0]
    # en mode classe (sans les explications), le mot reste dans la page : il faut bien l'entendre
    assert "ecoute" in lecture.pour_la_page(a_l_ecoute(CHIEN), explications=False)["questions"][0]
    monkeypatch.setattr(lecture, "voix_anglaise", lambda: None)
    assert lecture.pour_la_page(a_l_ecoute(CHIEN)) is None  # la voix française ne dit jamais l'anglais


@pytest.mark.parametrize("mode", ["fichier", "classe"])
def test_la_page_fait_entendre_le_mot_sans_l_afficher(mode):
    html = rendu.rendre(a_l_ecoute(CHIEN, VACHE, POISSON), "qcm", mode=mode)
    assert len(re.findall(r'<button type="button" class="entendre" data-ecoute="\w+"', html)) == 3
    affiche = re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", html, flags=re.S)
    assert "Écouter l'anglais" in affiche and "chien" in affiche
    assert not any(ecrit(affiche, en) for en in ("dog", "cow", "fish"))
    assert "écouter encore l'anglais" in affiche  # la touche E, dans la carte de touches


def test_les_autres_pages_n_ont_pas_le_bouton():
    html = rendu.rendre(registre.charger("qcm").exemple, "qcm")
    assert 'class="entendre"' not in html and "écouter encore l'anglais" not in html


def test_le_mot_a_ecouter_reste_echappe():
    html = rendu.rendre(a_l_ecoute(('"><script>alert(1)</script>', "chien", CHIEN[2])), "qcm")
    assert "<script>alert(1)" not in html


# --- les vraies voix, si elles sont installées ----------------------------------------------------------------------

def test_le_vrai_son_commence_par_un_silence_et_n_est_pas_coupe(tmp_path, monkeypatch):
    """« eye » et « egg » démarraient d'un coup et leur fin était coupée (mesuré à l'étape 3.5)."""
    reglage = config.charger().get("lecture") or {}
    voix = (reglage.get("voix"), (reglage.get("anglais") or {}).get("voix"))
    if not all((config.RACINE / (v or "absente")).is_file() for v in voix):
        pytest.skip("voix de Piper absentes (config.yaml, section lecture)")
    import numpy as np
    import soundfile
    vrai_chemin = config.chemin
    monkeypatch.setattr(config, "chemin", lambda nom: tmp_path / "lecture" if nom == "lecture" else vrai_chemin(nom))
    monkeypatch.setattr(lecture, "voix", VRAIE_VOIX)
    monkeypatch.setattr(lecture, "voix_anglaise", VRAIE_VOIX_ANGLAISE)
    for mot in ("eye", "egg", "eight"):
        son, frequence = soundfile.read(io.BytesIO(lecture._lu(mot, tout_en_anglais=True)[1]))
        debut, fin = son[:int(0.1 * frequence)], son[-int(0.02 * frequence):]
        assert np.abs(debut).max() < 0.05 * np.abs(son).max(), mot
        assert np.abs(fin).max() < 0.15 * np.abs(son).max(), mot
