"""La voix des exercices (generateur/moteur/lecture.py) : Piper sur le PC enseignant, MP3 rangés dans la page (E5).
Une fausse voix sert aux tests ; un dernier test essaie la vraie, si elle est installée (modeles/piper/)."""

import base64
import json
import re
import shutil
import subprocess

import pytest

from generateur.moteur import config, lecture, registre, rendu

VRAIE_VOIX = lecture.voix  # conftest.py la remplace par « aucune voix » pour tous les autres tests
SIWIS = config.RACINE / "modeles/piper/fr_FR-siwis-medium.onnx"


@pytest.fixture
def fausse_voix(tmp_path, monkeypatch):
    """Une voix qui « prononce » le texte en le recopiant, et compte ses appels ; le cache dans tmp_path."""
    appels = []

    def synthetiser(texte):
        appels.append(texte)
        return f"MP3:{texte}".encode()

    vrai_chemin = config.chemin
    monkeypatch.setattr(config, "chemin", lambda nom: tmp_path / "lecture" if nom == "lecture" else vrai_chemin(nom))
    monkeypatch.setattr(lecture, "voix", lambda: lecture.Voix("essai", synthetiser))
    return appels


def exercice(**champs) -> dict:
    instance = json.loads(json.dumps(registre.charger("qcm").exemple))
    instance.update(champs)
    return instance


def lu(audio: dict, cle: str) -> str:
    return base64.b64decode(audio["clips"][cle]).decode().removeprefix("MP3:")


@pytest.mark.parametrize("ecrit, dit", [
    # une fraction collée se dit par son nom (lot 5) ; une division espacée, « sur »
    ("Quelle fraction est égale à 3/4 ?", "Quelle fraction est égale à 3 quarts ?"),
    ("3 / 4 de 120", "3 sur 4 de 120"),
    ("5² = 25", "5 au carré égale 25"),
    ("2³", "2 au cube"),
    ("6 × 7", "6 fois 7"),
    ("18 ÷ 2 = 9", "18 divisé par 2 égale 9"),
    ("le 14/07, et/ou", "le 14 sur 07, et/ou"),  # une date est lue comme une fraction : limite connue
    # étape 1.5 du lot 1 : une terminaison s'épelle (« -ent » ferait « an », et Piper n'en tirait aucun son)
    ("-ent", "e, n, t"),
    ("au présent, avec « nous », les verbes en -er se terminent par -ons : nous chantons.",
     "au présent, avec « nous », les verbes en e, r se terminent par o, n, s : nous chantons."),
    ("Règle : -al → -aux. Donc cheval → chevaux.", "Règle : a, l devient a, u, x. Donc cheval devient chevaux."),
    ("in-", "in"), ("dé-", "dé"),  # un préfixe : sans son tiret
    ("c'est-à-dire", "c'est-à-dire"), ("peut-être", "peut-être"), ("5 - 3 = 2", "5 moins 3 égale 2"), ("-4", "-4"),
    # l'histoire (lot 2, étape 2.1)
    ("52 av. J.-C.", "52 avant Jésus-Christ"),
    ("27 av. J.-C. – 14 après J.-C.", "27 avant Jésus-Christ – 14 après Jésus-Christ"),
    ("vers 10000 / 9000 av. J.-C.", "vers 10000 ou 9000 avant Jésus-Christ"),
    ("XIVe-XVe siècles", "quatorzième et quinzième siècles"),
    ("du Ier siècle avant J.-C. au IIe siècle", "du premier siècle avant Jésus-Christ au deuxième siècle"),
    ("En l'an 476, la Xe fois", "En l'an 476, la dixième fois"),
    # les sciences (lot 2, étape 2.3) : les milliers, sans leur espace (« 3000 » se dit « trois mille »)
    ("Combien de grammes font 3\u202f000 grammes ?", "Combien de grammes font 3000 grammes ?"),
    ("12 345 678 et 2\u00a0050", "12345678 et 2050"), ("de 1 à 3 et 200", "de 1 à 3 et 200"),
    ("vers 10 000 / 9 000 av. J.-C.", "vers 10000 ou 9000 avant Jésus-Christ"),
    # les maths du cycle 2 (lot 5, étape 5.0) : les fractions par leur nom, les signes, les heures, les euros, les unités
    ("1/2 + 1/4", "1 demi plus 1 quart"), ("3/4 - 1/4", "3 quarts moins 1 quart"), ("2/3", "2 tiers"),
    ("7/12", "7 douzièmes"), ("12/18", "12 sur 18"), ("3/100", "3 centièmes"), ("12 / 4 = 3", "12 sur 4 égale 3"),
    ("Calcule 47 + 8.", "Calcule 47 plus 8."), ("5 − 3", "5 moins 3"), ("8 + ? = 12", "8 plus ? égale 12"),
    ("Complète : 5 + … = 13.", "Complète : 5 plus combien égale 13."),
    ("Complète : 4 × … = 12.", "Complète : 4 fois combien égale 12."),
    ("49 < 53", "49 est plus petit que 53"), ("53 > 49", "53 est plus grand que 49"),
    ("1/3 > 1/6", "1 tiers est plus grand que 1 sixième"), ("a < b", "a < b"),  # entre deux nombres seulement
    ("8 h 30", "8 heures 30"), ("14 h 15 min", "14 heures 15 minutes"), ("1 h", "1 heure"), ("45 min", "45 minutes"),
    ("Il est 9 h. Dans 2 heures ?", "Il est 9 heures. Dans 2 heures ?"),
    ("3,50 €", "3 euros 50"), ("0,50 €", "50 centimes"), ("1 €", "1 euro"), ("1,20 €", "1 euro 20"), ("15 €", "15 euros"),
    ("1 m = 100 cm", "1 mètre égale 100 centimètres"), ("2 kg", "2 kilogrammes"), ("1 kg = 1 000 g", "1 kilogramme égale 1000 grammes"),
    ("1 L = 10 dL = 100 cL", "1 litre égale 10 décilitres égale 100 centilitres"), ("0,5 L", "0,5 litre"), ("3 km", "3 kilomètres"),
    ("la ferme, 2 heures", "la ferme, 2 heures"), ("Mardi : 1 mètre", "Mardi : 1 mètre"),
])
def test_les_maths_sont_dites_en_mots(ecrit, dit):
    assert lecture.prononcable(ecrit) == dit


