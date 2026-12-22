"""E2 : se baser sur les programmes officiels — référentiel, proposition d'un attendu, contrôle du niveau,
rattachement des exercices (generateur/programmes/, validation/programme.py, procédural, génération)."""

import json
import random

import pytest

from generateur import procedural, programmes
from generateur.moteur import config, generation
from generateur.moteur.fournisseurs.base import Fournisseur
from generateur.moteur.validation import fond
from generateur.moteur.validation import programme as controle_niveau


# --- le référentiel ---------------------------------------------------------------------------------

def test_le_referentiel_est_sain():
    assert programmes.verifier() == []


def test_vingt_huit_programmes_sources_citees():
    documents = {(d["matiere"], d["niveau"]): d for d in programmes.documents()}
    cycle_2 = {(m, n) for m in ("francais", "sciences-et-technologie", "histoire-geo", "anglais", "maths", "emc",
                                "arts-plastiques", "education-musicale") for n in ("CP", "CE1", "CE2")}
    # le français du CM1 et du CM2 : lot 9 (22/12)
    assert set(documents) == {("maths", "6e"), ("maths", "5e"), ("francais", "6e"), ("francais", "5e"),
                              ("francais", "CM1"), ("francais", "CM2")} | cycle_2
    for (matiere, niveau), doc in documents.items():
        source = doc["source"]
        if matiere == "sciences-et-technologie":  # lot 2 du cycle 2 (16/11) : les programmes de 2026
            assert doc["cycle"] == 2 and source["nor"] == "MENE2611650A" and source["bo"] == "BO n° 24 du 11 juin 2026"
        elif matiere == "histoire-geo":
            assert doc["cycle"] == 2 and source["nor"] == "MENE2608631A" and source["bo"] == "BO n° 22 du 28 mai 2026"
        elif matiere == "emc":  # lot 4 du cycle 2 (08/12) : le programme du 29 mai 2024, au CE2 depuis la rentrée 2026
            assert doc["cycle"] == 2 and source["nor"] == "MENE2413934A" and source["bo"] == "BO n° 24 du 13 juin 2024"
        elif matiere in ("arts-plastiques", "education-musicale"):  # lots 6 et 7 (10/12) : le programme du cycle 2 de 2020
            assert doc["cycle"] == 2 and source["nor"] == "MENE2018714A" and source["bo"] == "BO n° 31 du 30 juillet 2020"
        elif matiere == "anglais":  # lot 3 du cycle 2 (25/11) : le programme de langues vivantes de 2026
            assert doc["cycle"] == 2 and source["nor"] == "MENE2602911A" and source["bo"] == "BO n° 12 du 19 mars 2026"
        elif niveau in ("CM1", "CM2", "6e"):  # le même arrêté, classe par classe
            assert doc["cycle"] == 3 and source["nor"] == "MENE2504620A" and source["bo"] == "BO n° 16 du 17 avril 2025"
        elif niveau in ("CP", "CE1", "CE2"):  # le cycle 2 : le français (étape 0.4, 10/11), les maths (lot 5, 07/12)
            assert doc["cycle"] == 2 and source["nor"] == "MENE2415135A" and source["bo"] == "BO n° 41 du 31 octobre 2024"
        else:
            assert doc["cycle"] == 4 and source["nor"] == "MENE2602912A" and source["bo"] == "BO n° 10 du 5 mars 2026"
    # 368 libellés relevés le 21/10/2026, 182 le 10/11/2026, 163 le 16/11/2026, 259 le 25/11/2026, 226 le 07/12/2026,
    # 35 le 08/12/2026, 87 et 117 le 10/12/2026 (29 et 39 par classe : des programmes de cycle), 176 le 22/12/2026 : tout
    # ajout ou retrait doit être voulu (et la doc mise à jour)
    assert len(programmes.lister()) == 1613
    assert {(m, n): len(programmes.lister(m, n)) for m, n in documents} == {
        ("maths", "6e"): 95, ("maths", "5e"): 104, ("francais", "6e"): 85, ("francais", "5e"): 84,
        ("francais", "CP"): 70, ("francais", "CE1"): 60, ("francais", "CE2"): 52,
        ("francais", "CM1"): 94, ("francais", "CM2"): 82,
        ("sciences-et-technologie", "CP"): 18, ("sciences-et-technologie", "CE1"): 29,
        ("sciences-et-technologie", "CE2"): 30, ("histoire-geo", "CP"): 33, ("histoire-geo", "CE1"): 26,
        ("histoire-geo", "CE2"): 27, ("anglais", "CP"): 62, ("anglais", "CE1"): 87, ("anglais", "CE2"): 110,
        ("maths", "CP"): 68, ("maths", "CE1"): 82, ("maths", "CE2"): 76,
        ("emc", "CP"): 16, ("emc", "CE1"): 13, ("emc", "CE2"): 6,
        ("arts-plastiques", "CP"): 29, ("arts-plastiques", "CE1"): 29, ("arts-plastiques", "CE2"): 29,
        ("education-musicale", "CP"): 39, ("education-musicale", "CE1"): 39, ("education-musicale", "CE2"): 39}


