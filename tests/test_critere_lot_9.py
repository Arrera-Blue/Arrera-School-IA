"""Le critère de fin du lot 9 (docs/Generateur-Procedural/lot-9-francais-cm1-cm2.md §6.7) : les 20 demandes réelles
(scripts/essais/criteres/lot-9-francais-cm1-cm2.json : 10 au CM1, 10 au CM2, deux par générateur et par classe) vont au
bon générateur et à la bonne notion, par le chemin de l'interface (l'analyse par les règles, l'objectif proposé gardé),
chacune avec ses questions et sans avertissement ; les 6 demandes du vocabulaire ouvert, de la lecture, de l'écriture,
des homophones, du discours rapporté et du dictionnaire partent au modèle (décision 7) ; et ce que le premier passage a
trouvé ne revient pas : « le sujet et le verbe conjugué » pris par les accords (l'objectif deviné : « accorder sujet et
verbe »), la bonne réponse toujours à la même place (un hasard du mélange), « le vocabulaire des émotions » pris par le
générateur du vocabulaire."""

import json
import random
import shutil
from pathlib import Path

import pytest

from generateur import procedural
from generateur.moteur import analyse, config, generation
from generateur.procedural import tables

DEMANDES = json.loads((Path(__file__).parents[1] / "scripts/essais/criteres/lot-9-francais-cm1-cm2.json").read_text(encoding="utf-8"))
# le générateur et les notions précises de chaque demande, dans l'ordre du fichier
ATTENDU = [("conjugaison", ["les verbes du 2e groupe", "le passé composé"]), ("conjugaison", ["l'imparfait", "le futur"]),
           ("accords", ["les déterminants possessifs et démonstratifs"]), ("accords", ["le participe passé avec être"]),
           ("phrase", ["la nature des mots"]), ("phrase", ["la forme négative"]),
           ("fonctions", ["les compléments d'objet"]), ("fonctions", ["le verbe conjugué", "le sujet"]),
           ("vocabulaire", ["les synonymes et les contraires"]), ("vocabulaire", ["l'orthographe des mots fréquents"]),
           ("conjugaison", ["le passé simple"]), ("conjugaison", ["le plus-que-parfait"]),
           ("accords", ["le participe passé avec avoir"]), ("accords", ["l'attribut du sujet"]),
           ("phrase", ["les conjonctions de subordination", "les prépositions"]), ("phrase", ["les pronoms compléments"]),
           ("fonctions", ["les compléments circonstanciels"]), ("fonctions", ["la phrase complexe"]),
           ("vocabulaire", ["la polysémie"]), ("vocabulaire", ["les suffixes"])]
AU_MODELE = ["un texte à lire avec des questions de compréhension, CM1", "écrire la suite d'un récit, CM1",
             "les homophones a/à et et/est, CM2", "le discours rapporté, CM2", "utiliser le dictionnaire, CM2",
             "le vocabulaire des émotions, CM2"]


@pytest.fixture(autouse=True)
def relues(tmp_path, monkeypatch):
    """Les tables tenues pour relues, sur une copie : le critère juge le générateur, pas l'état de la relecture."""
    copie = tmp_path / "donnees"
    shutil.copytree(tables.DOSSIER, copie)
    monkeypatch.setattr(tables, "DOSSIER", copie)
    for matiere, nom in tables.lister():
        tables.relire(matiere, nom, "Essai")


@pytest.fixture
def dossiers(tmp_path, monkeypatch):
    vrai_chemin = config.chemin
    monkeypatch.setattr(config, "chemin", lambda nom: vrai_chemin(nom) if nom == "types" else tmp_path / nom)


def suivre(phrase: str) -> tuple[str | None, list[str]]:
    requete = analyse.analyser(phrase).requete
    generateur = procedural.aiguiller(requete)
    if generateur is None:
        return None, []
    return generateur, procedural.selection(procedural.notions()[generateur], requete, requete["niveau"]).titres


def test_les_classes_et_les_generateurs_des_demandes():
    classes = [analyse.analyser(d["phrase"]).requete["niveau"] for d in DEMANDES]
    assert classes == ["CM1"] * 10 + ["CM2"] * 10
    for classe in (ATTENDU[:10], ATTENDU[10:]):
        generateurs = [g for g, _ in classe]
        assert {g: generateurs.count(g) for g in set(generateurs)} == dict.fromkeys(
            ("conjugaison", "accords", "phrase", "fonctions", "vocabulaire"), 2)


@pytest.mark.parametrize("demande, attendu", list(zip(DEMANDES, ATTENDU)), ids=[d["phrase"] for d in DEMANDES])
def test_chaque_demande_donne_son_exercice(dossiers, demande, attendu):
    assert suivre(demande["phrase"]) == attendu
    requete = analyse.analyser(demande["phrase"]).requete
    assert requete["matiere"] == "francais"
    exercice = generation.generer({"type": "qcm", **requete}, "qcm", "maquette", mode="auto", graine=demande["graine"])
    meta = exercice["meta"]
    assert meta["origine"] == "procedural" and meta["avertissements"] == []
    assert len(exercice["questions"]) == requete["nb_questions"]
    assert not any("retiree" in q for q in meta["questions"])
    assert all(a.startswith(f"francais.{requete['niveau'].lower()}.") for a in meta["programme"]["attendus"])


@pytest.mark.parametrize("phrase", AU_MODELE)
def test_ce_qui_part_au_modele(phrase):
    assert procedural.aiguiller(analyse.analyser(phrase).requete) is None


# --- ce que le premier passage a trouvé -------------------------------------------------------------------------

