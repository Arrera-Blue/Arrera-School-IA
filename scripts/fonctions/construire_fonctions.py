"""Les tables du générateur des fonctions, du CM1 et du CM2 (lot 9, étape 9.7 : docs/Generateur-Procedural/
lot-9-francais-cm1-cm2.md ; décision 5 du 22/12 : des phrases prototypiques et sans ambiguïté, écrites pour le projet,
relues par l'utilisateur ; la terminologie du programme) :

- `francais/fonctions` : des phrases découpées en groupes, chacun avec sa fonction (« Le petit chien de ma voisine/sujet
  | aboie/verbe | le soir/cc_temps ») ; le nom noyau du sujet ; la sorte du sujet (un pronom, un groupe nominal, plusieurs
  noms). Au CM1 : le sujet, le COD, le COI, les compléments circonstanciels (sans les distinguer) ; au CM2 : l'attribut
  du sujet, le sujet inversé, les compléments circonstanciels de temps, de lieu, de cause ;
- `francais/groupes_nominaux` : des groupes nominaux, leur construction (Dét. + Nom ; Dét. + Nom + Adj. ; Dét. + Adj. +
  Nom ; au CM2, Dét. + Nom + complément du nom), leur nom noyau, leur épithète ou leur complément du nom ;
- `francais/phrases_complexes` (CM2) : des phrases simples et complexes et leurs verbes conjugués (« Les enfants veulent
  jouer dehors » : un seul, « jouer » est à l'infinitif).

Écartés, parce qu'ils se discutent : les compléments essentiels de lieu (« aller à l'école », « habiter en ville » : un
complément du verbe, pas circonstanciel, pour la terminologie de 2020) ; le passif (« est annulée » : un attribut ?) ;
les phrases à deux compléments d'objet
(« expliquer la leçon aux élèves ») ; les compléments de manière ou de but. Aucun prénom (il pourrait être celui d'un
élève). Un sujet long a des groupes voisins assez longs (« Le petit chien de ma voisine aboie toute la nuit ») : sinon la
bonne réponse se trahirait par sa longueur (N3).

Usage : python -I construire_fonctions.py <generateur/procedural/donnees>"""
import sys
from pathlib import Path

import yaml