def test_l_emc_du_cycle_2():
    """Lot 4, étape 4.1 (docs/Generateur-Procedural/lot-4-emc.md §6.2) : les contenus d'enseignement du CP au CE2, mot pour
    mot ; le champ « qcm » : une connaissance oui, une attitude à développer non."""
    attendus = {n: programmes.lister("emc", n) for n in ("CP", "CE1", "CE2")}
    assert {n: sum(a.qcm for a in liste) for n, liste in attendus.items()} == {"CP": 8, "CE1": 7, "CE2": 5}
    assert programmes.libelle("emc.cp.eleve-republique.01") == "Identifier le drapeau français ;"
    assert programmes.libelle("emc.ce2.republique-fonctionnement.01") == \
        "Savoir qu’en France le chef de l’État est le président de la République et qu’il est élu ;"
    # une puce continuée sans nouvelle puce, dans le programme : un seul contenu
    assert programmes.libelle("emc.ce2.republique-fonctionnement.02").endswith(
        "connaître son rôle à la tête de la collectivité (état civil, école, environnement) ;")
    assert not programmes.attendu("emc.ce1.principes-symboles.02").qcm  # apprendre à chanter La Marseillaise
    assert not programmes.attendu("emc.cp.maitrise-soi.03").qcm         # consolider sa confiance en soi
    assert programmes.attendu("emc.cp.regles-autonomie.07").qcm         # savoir que les enfants ont des droits
    assert [t["theme"] for t in programmes.arbre("emc", "CE2", True)["themes"]] == [
        "L’engagement pour le bien commun", "La République et son fonctionnement"]


def test_les_arts_plastiques_du_cycle_2():
    """Lot 6, étape 6.1 (docs/Generateur-Procedural/lot-6-arts-plastiques.md §6.3) : le programme du cycle 2 de 2020,
    mot pour mot (scripts/programmes/verifier_mot_pour_mot_arts_c2.py : 87 libellés sur 87) ; un programme de cycle :
    les mêmes libellés dans les trois classes ; le champ « qcm » : connaître des œuvres, les effets des couleurs."""
    attendus = {n: programmes.lister("arts-plastiques", n) for n in ("CP", "CE1", "CE2")}
    assert {n: len(liste) for n, liste in attendus.items()} == {"CP": 29, "CE1": 29, "CE2": 29}
    assert [a.libelle for a in attendus["CP"]] == [a.libelle for a in attendus["CE1"]] == [a.libelle for a in attendus["CE2"]]
    # 4 sur 29 : les œuvres (2), les effets des couleurs, le vocabulaire des domaines (décision 10 du 10/12)
    assert {n: sum(a.qcm for a in liste) for n, liste in attendus.items()} == {"CP": 4, "CE1": 4, "CE2": 4}
    assert programmes.attendu("arts-plastiques.cp.experimenter-produire-creer.04").qcm
    assert programmes.libelle("arts-plastiques.cp.expression-emotions.02") == (
        "Expérimenter les effets des couleurs, des matériaux, des supports… en explorant l’organisation et la "
        "composition plastiques.")
    assert not programmes.attendu("arts-plastiques.ce1.attendus-fin-de-cycle.05").qcm  # comparer des œuvres : une image
    assert [t["theme"] for t in programmes.arbre("arts-plastiques", "CE2", True)["themes"]] == [
        "Expérimenter, produire, créer", "Se repérer dans les domaines liés aux arts plastiques, être sensible aux questions de l’art.",
        "La représentation du monde", "L’expression des émotions"]


