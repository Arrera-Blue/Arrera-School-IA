"""Lot 7, étape 7.5 : les sons fabriqués par le programme (moteur/sons.py), le générateur qui les fait écouter et
comparer (procedural/education_musicale/ecoute.py), N4 qui refait la réponse (validation/n4_sons.py), N3 qui refuse un
son annoncé et absent, la page qui les range (docs/Generateur-Procedural/lot-7-education-musicale.md §6.6). La page
elle-même est essayée dans Chrome : tests/navigateur/exercice.mjs."""

import base64
import io
import random
import re
import shutil
import sys
import wave

import numpy as np
import pytest

from generateur import procedural
from generateur.moteur import analyse, config, generation, registre, rendu, sons
from generateur.moteur.banque import relecture
from generateur.moteur.validation import n3_pedagogie as n3, n4_calcul, n4_sons
from generateur.moteur.validation.n2_schema import valider
from generateur.procedural import tables
from generateur.procedural.education_musicale import ecoute

ORDINAUX = ["le premier son", "le deuxième son", "le troisième son"]


def son(frequence=440, volume=0.7, duree=0.8, battements=1, ecart=0.0):
    return {"frequence": frequence, "volume": volume, "duree": duree, "battements": battements, "ecart": ecart}


def question(cible, sons_, bonne, propositions=ORDINAUX):
    return {"enonce": f"Écoute les trois sons. Lequel est le plus {cible} ?", "sons": sons_,
            "propositions": list(propositions), "index_correct": bonne, "explication": "Une explication assez longue."}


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


# --- les sons ----------------------------------------------------------------------------------------------

def test_un_son_a_la_duree_le_volume_et_la_hauteur_demandes():
    for s in (son(220), son(740, volume=0.2, duree=0.3), son(440, duree=0.1, battements=6, ecart=0.4)):
        onde = sons.onde(s)
        attendue = sons.SILENCE_AVANT_S + s["battements"] * s["duree"] + (s["battements"] - 1) * s["ecart"]
        assert abs(len(onde) / sons.ECHANTILLONNAGE - attendue) < 0.01
        assert np.abs(onde).max() <= 32000 * s["volume"] + 1
        # adouci : ni claquement au début ni à la fin du son
        debut = int(sons.SILENCE_AVANT_S * sons.ECHANTILLONNAGE)
        assert abs(int(onde[debut])) < 500 and abs(int(onde[-1])) < 500
        # la fréquence la plus présente est celle demandée (la fondamentale)
        spectre = np.abs(np.fft.rfft(onde[debut:].astype(float)))
        pic = np.fft.rfftfreq(len(onde) - debut, 1 / sons.ECHANTILLONNAGE)[spectre.argmax()]
        assert abs(pic - s["frequence"]) < 5


def test_un_son_plus_fort_est_plus_fort():
    efficace = lambda s: np.sqrt(np.mean(sons.onde(s).astype(float) ** 2))
    assert efficace(son(volume=0.1)) < efficace(son(volume=0.3)) < efficace(son(volume=0.9))


def test_en_mp3_comme_la_voix_ou_en_wav_sans_encodage(monkeypatch):
    type_, octets = sons.encoder(son())
    assert type_ == "audio/mpeg" and len(octets) < 6000
    monkeypatch.setitem(sys.modules, "soundfile", None)  # l'encodage MP3 absent
    type_, octets = sons.encoder(son())
    assert type_ == "audio/wav"
    with wave.open(io.BytesIO(octets)) as w:
        assert (w.getframerate(), w.getnchannels()) == (sons.ECHANTILLONNAGE, 1)
    assert sons.data_uri(son()).startswith("data:audio/wav;base64,")


def test_le_schema_borne_les_sons():
    schema = registre.charger("qcm").schema
    base = {"type": "qcm", "titre": "Essai", "matiere": "education-musicale", "niveau": "CP", "notion": "essai"}
    juste = question("aigu", [son(220), son(330), son(494)], 2)
    valider({**base, "questions": [juste] * 3}, schema)
    for mauvais in ([son(220), son(330)], [son(50), son(330), son(494)], [son(220), son(330), {**son(494), "volume": 2}],
                    [son(220), son(330), {**son(494), "bruit": 1}]):
        with pytest.raises(Exception, match="question 3"):
            valider({**base, "questions": [juste, juste, question("aigu", mauvais, 0)]}, schema)