# (groupes « texte/fonction » séparés par « | », le nom noyau du sujet, la sorte du sujet, depuis)
FONCTIONS = [
    # le CM1
    ("Le chat/sujet | mange/verbe | la souris/cod", "chat", "groupe_nominal", "CM1"),
    ("Les enfants/sujet | jouent/verbe | dans la cour/cc_lieu", "enfants", "groupe_nominal", "CM1"),
    ("Ma sœur/sujet | téléphone/verbe | à sa grand-mère/coi", "sœur", "groupe_nominal", "CM1"),
    ("Le petit chien de ma voisine/sujet | aboie/verbe | toute la nuit/cc_temps", "chien", "groupe_nominal", "CM1"),
    ("Nous/sujet | regardons/verbe | un film/cod", "nous", "pronom", "CM1"),
    ("Mon frère et ma cousine/sujet | préparent/verbe | un gâteau/cod", "frère, cousine", "plusieurs_noms", "CM1"),
    ("Le facteur/sujet | parle/verbe | au boulanger/coi", "facteur", "groupe_nominal", "CM1"),
    ("Les oiseaux/sujet | chantent/verbe | le matin/cc_temps", "oiseaux", "groupe_nominal", "CM1"),
    ("Elle/sujet | range/verbe | ses livres/cod | dans son sac/cc_lieu", "elle", "pronom", "CM1"),
    ("Les filles/sujet | pensent/verbe | à leurs vacances/coi", "filles", "groupe_nominal", "CM1"),
    ("Ce garçon/sujet | lit/verbe | un roman/cod", "garçon", "groupe_nominal", "CM1"),
    ("Ils/sujet | partent/verbe | demain/cc_temps", "ils", "pronom", "CM1"),
    ("La voisine/sujet | arrose/verbe | ses fleurs/cod", "voisine", "groupe_nominal", "CM1"),
    ("Le chat et le chien/sujet | dorment/verbe | près du feu/cc_lieu", "chat, chien", "plusieurs_noms", "CM1"),
    ("Tu/sujet | parles/verbe | à ton voisin/coi", "tu", "pronom", "CM1"),
    ("Le soleil/sujet | brille/verbe | dans le ciel/cc_lieu", "soleil", "groupe_nominal", "CM1"),
    ("Les élèves/sujet | écoutent/verbe | la maîtresse/cod", "élèves", "groupe_nominal", "CM1"),
    ("Mes parents/sujet | travaillent/verbe | pendant la semaine/cc_temps", "parents", "groupe_nominal", "CM1"),
    ("Le bébé de nos voisins/sujet | pleure/verbe | pendant la nuit/cc_temps", "bébé", "groupe_nominal", "CM1"),
    ("Je/sujet | mange/verbe | une pomme/cod", "je", "pronom", "CM1"),
    ("Les vaches/sujet | broutent/verbe | dans le pré/cc_lieu", "vaches", "groupe_nominal", "CM1"),
    ("Le pompier/sujet | sauve/verbe | un enfant/cod", "pompier", "groupe_nominal", "CM1"),
    ("Mon oncle/sujet | obéit/verbe | à son médecin/coi", "oncle", "groupe_nominal", "CM1"),
    ("La neige/sujet | tombe/verbe | en hiver/cc_temps", "neige", "groupe_nominal", "CM1"),
    ("Le maître/sujet | répond/verbe | aux parents/coi", "maître", "groupe_nominal", "CM1"),
    ("La chienne et ses chiots/sujet | jouent/verbe | dans le jardin/cc_lieu", "chienne, chiots", "plusieurs_noms", "CM1"),
    ("Les poissons/sujet | nagent/verbe | dans la rivière/cc_lieu", "poissons", "groupe_nominal", "CM1"),
    ("Le marché/sujet | ouvre/verbe | à huit heures/cc_temps", "marché", "groupe_nominal", "CM1"),
    ("Nous/sujet | dînons/verbe | dans la cuisine/cc_lieu", "nous", "pronom", "CM1"),
    ("Le chat/sujet | dort/verbe | sur le canapé/cc_lieu", "chat", "groupe_nominal", "CM1"),
    ("Les hirondelles/sujet | reviennent/verbe | au printemps/cc_temps", "hirondelles", "groupe_nominal", "CM1"),
    ("Vous/sujet | chantez/verbe | le dimanche/cc_temps", "vous", "pronom", "CM1"),
    # le CM2 : l'attribut du sujet, le sujet inversé, les compléments circonstanciels de temps, de lieu, de cause
    ("Le ciel/sujet | est/verbe | bleu/attribut", "ciel", "groupe_nominal", "CM2"),
    ("Ma tante/sujet | semble/verbe | fatiguée/attribut", "tante", "groupe_nominal", "CM2"),
    ("Les enfants/sujet | restent/verbe | calmes/attribut", "enfants", "groupe_nominal", "CM2"),
    ("Ce fruit/sujet | devient/verbe | mûr/attribut", "fruit", "groupe_nominal", "CM2"),
    ("Ces gâteaux/sujet | sont/verbe | délicieux/attribut", "gâteaux", "groupe_nominal", "CM2"),
    ("Le chat de ma grand-mère/sujet | est/verbe | affectueux/attribut", "chat", "groupe_nominal", "CM2"),
    ("La soupe/sujet | est/verbe | chaude/attribut", "soupe", "groupe_nominal", "CM2"),
    ("Mes amies/sujet | paraissent/verbe | contentes/attribut", "amies", "groupe_nominal", "CM2"),
    ("Le chemin/sujet | devient/verbe | étroit/attribut", "chemin", "groupe_nominal", "CM2"),
    ("Ces pommes/sujet | sont/verbe | sucrées/attribut", "pommes", "groupe_nominal", "CM2"),
    ("Le lion/sujet | reste/verbe | immobile/attribut", "lion", "groupe_nominal", "CM2"),
    ("Dans la cour/cc_lieu | jouent/verbe | les enfants/sujet", "enfants", "groupe_nominal", "CM2"),
    ("Sur la branche/cc_lieu | chante/verbe | un oiseau/sujet", "oiseau", "groupe_nominal", "CM2"),
    ("Au loin/cc_lieu | passe/verbe | un train/sujet", "train", "groupe_nominal", "CM2"),
    ("Les routes/sujet | sont/verbe | glissantes/attribut | à cause du verglas/cc_cause", "routes", "groupe_nominal", "CM2"),
    ("Il/sujet | tremble/verbe | à cause du froid/cc_cause", "il", "pronom", "CM2"),
    ("Grâce à son travail/cc_cause | mon frère/sujet | réussit/verbe", "frère", "groupe_nominal", "CM2"),
    ("Les fleurs/sujet | ont fané/verbe | à cause de la chaleur/cc_cause", "fleurs", "groupe_nominal", "CM2"),
    ("Le lundi/cc_temps | nous/sujet | nageons/verbe | à la piscine/cc_lieu", "nous", "pronom", "CM2"),
    ("Pendant la nuit/cc_temps | la chouette/sujet | chasse/verbe | les souris/cod", "chouette", "groupe_nominal", "CM2"),
    ("Mon cousin/sujet | écrit/verbe | à ses grands-parents/coi", "cousin", "groupe_nominal", "CM2"),
    ("Les feuilles/sujet | tombent/verbe | en automne/cc_temps", "feuilles", "groupe_nominal", "CM2"),
]
# (groupe nominal, sa construction, son nom noyau, son épithète ou « — », son complément du nom ou « — », depuis)
GROUPES = [
    ("le chat", "det_nom", "chat", "—", "—", "CM1"), ("une maison", "det_nom", "maison", "—", "—", "CM1"),
    ("mon vélo", "det_nom", "vélo", "—", "—", "CM1"), ("ces fleurs", "det_nom", "fleurs", "—", "—", "CM1"),
    ("un chat noir", "det_nom_adj", "chat", "noir", "—", "CM1"),
    ("la robe rouge", "det_nom_adj", "robe", "rouge", "—", "CM1"),
    ("des chaussures neuves", "det_nom_adj", "chaussures", "neuves", "—", "CM1"),
    ("ma voiture bleue", "det_nom_adj", "voiture", "bleue", "—", "CM1"),
    ("un ciel gris", "det_nom_adj", "ciel", "gris", "—", "CM1"),
    ("une table ronde", "det_nom_adj", "table", "ronde", "—", "CM1"),
    ("un petit chien", "det_adj_nom", "chien", "petit", "—", "CM1"),
    ("une grande maison", "det_adj_nom", "maison", "grande", "—", "CM1"),
    ("un joli dessin", "det_adj_nom", "dessin", "joli", "—", "CM1"),
    ("la belle fleur", "det_adj_nom", "fleur", "belle", "—", "CM1"),
    ("un gros gâteau", "det_adj_nom", "gâteau", "gros", "—", "CM1"),
    ("une longue route", "det_adj_nom", "route", "longue", "—", "CM1"),
    ("un jeune garçon", "det_adj_nom", "garçon", "jeune", "—", "CM1"),
    ("ce bon repas", "det_adj_nom", "repas", "bon", "—", "CM1"),
    ("un vieux château", "det_adj_nom", "château", "vieux", "—", "CM1"),
    ("une petite souris", "det_adj_nom", "souris", "petite", "—", "CM1"),
    ("une soupe chaude", "det_nom_adj", "soupe", "chaude", "—", "CM1"),
    ("les yeux bleus", "det_nom_adj", "yeux", "bleus", "—", "CM1"),
    ("la maison de ma tante", "det_nom_cdn", "maison", "—", "de ma tante", "CM2"),
    ("un verre d'eau", "det_nom_cdn", "verre", "—", "d'eau", "CM2"),
    ("le livre de mon frère", "det_nom_cdn", "livre", "—", "de mon frère", "CM2"),
    ("une tarte aux pommes", "det_nom_cdn", "tarte", "—", "aux pommes", "CM2"),
    ("la porte du garage", "det_nom_cdn", "porte", "—", "du garage", "CM2"),
    ("un sac à dos", "det_nom_cdn", "sac", "—", "à dos", "CM2"),
    ("le chat de la voisine", "det_nom_cdn", "chat", "—", "de la voisine", "CM2"),
    ("une robe en laine", "det_nom_cdn", "robe", "—", "en laine", "CM2"),
    ("le bord de la mer", "det_nom_cdn", "bord", "—", "de la mer", "CM2"),
    ("un pot de confiture", "det_nom_cdn", "pot", "—", "de confiture", "CM2"),
    ("une boîte de crayons", "det_nom_cdn", "boîte", "—", "de crayons", "CM2"),
    ("le toit de la maison", "det_nom_cdn", "toit", "—", "de la maison", "CM2"),
    ("un gâteau au chocolat", "det_nom_cdn", "gâteau", "—", "au chocolat", "CM2"),
    ("la fin du film", "det_nom_cdn", "fin", "—", "du film", "CM2"),
    ("une tasse de thé", "det_nom_cdn", "tasse", "—", "de thé", "CM2"),
]
# (phrase, ses verbes conjugués) : une phrase simple en a un, une phrase complexe plusieurs
COMPLEXES = [
    ("Le chat dort et le chien joue.", ("dort", "joue")),
    ("Quand il pleut, nous jouons à l'intérieur.", ("pleut", "jouons")),
    ("Elle lit pendant que son frère dessine.", ("lit", "dessine")),
    ("Le bus arrive et les enfants montent.", ("arrive", "montent")),
    ("Si tu viens, nous jouerons ensemble.", ("viens", "jouerons")),
    ("Il mange parce qu'il a faim.", ("mange", "a")),
    ("Les oiseaux chantent quand le soleil brille.", ("chantent", "brille")),
    ("Nous rentrons car la nuit tombe.", ("rentrons", "tombe")),
    ("Le chat dort sur le canapé.", ("dort",)),
    ("Nous jouons dans la cour.", ("jouons",)),
    ("Ma sœur lit un roman passionnant.", ("lit",)),
    ("Les enfants veulent jouer dehors.", ("veulent",)),
    ("Tu peux venir avec nous.", ("peux",)),
    ("Le chien aboie très fort.", ("aboie",)),
    ("Mon frère aime dessiner des chevaux.", ("aime",)),
    ("Le train part à huit heures.", ("part",)),
]