def test_l_education_musicale_du_cycle_2():
    """Lot 7, étape 7.1 (docs/Generateur-Procedural/lot-7-education-musicale.md §6.2) : le programme du cycle 2 de 2020,
    mot pour mot (scripts/programmes/verifier_mot_pour_mot_musique_c2.py : 117 libellés sur 117) ; un programme de cycle ;
    deux sortes de puces dans les connaissances et compétences associées (sous_theme) ; le champ « qcm » : le vocabulaire
    que nomme le programme, les grandes œuvres du patrimoine, les matériaux sonores, les paramètres du son."""
    attendus = {n: programmes.lister("education-musicale", n) for n in ("CP", "CE1", "CE2")}
    assert {n: len(liste) for n, liste in attendus.items()} == {"CP": 39, "CE1": 39, "CE2": 39}
    assert [a.libelle for a in attendus["CP"]] == [a.libelle for a in attendus["CE1"]] == [a.libelle for a in attendus["CE2"]]
    # 7 sur 39 : le vocabulaire (4), les grandes œuvres, les matériaux sonores, les paramètres du son (décision 8 du 11/12)
    assert {n: sum(a.qcm for a in liste) for n, liste in attendus.items()} == {"CP": 7, "CE1": 7, "CE2": 7}
    sortes = [a.sous_theme for a in attendus["CE1"] if a.sous_theme]
    assert (sortes.count("Compétences associées"), sortes.count("Connaissances")) == (14, 13)
    assert programmes.libelle("education-musicale.cp.chanter-associees.09") == (
        "Éléments de vocabulaire concernant l’usage musical de la voix : fort, doux, aigu, grave, faux, juste, etc.")
    assert programmes.attendu("education-musicale.ce2.ecouter-comparer-associees.04").qcm  # le lexique : timbre, tempo…
    assert not programmes.attendu("education-musicale.cp.chanter.01").qcm  # chanter une mélodie : une pratique


def test_le_francais_du_cm1_et_du_cm2():
    """Lot 9, étape 9.1 (docs/Generateur-Procedural/lot-9-francais-cm1-cm2.md §6.1) : l'annexe de français du cycle 3
    (BO n° 16 du 17 avril 2025), la même que pour la 6e (ses 85 libellés de 6e y sont tous), relevée mot pour mot
    (scripts/programmes/verifier_mot_pour_mot_francais_c3.py : 176 libellés sur 176) ; le champ « qcm » : la règle du
    cycle 2 et de la 6e (le vocabulaire et la grammaire, jamais une production)."""
    attendus = {n: programmes.lister("francais", n) for n in ("CM1", "CM2")}
    assert {n: sum(a.qcm for a in liste) for n, liste in attendus.items()} == {"CM1": 45, "CM2": 35}
    assert all(a.cycle == 3 and a.source == "BO n° 16 du 17 avril 2025" for l in attendus.values() for a in l)
    assert {a.domaine for a in attendus["CM1"] if a.qcm} == {"Vocabulaire", "Grammaire et orthographe grammaticale"}
    # recollés : l'objectif coupé en deux lignes, le mot coupé en fin de ligne
    assert programmes.libelle("francais.cm1.groupe-nominal.01").endswith("Dét. + Nom ; Dét. + Nom + Adj. ; Dét. + Adj.+ Nom")
    assert "plus-que-parfait)" in programmes.libelle("francais.cm2.conjugaison.01")
    # le programme les met là : la liste des conjugaisons du CM2 dans « Accorder le sujet et le verbe » (page 19)
    assert programmes.libelle("francais.cm2.accord-sujet-verbe.03").startswith("Conjugaisons à mémoriser et à maîtriser : passé simple")
    # ni les titres des rubriques, ni la remarque du CM2
    libelles = {a.libelle for l in attendus.values() for a in l}
    assert not libelles & {"Acquérir l’orthographe grammaticale", "Se repérer dans la phrase complexe",
                           "Cette compétence se consolide en parallèle avec la compétence Analyser une phrase simple"}
    assert not programmes.attendu("francais.cm2.vocabulaire.03").qcm  # utiliser des dictionnaires : un geste
    assert programmes.attendu("francais.cm1.conjugaison.07").qcm