def test_un_morceau_par_texte_dans_l_ordre_d_origine(fausse_voix):
    instance = exercice()
    audio = lecture.pour_la_page(instance)
    n = len(instance["questions"])
    assert len(audio["questions"]) == n
    for i, (q, voix) in enumerate(zip(instance["questions"], audio["questions"]), start=1):
        assert lu(audio, voix["titre"]) == f"Question {i} sur {n}."
        assert lu(audio, voix["enonce"]) == lecture.prononcable(q["enonce"])
        # dans l'ordre du JSON : la page les remet dans l'ordre affiché (mélangé)
        assert [lu(audio, c) for c in voix["propositions"]] == [lecture.prononcable(p) for p in q["propositions"]]
        assert lu(audio, voix["explication"]) == lecture.prononcable(q["explication"])
    assert lu(audio, audio["fixes"]["choisie_B"]) == "Ta réponse : B."
    assert lu(audio, audio["fixes"]["bonne_D"]) == "La bonne réponse est D."
    assert lu(audio, audio["fixes"]["lettre_A"]) == "A :"


def test_un_texte_repete_n_est_range_qu_une_fois(fausse_voix):
    instance = exercice()
    for q in instance["questions"]:
        q["propositions"][0] = "Aucune de ces réponses"
    audio = lecture.pour_la_page(instance)
    cles = {voix["propositions"][0] for voix in audio["questions"]}
    assert len(cles) == 1 and fausse_voix.count("Aucune de ces réponses") == 1
    assert len(audio["clips"]) == len(set(fausse_voix))


def test_seules_les_lettres_utiles(fausse_voix):
    instance = exercice()
    for q in instance["questions"]:
        q["propositions"] = q["propositions"][:3]
        q["index_correct"] = min(q["index_correct"], 2)
    fixes = lecture.pour_la_page(instance)["fixes"]
    assert "lettre_C" in fixes and "lettre_D" not in fixes and "bonne_D" not in fixes


def test_une_voix_deja_faite_n_est_pas_refaite(fausse_voix, tmp_path):
    premiere = lecture.pour_la_page(exercice())
    appels = len(fausse_voix)
    assert len(list((tmp_path / "lecture").glob("*.mp3"))) == appels
    assert not list((tmp_path / "lecture").glob(".*.tmp"))  # écriture atomique
    seconde = lecture.pour_la_page(exercice())
    assert len(fausse_voix) == appels and seconde == premiere


def test_une_voix_en_panne_ne_fait_pas_echouer_le_rendu(monkeypatch, tmp_path, capsys):
    def en_panne(texte):
        raise RuntimeError("onnxruntime")

    vrai_chemin = config.chemin
    monkeypatch.setattr(config, "chemin", lambda nom: tmp_path / nom if nom == "lecture" else vrai_chemin(nom))
    monkeypatch.setattr(lecture, "voix", lambda: lecture.Voix("panne", en_panne))
    assert lecture.pour_la_page(exercice()) is None
    assert "synthèse impossible (RuntimeError : onnxruntime) ; la page utilisera la voix du navigateur" in capsys.readouterr().err
    html = rendu.rendre(exercice(), "qcm")
    assert 'id="voix-rangee"' not in html and "Le théorème de Pythagore" in html