PROJET = {"projet": {"nom": "Phrases et groupes écrits pour le projet, prototypiques et sans ambiguïté (décision 5 du 22/12) ; "
                             "les fonctions et la terminologie : le programme de français du cycle 3 (BO n° 16 du 17 avril "
                             "2025)", "url": "https://www.education.gouv.fr/bo/2025/Hebdo16/MENE2504620A",
                     "consulte": "2026-12-24"}}
FONCTIONS_PERMISES = ("sujet", "verbe", "cod", "coi", "cc_lieu", "cc_temps", "cc_cause", "attribut")


def phrase(groupes: str) -> str:
    textes = [g.rsplit("/", 1)[0] for g in groupes.split(" | ")]
    debut = textes[0][0].upper() + textes[0][1:]
    # un complément circonstanciel en tête de phrase : suivi d'une virgule, sauf s'il annonce un sujet inversé
    inverse = groupes.split(" | ")[1].endswith("/verbe")
    milieu = "" if len(textes) == 1 else (" " if inverse or not groupes.split(" | ")[0].split("/")[-1].startswith("cc")
                                          else ", ")
    return debut + milieu + " ".join(textes[1:]) + "."


def ecrire(dossier: Path) -> None:
    tables = {
        "fonctions": {
            "description": "Des phrases simples du CM1 et du CM2, découpées en groupes, chacun avec sa fonction (sujet, "
                           "verbe, COD, COI, compléments circonstanciels ; au CM2, l'attribut du sujet, le sujet inversé, "
                           "les compléments circonstanciels de temps, de lieu, de cause) ; le nom noyau du sujet et sa "
                           "sorte. Prototypiques et sans ambiguïté.",
            "sources": PROJET,
            "proprietes": {"phrase": "texte", "groupes": "texte", "noyau_sujet": "texte",
                           "sorte_sujet": ["pronom", "groupe_nominal", "plusieurs_noms"], "depuis": ["CM1", "CM2"]},
            "cle": ["phrase"],
            "lignes": [{"phrase": phrase(g), "groupes": g, "noyau_sujet": n, "sorte_sujet": s, "depuis": d, "source": "projet"}
                       for g, n, s, d in FONCTIONS],
        },
        "groupes_nominaux": {
            "description": "Des groupes nominaux, leur construction (Dét. + Nom ; Dét. + Nom + Adj. ; Dét. + Adj. + Nom ; au "
                           "CM2, Dét. + Nom + complément du nom), leur nom noyau, leur épithète ou leur complément du nom.",
            "sources": PROJET,
            "proprietes": {"groupe": "texte", "construction": ["det_nom", "det_nom_adj", "det_adj_nom", "det_nom_cdn"],
                           "noyau": "texte", "epithete": "texte", "complement_du_nom": "texte", "depuis": ["CM1", "CM2"]},
            "cle": ["groupe"],
            "lignes": [{"groupe": g, "construction": c, "noyau": n, "epithete": e, "complement_du_nom": cdn, "depuis": d,
                        "source": "projet"} for g, c, n, e, cdn, d in GROUPES],
        },
        "phrases_complexes": {
            "description": "Des phrases simples (un verbe conjugué) et complexes (plusieurs), et leurs verbes conjugués "
                           "(CM2 : « Distinguer phrase simple et phrase complexe à partir du repérage des verbes "
                           "conjugués ») ; un infinitif n'est pas un verbe conjugué (« veulent jouer »).",
            "sources": PROJET,
            "proprietes": {"phrase": "texte", "verbes_conjugues": "texte", "sorte": ["simple", "complexe"]},
            "cle": ["phrase"],
            "lignes": [{"phrase": p, "verbes_conjugues": " | ".join(v), "sorte": "simple" if len(v) == 1 else "complexe",
                        "source": "projet"} for p, v in COMPLEXES],
        },
    }
    for g, *_ in FONCTIONS:
        assert all(x.rsplit("/", 1)[1] in FONCTIONS_PERMISES for x in g.split(" | ")), g
        assert sum(x.endswith("/sujet") for x in g.split(" | ")) == 1 and sum(x.endswith("/verbe") for x in g.split(" | ")) == 1
    entete = ("# Table de référence (générateur procédural du français, lot 9, étape 9.7 : les fonctions, CM1 et CM2), écrite\n"
              "# avec scripts/fonctions/construire_fonctions.py.\n"
              "# À relire par l'utilisateur : python -m generateur.procedural.tables relire francais/{nom} --par \"…\"\n")
    for nom, donnees in tables.items():
        texte = entete.format(nom=nom) + yaml.safe_dump(donnees, allow_unicode=True, sort_keys=False, width=120)
        (dossier / "francais" / f"{nom}.yaml").write_text(texte, encoding="utf-8")
        print(f"francais/{nom}.yaml : {len(donnees['lignes'])} lignes")


if __name__ == "__main__":
    ecrire(Path(sys.argv[1]))