def test_les_maths_du_cycle_2():
    """Lot 5, étape 5.0 : l'annexe 4 de l'arrêté du 22/10/2024, relevée mot pour mot
    (scripts/programmes/verifier_mot_pour_mot_maths_c2.py : 226 libellés sur 226)."""
    attendus = {n: programmes.lister("maths", n) for n in ("CP", "CE1", "CE2")}
    assert {n: sum(a.qcm for a in liste) for n, liste in attendus.items()} == {"CP": 54, "CE1": 71, "CE2": 65}
    tous = [a for liste in attendus.values() for a in liste]
    assert all(a.cycle == 2 and a.domaine in ("Nombres, calcul et résolution de problèmes", "Grandeurs et mesures",
                                               "Espace et géométrie", "Organisation et gestion de données")
               for a in tous)
    # le calcul mental : trois sous-thèmes, numérotés de suite dans un seul thème
    calcul = [a for a in attendus["CP"] if a.theme_id == "maths.cp.calcul-mental"]
    assert [a.sous_theme for a in calcul].count("Apprendre des procédures de calcul mental") == 6 and len(calcul) == 11
    assert programmes.libelle("maths.cp.calcul-mental.07") == "Ajouter un nombre inférieur à 9 à un nombre."
    # une fraction en étage, écrite « 1/2 » ; les trois objectifs sans puce du CE2
    assert "1/2, 1/3, 1/4, 1/5, 1/6, 1/8 et 1/10." in programmes.libelle("maths.ce1.fractions.01")
    assert len([a for a in attendus["CE2"] if a.theme_id == "maths.ce2.donnees"]) == 3
    # ce qui ne se met pas en QCM : construire, tracer, positionner les aiguilles…
    assert not programmes.attendu("maths.cp.nombres-entiers.02").qcm  # construire des collections
    assert not programmes.attendu("maths.ce1.durees.02").qcm          # positionner les aiguilles
    assert programmes.attendu("maths.ce1.durees.01").qcm              # lire l'heure (avec une figure)


def test_le_francais_du_cycle_2():
    """Relevé mot pour mot dans l'annexe 3 du BO n° 41 du 31 octobre 2024 (docs/Generateur-Procedural/ §11.4)."""
    a = programmes.attendu("francais.ce2.orthographe-grammaticale.03")
    assert a.libelle == ("Apprendre à conjuguer au présent, à l’imparfait, au futur et au passé composé de l’indicatif être "
                         "et avoir, les verbes du premier groupe et les verbes irréguliers du 3e groupe (faire, aller, dire, "
                         "venir, pouvoir, voir, vouloir, prendre).")
    assert a.qcm and a.niveau == "CE2" and a.cycle == 2 and a.domaine == "Grammaire et orthographe"
    assert a.theme == "Découvrir, comprendre et mettre en œuvre l’orthographe grammaticale"
    # un mot coupé en fin de ligne, recollé : « grapho-phonémiques » ; la lecture n'est pas un QCM
    a = programmes.attendu("francais.cp.identifier-mots.01")
    assert "correspondances grapho-phonémiques (CGP)" in a.libelle and not a.qcm
    assert programmes.attendu("francais.cp.relations-mots.03").libelle == "Savoir trouver des synonymes et des antonymes."
    # consulter un dictionnaire, la fluence verbale : pas des QCM
    assert not programmes.attendu("francais.ce2.vocabulaire.05").qcm and not programmes.attendu("francais.ce2.reemployer.04").qcm
    assert programmes.couvert("francais", "CP") and programmes.couvert("maths", "CP")  # les maths : lot 5 (07/12)
    assert not programmes.couvert("maths", "CM1")
    assert {t["id"].split(".")[2] for t in programmes.arbre("francais", "CE1", qcm=None)["themes"]} >= {
        "vocabulaire", "relations-mots", "phrase-simple", "orthographe-grammaticale"}