def test_le_modele_ne_voit_jamais_les_sons():
    schema = registre.charger("qcm").schema
    assert "sons" in schema["properties"]["questions"]["items"]["properties"]
    assert "sons" not in generation.schema_de_sortie(schema, {"nb_questions": 5})["properties"]["questions"]["items"]["properties"]


# --- N4 : la réponse refaite à partir des sons --------------------------------------------------------------------

@pytest.mark.parametrize("cible, sons_, bonne", [
    ("aigu", [son(220), son(740), son(330)], 1), ("grave", [son(494), son(740), son(220)], 2),
    ("fort", [son(volume=0.9), son(volume=0.1), son(volume=0.3)], 0), ("doux", [son(volume=0.9), son(volume=0.1), son(volume=0.3)], 1),
    ("long", [son(duree=0.3), son(duree=0.8), son(duree=1.8)], 2), ("court", [son(duree=0.3), son(duree=0.8), son(duree=1.8)], 0),
    ("rapide", [son(duree=0.1, battements=6, ecart=e) for e in (0.4, 0.15, 0.9)], 1),
    ("lent", [son(duree=0.1, battements=6, ecart=e) for e in (0.4, 0.15, 0.9)], 2),
])
def test_n4_refait_la_reponse(cible, sons_, bonne):
    assert n4_sons.verifier_question(1, question(cible, sons_, bonne)).statut == "verifie"
    assert n4_sons.verifier_question(1, question(cible, sons_, (bonne + 1) % 3)).statut == "faux"


def test_n4_laisse_a_relire_ce_qu_il_ne_peut_pas_trancher():
    # deux sons trop proches pour une oreille d'enfant, des sons absents, une autre question
    assert n4_sons.verifier_question(1, question("aigu", [son(440), son(460), son(220)], 1)).statut == "a_relire"
    assert n4_sons.verifier_question(1, {**question("aigu", [son(220)] * 3, 0), "sons": None}).statut == "a_relire"
    assert n4_sons.verifier_question(1, {"enonce": "Un son aigu est un son…", "propositions": ["haut", "bas", "fort"],
                                         "index_correct": 0, "explication": "…"}).statut == "a_relire"


def test_n4_bloque_un_exercice_de_musique_faux_et_rien_d_autre_ne_change():
    instance = {"matiere": "education-musicale", "questions": [question("aigu", [son(220), son(740), son(330)], 0)]}
    with pytest.raises(Exception, match="deuxième son"):
        n4_calcul.valider(instance)
    assert n4_calcul.verifier({**instance, "matiere": "arts-plastiques"})[0].statut == "a_relire"


# --- N3 : un son annoncé, absent ----------------------------------------------------------------------------

@pytest.mark.parametrize("enonce, bloque", [
    ("Écoute ces deux sons. Lequel est le plus aigu ?", True),
    ("Écoute bien l'extrait : quel instrument entends-tu ?", True),
    ("Quel est le plus grave des sons suivants ?", True),
    ("Écoute la musique : est-elle rapide ou lente ?", True),
    ("Si on écoute un son aigu, on entend un son…", False),
    ("Un son grave est un son…", False),
])
def test_n3_refuse_un_son_annonce_qui_n_existe_pas(enonce, bloque):
    q = {"enonce": enonce, "propositions": ["haut", "bas", "fort"], "index_correct": 0, "explication": "…"}
    assert bool(n3.sons_absents(1, q)) == bloque
    assert not n3.sons_absents(1, {**q, "sons": [son(220), son(330), son(494)]})


# --- le générateur -------------------------------------------------------------------------------------------------

CAS = [(g, n) for g in ecoute.GENRES for n in ecoute.CLASSES_DU_GENRE[g.__name__]]