def test_un_objectif_devine_qui_ne_garde_aucune_notion_nommee_est_ecarte(dossiers):
    """« le sujet et le verbe conjugué » : l'objectif deviné (accorder sujet et verbe) n'est travaillé que par la
    conjugaison, que la demande exclut ; les fonctions font le sujet et le verbe conjugué, et l'exercice est rattaché à ce
    qu'elles travaillent. Un objectif qu'aucun générateur ne travaille reste (la devise de la République, pour en juger)."""
    requete = analyse.analyser("le sujet et le verbe conjugué, CM1").requete
    assert requete["attendu"] == "francais.cm1.accord-sujet-verbe.04"
    choix = procedural.selection(procedural.notions()["fonctions"], requete, "CM1")
    assert choix.sans_attendu and {g.__name__ for g in choix.genres} == {"sujet", "verbe"}
    exercice = generation.generer({"type": "qcm", **requete}, "qcm", "maquette", mode="auto", graine=9008)
    assert "francais.cm1.accord-sujet-verbe.04" not in exercice["meta"]["programme"]["attendus"]
    # avec le mot « accord », l'accord reste aux accords
    assert suivre("l'accord du sujet et du verbe, CM1") == ("accords", ["l'accord du sujet et du verbe"])
    assert not procedural.objectif_ecarte(analyse.analyser("la devise de la République, CE2").requete)
    assert not procedural.objectif_ecarte(analyse.analyser("le groupe nominal, CM2").requete)
    assert not procedural.objectif_ecarte(analyse.analyser("le bien commun au CE2").requete)


def test_la_bonne_reponse_n_est_jamais_toujours_a_la_meme_place():
    module = procedural.notions()["fonctions"]
    choix = procedural.selection(module, {"notion": "les compléments circonstanciels"}, "CM2")
    for graine in range(400):
        rng = random.Random(graine)
        squelettes = procedural.tirer("fonctions", 5, rng, choix.genres, "CM2", choix.criteres)
        instance = procedural.assembler("fonctions", "CM2", squelettes, [s.enonce for s in squelettes], rng)
        assert len({q["index_correct"] for q in instance["questions"]}) > 1, graine
        assert all(q["propositions"][q["index_correct"]] == s.reponse for q, s in zip(instance["questions"], squelettes))


# --- ce que la relecture a trouvé (27/12) ---------------------------------------------------------------------

def test_la_polysemie_prend_aussi_les_mots_de_trois_sens():
    """Avec trois mauvaises réponses exigées, seuls glace, pièce et bouton (quatre sens) sortaient : 6 questions, dont
    trois sur « pièce »."""
    module = procedural.notions()["vocabulaire"]
    choix = procedural.selection(module, {"notion": "la polysémie"}, "CM2")
    squelettes = procedural.tirer("vocabulaire", 6, random.Random(9019), choix.genres, "CM2", choix.criteres)
    mots = [s.sujet[1] for s in squelettes]
    assert len(set(mots)) == 6
    tous = {s.sujet[1] for g in range(60) for s in procedural.tirer("vocabulaire", 6, random.Random(g), choix.genres,
                                                                         "CM2", choix.criteres)}
    assert {"feuille", "verre", "bureau", "note", "pied", "marche"} <= tous


def test_le_sujet_s_encadre_sans_faute_d_accord():
    from generateur.procedural.francais import fonctions
    rng = random.Random(1)
    vus = set()
    for _ in range(300):
        s = fonctions.sujet(rng, "CM2")
        assert "Qui est-ce qui" not in s.explication
        vus.add(s.explication.split("« ")[1].split(" »")[0])
    assert {"Ce sont les élèves qui écoutent", "C'est moi qui mange", "Ce sont eux qui partent",
            "C'est le ciel qui est bleu"} <= vus


def test_les_pronoms_cod_et_coi_ne_donnent_que_des_complements():
    requete = analyse.analyser("les pronoms personnels COD et COI, CM2").requete
    module = procedural.notions()["phrase"]
    choix = procedural.selection(module, requete, "CM2")
    assert choix.titres == ["les pronoms compléments"]
    for s in procedural.tirer("phrase", 15, random.Random(2), choix.genres, "CM2", choix.criteres):
        ligne = next(l for l in tables.charger("francais", "pronoms").lignes if l["phrase"] == s.cle[1])
        assert ligne["fonction"] in ("cod", "coi")
    assert suivre("les pronoms personnels, CM1") == ("phrase", ["les pronoms personnels"])


def test_l_attribut_et_les_determinants():
    from generateur.procedural.francais import accords
    rng = random.Random(3)
    assert all(accords.attribut(rng, "CM2").enonce.startswith("Accorde l'adjectif (") for _ in range(30))
    module = procedural.notions()["accords"]
    choix = procedural.selection(module, {"notion": "les déterminants possessifs et démonstratifs"}, "CM1")
    for graine in range(30):
        sortes = [s.cle[1] for s in procedural.tirer("accords", 6, random.Random(graine), choix.genres, "CM1",
                                                      choix.criteres) if s.cle[0] == "determinant_cm"]
        assert abs(sortes.count("possessif") - sortes.count("demonstratif")) <= 1, graine


def test_les_elisions_des_tables():
    """« Puisque il neige », « l'action de arroser » : jamais plus."""
    import re
    motif = re.compile(r"\b(?:que|lorsque|puisque|de|le|la|ce|je|ne)\s+(?=[aeiouyéèêàâîïôû])", re.I)
    for nom in ("phrases_cm", "suffixes", "fonctions", "polysemie", "mots_frequents", "synonymes", "pronoms", "negations"):
        for ligne in tables.charger("francais", nom).lignes:
            for valeur in ligne.values():
                if isinstance(valeur, str):
                    # le nom d'une lettre ne s'élide pas : « un accent grave sur le e »
                    assert not [m for m in motif.finditer(valeur) if not re.match(r"[a-zé]\b", valeur[m.end():])], valeur