def test_les_programmes_de_2026_du_cycle_2():
    """Lot 2 (16/11) : sciences et technologie (annexe 1 du BO n° 24 du 11 juin 2026) et histoire-géographie (annexe 3
    du BO n° 22 du 28 mai 2026), relevés mot pour mot (docs/Generateur-Procedural/lot-2-questionner-le-monde.md)."""
    a = programmes.attendu("sciences-et-technologie.ce1.etats-matiere.02")
    assert a.libelle == "Nommer le changement d’état (solidification et fusion)." and a.qcm
    assert a.domaine == "La matière, les mesures, l’électricité" and a.theme == "États physiques de la matière"
    # une virgule en fin de ligne, à la limite des deux colonnes : gardée
    assert "possibilités d’agir, tant individuellement" in programmes.attendu(
        "sciences-et-technologie.ce1.proteger-environnement.03").libelle
    # les objets techniques n'ont pas de thème : le thème est le domaine
    assert programmes.theme("sciences-et-technologie.cp.objets-techniques")["theme"] == \
        "Les objets techniques au cœur de la société"
    # un geste, une attitude, l'hygiène : pas des QCM
    assert not programmes.attendu("sciences-et-technologie.cp.masse-temperature.03").qcm  # lire un thermomètre
    assert not any(a.qcm for a in programmes.lister("sciences-et-technologie") if a.theme_id.endswith(
        (".sante-hygiene", ".proteger-environnement")))
    # l'histoire-géographie : les objectifs, puis les attendus ; la colonne d'origine notée
    t = programmes.theme("histoire-geo.cp.representations-temps")
    assert [a.libelle for a in t["attendus"]][:4] == [
        "Connaitre la structure du calendrier grégorien.",
        "Découvrir différentes représentations du temps : linéaire et cyclique.",
        "Connaitre des outils de mesure du temps.",
        "Savoir que l’année est divisée en mois, le mois en semaines, la semaine en jours, la journée en heures."]
    doc = next(d for d in programmes.documents() if (d["matiere"], d["niveau"]) == ("histoire-geo", "CP"))
    colonnes = [a["colonne"] for t in doc["themes"] if t["id"].endswith(".representations-temps") for a in t["attendus"]]
    assert colonnes == ["objectifs"] * 3 + ["attendus"] * 4
    # un exposant recollé (« Ier »), la durée en périodes retirée du titre ; une introduction reprise devant ses puces
    assert programmes.theme("histoire-geo.ce2.rome-gaule")["theme"] == \
        "Vivre à Rome et en Gaule romaine du Ier siècle avant J.-C. au IIe siècle après J.-C."
    assert programmes.attendu("histoire-geo.ce2.royaume-france.01").libelle == \
        "Connaitre et comprendre : Les grandes étapes de la construction du royaume de France."
    # localiser sur une carte : pas un QCM sans image
    assert not programmes.attendu("histoire-geo.cp.representations-monde.05").qcm
    assert programmes.attendu("histoire-geo.cp.representations-monde.05").libelle.startswith("Reconnaitre et localiser")
    # en vigueur au CP ; au CE1 et au CE2 à la rentrée 2027
    for d in programmes.documents():
        if d["matiere"] in ("sciences-et-technologie", "histoire-geo"):
            assert ("depuis la rentrée 2026" if d["niveau"] == "CP" else "rentrée 2027-2028") in d["source"]["en_vigueur"]
    assert programmes.couvert("sciences-et-technologie", "CE2") and not programmes.couvert("histoire-geo", "6e")