@pytest.mark.parametrize("genre, niveau", CAS, ids=lambda x: getattr(x, "__name__", x))
def test_chaque_question_est_juste_nette_et_dans_l_ordre(genre, niveau):
    rng = random.Random(3)
    for _ in range(80):
        s = procedural._appeler(genre, rng, niveau)
        q = procedural.question(s, s.enonce, rng)
        assert q["propositions"] == ORDINAUX and len(q["sons"]) == 3
        assert n4_sons.verifier_question(1, q).statut == "verifie"
        assert not [x for r in n3.REGLES_PAR_QUESTION for x in r(1, q)]


def test_le_tempo_commence_au_ce1():
    assert "CP" not in ecoute.CLASSES_DU_GENRE["tempo"]
    from generateur import programmes
    assert all(programmes.attendu(i).qcm for c in ecoute.ATTENDUS.values() for ids in c.values() for i in ids)


@pytest.mark.parametrize("phrase, titres", [
    ("écouter des sons aigus et graves, CP", ["aigu et grave"]),
    ("reconnaître à l'oreille un son fort ou doux, CP", ["fort et doux"]),
    ("écoute musicale : long et court, CE2", ["long et court"]),
    ("écouter le tempo : rapide ou lent, CE1", ["rapide et lent"]),
    ("écouter et comparer des sons, CE1", []),
    ("comparer deux sons, CP", []),
])
def test_l_aiguillage(relues, phrase, titres):
    requete = analyse.analyser(phrase).requete
    assert requete["matiere"] == "education-musicale" and procedural.aiguiller(requete) == "ecoute"
    assert procedural.selection(procedural.notions()["ecoute"], requete, requete["niveau"]).titres == titres


# l'écoute, seulement quand l'enseignant la demande (SUR_DEMANDE) : « le tempo » seul, en texte ; jamais les sons d'un
# mot, une histoire à écouter
@pytest.mark.parametrize("phrase", ["aigu et grave, CP", "le tempo, CE2", "écouter les sons dans les mots, CP",
                                    "le son ou, CP", "écouter une histoire, CP", "bien s'entendre en classe, CE1"])
def test_ce_qui_ne_part_pas_a_l_ecoute(relues, phrase):
    assert procedural.aiguiller(analyse.analyser(phrase).requete) != "ecoute"


@pytest.mark.parametrize("phrase, nombre", [("écouter des sons aigus et graves, CP", 8),
                                            ("écouter et comparer des sons, CE1", 12)])
def test_un_exercice_de_bout_en_bout_jusqu_a_la_page(relues, dossiers, phrase, nombre):
    demande = {**analyse.analyser(phrase).requete, "nb_questions": nombre}
    instance = generation.generer(demande, "qcm", "maquette", mode="procedural", graine=5)
    valider(instance, registre.charger("qcm").schema, meta_autorise=True)
    meta = instance["meta"]
    assert (meta["origine"], meta["generateur"]) == ("procedural", "ecoute") and meta["validation"]["n4"] == "verifie"
    # la bonne réponse à chaque place aussi souvent que possible
    places = [q["index_correct"] for q in instance["questions"]]
    assert max(map(places.count, range(3))) - min(map(places.count, range(3))) <= 1
    # la page : les sons de chaque question, rangés, dans l'ordre ; ni enregistrement, ni adresse externe
    html = rendu.rendre(instance, "qcm", voix=False)
    ranges = re.search(r'<script type="application/json" id="sons-ranges">(.*?)</script>', html, re.S)[1]
    uris = __import__("json").loads(ranges)
    assert len(uris) == nombre and all(len(u) == 3 and all(x.startswith("data:audio/") for x in u) for u in uris)
    assert base64.b64decode(uris[0][0].split(",", 1)[1]).startswith((b"ID3", b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"))
    assert html.count('class="son"') == 3 * nombre and html.count('data-ordre="fixe"') == nombre
    assert "<kbd>S</kbd>" in html
    # l'enseignant les écoute à la relecture
    assert all(len(q["sons"]) == 3 for q in relecture(instance)["questions"])


def test_une_page_sans_sons_n_en_range_aucun():
    html = rendu.rendre(registre.charger("qcm").exemple, "qcm", voix=False)
    assert 'id="sons-ranges"' not in html and 'class="son"' not in html and "<kbd>S</kbd>" not in html