def test_la_page_range_la_voix_sans_qu_un_texte_puisse_en_sortir(fausse_voix):
    piege = "</script><script>alert(1)</script>"
    instance = exercice()
    instance["questions"][0]["enonce"] = f"Qui a écrit {piege} ?"
    html = rendu.rendre(instance, "qcm")
    bloc = re.search(r'<script type="application/json" id="voix-rangee">(.*?)</script>', html, re.S).group(1)
    audio = json.loads(bloc)
    assert lu(audio, audio["questions"][0]["enonce"]) == f"Qui a écrit {piege} ?"
    assert "<script>alert(1)" not in html


def test_sans_voix_demandee_rien_n_est_range(fausse_voix):
    assert 'id="voix-rangee"' not in rendu.rendre(exercice(), "qcm", voix=False) and not fausse_voix


@pytest.mark.parametrize("reglage, message", [
    ({}, None),
    ({"voix": ""}, None),
    ({"voix": "modeles/piper/absente.onnx"}, "voix introuvable (modeles/piper/absente.onnx)"),
])
def test_sans_voix_utilisable_la_page_garde_la_voix_du_navigateur(monkeypatch, capsys, reglage, message):
    monkeypatch.setattr(config, "charger", lambda: {"lecture": reglage})
    VRAIE_VOIX.cache_clear()
    try:
        assert VRAIE_VOIX() is None
    finally:
        VRAIE_VOIX.cache_clear()
    erreur = capsys.readouterr().err
    assert (message in erreur) if message else not erreur


@pytest.mark.skipif(not SIWIS.exists(), reason="voix siwis absente de modeles/piper/")
def test_la_vraie_voix(monkeypatch, tmp_path, capsys):
    pytest.importorskip("piper")
    for reglage, attendu in (({"voix": str(SIWIS.relative_to(config.RACINE)), "lenteur": 1.1}, True),
                             ({"voix": str(SIWIS.relative_to(config.RACINE)), "locuteur": "pierre"}, False)):
        monkeypatch.setattr(config, "charger", lambda: {"lecture": reglage})
        VRAIE_VOIX.cache_clear()
        try:
            voix = VRAIE_VOIX()
        finally:
            VRAIE_VOIX.cache_clear()
        if not attendu:  # siwis n'a qu'un locuteur
            assert voix is None and "locuteur « pierre » absent de la voix" in capsys.readouterr().err
            continue
        son = voix.synthetiser("Bonjour.")
        assert son[:3] == b"ID3" or son[0] == 0xFF  # un fichier MP3
        assert 2_000 < len(son) < 20_000


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js absent")
def test_la_voix_du_navigateur_dit_la_meme_chose():
    """Le gabarit a sa propre `prononcable` (la voix du navigateur, quand Piper manque) : mêmes règles que lecture.py,
    vérifiées en l'exécutant (lot 2 : les dates de l'histoire)."""
    html = (config.RACINE / "generateur/types/qcm/gabarit.html").read_text(encoding="utf-8")
    code = html[html.index('    var LETTRE = "a-zàâçéèêëîïôûùüœ";'):html.index("function choisieEtBonne")]
    cas = ["52 av. J.-C.", "27 av. J.-C. – 14 après J.-C.", "vers 10000 / 9000 av. J.-C.", "XIVe-XVe siècles",
           "du Ier siècle avant J.-C. au IIe siècle", "3/4 de 120", "5² = 25", "-al → -aux", "in-", "c'est-à-dire",
           "3\u202f000 grammes", "12 345 678 et 2\u00a0050", "de 1 à 3 et 200",
           # les maths du cycle 2 (lot 5)
           "1/2 + 1/4", "3/4 - 1/4", "7/12", "12/18", "12 / 4 = 3", "Calcule 47 + 8.", "5 − 3", "49 < 53", "53 > 49",
           "14 h 15 min", "8 h 30", "1 h", "45 min", "3,50 €", "0,50 €", "1 €", "15 €", "1 m = 100 cm", "1 kg = 1 000 g",
           "0,5 L", "5 - 3 = 2", "-4", "c'est-à-dire", "1/3 > 1/6", "8 + ? = 12", "a < b", "Complète : 5 + … = 13."]
    script = code + f"\nconsole.log(JSON.stringify({json.dumps(cas, ensure_ascii=False)}.map(prononcable)));"
    sortie = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True).stdout
    assert [t.strip() for t in json.loads(sortie)] == [lecture.prononcable(c) for c in cas]