def test_libelles_officiels():
    a = programmes.attendu("maths.6e.fractions.09")
    assert a.libelle == "Comparer et encadrer des fractions" and a.theme == "Les fractions"
    assert a.sous_theme == "Comparer des fractions" and a.qcm and a.niveau == "6e" and a.cycle == 3
    assert programmes.attendu("maths.5e.calcul-litteral.06").libelle == \
        "Réduire une expression littérale de la forme ax + b, où a et b sont des nombres décimaux."
    # lire à voix haute ne se travaille pas par un QCM
    assert not programmes.attendu("francais.6e.lire-voix-haute.01").qcm
    assert programmes.attendu("inconnu") is None and programmes.attendu(None) is None


def test_themes_et_couverture():
    t = programmes.theme("maths.5e.nombres-relatifs")
    assert t["theme"] == "Nombres relatifs" and len(t["attendus"]) == 13 and t["source"] == "BO n° 10 du 5 mars 2026"
    assert programmes.libelle("maths.5e.nombres-relatifs") == "Tout le thème : Nombres relatifs"
    assert programmes.couvre("maths.5e.nombres-relatifs", "maths.5e.nombres-relatifs.07")
    assert programmes.couvre("maths.5e.nombres-relatifs.07", "maths.5e.nombres-relatifs")
    assert not programmes.couvre("maths.5e.nombres-relatifs", "maths.5e.nombres-rationnels.01")
    assert programmes.couvert("maths", "6e") and not programmes.couvert("maths", "4e")
    assert not programmes.couvert("svt", "6e")


def test_arbre_pour_le_formulaire():
    arbre = programmes.arbre("francais", "6e")
    assert arbre["source"]["bo"] == "BO n° 16 du 17 avril 2025"
    libelles = [a["libelle"] for t in arbre["themes"] for a in t["attendus"]]
    assert len(libelles) == len(programmes.lister("francais", "6e", qcm=True))
    assert all(t["attendus"] for t in arbre["themes"])  # aucun thème vide (lecture, oral : hors QCM)
    assert len([a for t in programmes.arbre("francais", "6e", None)["themes"] for a in t["attendus"]]) == 85
    assert programmes.arbre("maths", "3e") is None


@pytest.mark.parametrize("texte, matiere, niveau, attendu", [
    ("les fractions", "maths", "6e", "maths.6e.fractions"),                    # le thème
    ("comparer des fractions", "maths", "6e", "maths.6e.fractions.09"),        # un attendu se détache
    ("les nombres relatifs", "maths", "5e", "maths.5e.nombres-relatifs"),
    ("calculer une moyenne", "maths", "5e", "maths.5e.statistiques.06"),
    ("les synonymes", "francais", "6e", "francais.6e.relations-mots.03"),
    ("l’accord sujet-verbe", "francais", "6e", "francais.6e.accord-sujet-verbe"),  # l'apostrophe sépare les mots
    ("calcul mental", "maths", "6e", None),                                    # rien d'assez proche
    ("Pythagore", "maths", "4e", None),                                        # 4e : pas au référentiel
])
def test_proposer(texte, matiere, niveau, attendu):
    assert programmes.proposer(texte, matiere, niveau)[0] == attendu


def test_proposer_ne_tranche_pas_entre_ex_aequo():
    attendu, egaux = programmes.proposer("les pourcentages", "maths", "6e")
    assert attendu is None and len(egaux) == 5


# --- le contrôle du niveau (E2.6) --------------------------------------------------------------------

def qcm(niveau: str, *enonces: str, matiere: str = "maths") -> dict:
    return {"type": "qcm", "titre": "Essai", "matiere": matiere, "niveau": niveau, "notion": "essai",
            "questions": [{"enonce": e, "propositions": ["1", "2", "3"], "index_correct": 0,
                           "explication": "Explication suffisante."} for e in enonces]}


def test_une_notion_de_4e_dans_un_exercice_de_6e():
    exercice = qcm("6e", "Quelle est l'aire d'un carré de côté 3 cm ?", "Quelle est la racine carrée de 49 ?",
                   "Un pavé a une hauteur de 4 cm : quel est son volume ?")
    messages = controle_niveau.avertissements(exercice)
    assert len(messages) == 1 and messages[0].startswith("question 2 : « racine carrée » est au programme de 4e, pas de 6e")
    assert controle_niveau.avertissements({**exercice, "niveau": "4e"}) == []  # au niveau : rien
    assert controle_niveau.avertissements({**exercice, "niveau": None}) == []


def test_reperes_de_5e_cites_par_leur_attendu():
    messages = controle_niveau.avertissements(qcm("6e", "Range ces nombres relatifs : −3 ; 2 ; −1.",
                                                  "Trace la hauteur issue de A dans le triangle ABC."))
    assert [m[:12] for m in messages] == ["question 1 :", "question 2 :"]
    assert "« Définir les nombres relatifs. »" not in messages[0] and "Définir les nombres relatifs." in messages[0]


def test_francais_et_titre():
    exercice = qcm("5e", "Conjugue « venir » au présent.", matiere="francais")
    exercice["titre"] = "Le subjonctif présent"
    assert controle_niveau.avertissements(exercice)[0].startswith("l'exercice : « subjonctif » est au programme de 4e")


def test_un_avertissement_jamais_un_rejet():
    exercice = qcm("6e", "Quelle est la racine carrée de 16 ?", "Comment s'appelle un triangle à trois côtés égaux ?",
                   "Comment s'appelle un polygone à quatre côtés ?")
    avertissements, _ = fond.valider_le_fond(exercice)  # ne lève pas
    assert any("racine carrée" in a for a in avertissements)
    assert any("racine carrée" in a for a in fond.controler(exercice)["avertissements"])


# --- le générateur procédural déclare ses attendus (E2.5) --------------------------------------------

@pytest.mark.parametrize("attendu, niveau, notion", [
    ("maths.6e.fractions", "6e", "fractions"),           # thème : le générateur qui en couvre le plus d'attendus
    ("maths.6e.fractions.17", "6e", "pourcentages"),      # « Appliquer un pourcentage… »
    ("maths.5e.nombres-rationnels.01", "5e", "fractions"),
    ("maths.6e.nombres-decimaux.14", "6e", "calcul_mental"),
    ("maths.5e.nombres-relatifs", "5e", None),            # aucun générateur : le modèle
    ("maths.6e.fractions.13", "6e", None),
])
def test_aiguillage_par_attendu(attendu, niveau, notion):
    assert procedural.aiguiller({"matiere": "maths", "niveau": niveau, "attendu": attendu}) == notion


def test_les_attendus_declares_existent():
    for nom, module in procedural.notions().items():
        for genre, par_classe in getattr(module, "ATTENDUS", {}).items():
            assert genre in {g.__name__ for g in module.GENRES}, (nom, genre)
            for ids in par_classe.values():
                assert all(programmes.attendu(i) for i in ids), (nom, genre, ids)


def test_tirage_limite_aux_genres_de_l_attendu():
    module = procedural.notions()["fractions"]
    genres = procedural.genres_pour(module, "maths.6e.fractions.09", "6e")
    assert [g.__name__ for g in genres] == ["comparaison"]
    squelettes = procedural.tirer("fractions", 6, random.Random(1), genres)
    assert {s.genre for s in squelettes} == {"fractions.comparaison"}


@pytest.fixture
def dossiers(tmp_path, monkeypatch):
    vrai_chemin = config.chemin
    monkeypatch.setattr(config, "chemin", lambda nom: vrai_chemin(nom) if nom == "types" else tmp_path / nom)
    return tmp_path


def test_exercice_procedural_rattache(dossiers):
    vise = generation.generer({"type": "qcm", "matiere": "maths", "niveau": "6e", "notion": "fractions",
                               "attendu": "maths.6e.fractions.09"}, "qcm", "maquette", graine=3)
    assert vise["meta"]["programme"] == {"attendus": ["maths.6e.fractions.09"],
                                         "libelles": ["Comparer et encadrer des fractions"], "choisi": True,
                                         "source": "BO n° 16 du 17 avril 2025"}
    assert {q["genre"] for q in vise["meta"]["questions"]} == {"fractions.comparaison"}
    # sans attendu choisi : les attendus que les questions tirées travaillent
    libre = generation.generer({"type": "qcm", "notion": "pourcentages", "niveau": "6e", "nb_questions": 5},
                               "qcm", "maquette", graine=4)
    assert libre["meta"]["programme"]["choisi"] is False
    assert set(libre["meta"]["programme"]["attendus"]) <= {"maths.6e.fractions.16", "maths.6e.fractions.17",
                                                            "maths.6e.nombres-decimaux.06"}
    # Pythagore (4e) : au-delà du référentiel, rattaché à rien
    assert "programme" not in generation.generer({"type": "qcm", "notion": "Pythagore", "niveau": "4e"}, "qcm",
                                                 "maquette", graine=5)["meta"]


# --- la génération par le modèle (E2.4) ---------------------------------------------------------------

def test_le_modele_lit_le_texte_officiel():
    type_exo = generation.registre.charger("qcm")
    demande = {"type": "qcm", "matiere": "maths", "niveau": "5e", "notion": "nombres relatifs",
               "attendu": "maths.5e.nombres-relatifs.07", "demande_enseignant": "des additions simples"}
    utilisateur = generation.construire_messages(type_exo, demande)[1]["content"]
    lue = json.loads(utilisateur.split("Demande :\n")[1].split("\n\nPhrase de l'enseignant")[0])
    assert lue["attendu"] == {"libelle": "Additionner deux nombres décimaux relatifs.", "theme": "Nombres relatifs",
                              "classe": "5e", "programme": "programme officiel (BO n° 10 du 5 mars 2026)"}
    assert "attendu = « Additionner deux nombres décimaux relatifs. »" in utilisateur  # le rappel, en clair
    theme = generation.construire_messages(type_exo, {**demande, "attendu": "maths.5e.puissances"})[1]["content"]
    assert "Connaitre les carrés des entiers de 0 à 12." in theme
    assert "« attendu »" in type_exo.prompt


class Relatifs(Fournisseur):
    nom, modele = "faux", "faux-modele"

    def generer(self, messages, schema):
        questions = [{"enonce": e, "propositions": p, "index_correct": i, "explication": "On applique la règle des signes."}
                     for e, p, i in (("Quel est l'opposé de 7 ?", ["−7", "7", "0"], 0),
                                     ("Quel nombre est négatif ?", ["3", "−2", "5"], 1),
                                     ("Quelle est la distance à zéro de −4 ?", ["0", "−4", "4"], 2))]
        return json.dumps({"type": "qcm", "titre": "Les nombres relatifs", "matiere": "maths", "niveau": "5e",
                           "notion": "nombres relatifs", "questions": questions}, ensure_ascii=False)


def test_exercice_du_modele_rattache(dossiers, monkeypatch):
    monkeypatch.setattr(generation, "creer", lambda nom, reglages: Relatifs())
    instance = generation.generer({"type": "qcm", "matiere": "maths", "niveau": "5e", "notion": "nombres relatifs",
                                   "nb_questions": 3, "attendu": "maths.5e.nombres-relatifs"}, "qcm", mode="ia")
    assert instance["meta"]["programme"]["attendus"] == ["maths.5e.nombres-relatifs"]
    assert instance["meta"]["programme"]["libelles"] == ["Tout le thème : Nombres relatifs"]
    assert not any("au programme de" in a for a in instance["meta"]["avertissements"])  # en 5e : au niveau
