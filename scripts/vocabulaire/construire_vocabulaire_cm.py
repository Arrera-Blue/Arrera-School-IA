"""Les tables du vocabulaire du CM1 et du CM2 (lot 9, étape 9.8 : docs/Generateur-Procedural/lot-9-francais-cm1-cm2.md
§6.6), à part des tables du cycle 2, qui ne changent pas (le CM1 et le CM2 y lisent les contraires, les familles, les
préfixes, les lettres muettes, déjà relus) :

- `synonymes` : des paires de synonymes et, pour chacune, trois mots pièges de la même classe, d'un autre sens ; la paire
  confirmée par le Wiktionnaire ou par le dictionnaire des synonymes du CNRTL, et **jamais deux synonymes parmi les
  propositions** (décision 6 du 22/12) : aucune des deux sources ne range un piège parmi les synonymes d'un autre mot
  de la question (verifier_vocabulaire_cm.py) ;
- `polysemie` (CM2) : des mots d'au moins trois sens, chaque sens avec une phrase sans ambiguïté ; chaque sens retrouvé
  dans une définition du Wiktionnaire (un mot de la définition, la colonne `indice`) ;
- `suffixes` : un mot dérivé, sa base, son suffixe, son sens (« lavable » : qu'on peut laver) et trois sens faux, que
  donneraient d'autres suffixes à la même base ; le suffixe retrouvé dans l'étymologie du Wiktionnaire (« tristesse »,
  « plantation », « poirier » viennent du latin : écartés) ;
- `mots_frequents` : un mot fréquent à l'orthographe difficile (beaucoup, longtemps, toujours…), une phrase où il
  manque, trois orthographes fausses absentes de Lexique 3.83, la régularité ou la formation qui aide à l'écrire (le
  programme : « en s'appuyant sur les régularités et la formation ») ; sa fréquence lue dans Lexique (décision 8).

Aucun prénom (il pourrait être celui d'un élève).

Usage : python -I construire_vocabulaire_cm.py <generateur/procedural/donnees>"""
import re
import sys
from pathlib import Path

import yaml

# (classe, mot, synonyme, trois pièges : même classe, autre sens)
SYNONYMES = [
    ("adjectif", "content", "heureux", ("fatigué", "pressé", "mouillé")),
    ("adjectif", "triste", "malheureux", ("pointu", "sucré", "bruyant")),
    ("adjectif", "peureux", "craintif", ("salé", "carré", "rapide")),
    ("adjectif", "joli", "beau", ("lent", "froid", "vide")),
    ("adjectif", "énorme", "gigantesque", ("tiède", "poli", "humide")),
    ("adjectif", "calme", "tranquille", ("sucré", "rond", "mouillé")),
    ("adjectif", "drôle", "amusant", ("lourd", "étroit", "sec")),
    ("adjectif", "facile", "simple", ("bruyant", "humide", "pointu")),
    ("adjectif", "fatigué", "épuisé", ("carré", "salé", "propre")),
    ("adjectif", "malin", "rusé", ("tiède", "liquide", "rond")),
    ("adjectif", "gentil", "aimable", ("pointu", "mouillé", "lourd")),
    ("adjectif", "sale", "malpropre", ("sucré", "froid", "carré")),
    ("nom", "peur", "frayeur", ("chaise", "nuage", "route")),
    ("nom", "chemin", "sentier", ("cuillère", "nuage", "colère")),
    ("nom", "cadeau", "présent", ("trottoir", "genou", "orage")),
    ("nom", "bateau", "navire", ("fourchette", "colline", "rire")),
    ("nom", "début", "commencement", ("assiette", "forêt", "voisin")),
    ("nom", "erreur", "faute", ("montagne", "oreiller", "fleur")),
    ("nom", "colère", "fureur", ("bouteille", "jardin", "sable")),
    ("nom", "bruit", "vacarme", ("crayon", "nuage", "fromage")),
    ("verbe", "commencer", "débuter", ("dormir", "nager", "cuire")),
    ("verbe", "finir", "terminer", ("chanter", "pleuvoir", "boire")),
    ("verbe", "regarder", "observer", ("courir", "manger", "coudre")),
    ("verbe", "crier", "hurler", ("planter", "dormir", "laver")),
    ("verbe", "construire", "bâtir", ("dormir", "boire", "nager")),
    ("verbe", "casser", "briser", ("chanter", "nager", "dormir")),
    ("verbe", "effrayer", "épouvanter", ("arroser", "coudre", "nager")),
    ("verbe", "aider", "secourir", ("éternuer", "cuire", "tricoter")),
]

# (mot, [(sens, phrase, indice dans la définition du Wiktionnaire)…]) : trois sens au moins, chaque phrase sans
# ambiguïté (« glace » au congélateur pourrait être de l'eau gelée ou un dessert : jamais)
POLYSEMIE = [
    ("feuille", [("une partie d'une plante", "Les feuilles du chêne tombent en automne.", "végéta"),
                 ("un morceau de papier", "J'écris mon nom en haut de la feuille.", "papier"),
                 ("une plaque très mince de métal", "Le doreur pose une feuille d'or sur le cadre.", "mince")]),
    ("carte", [("un dessin qui représente un pays ou une région", "Sur la carte, la Loire traverse la France.", "représent"),
               ("un carton pour jouer", "Il distribue les cartes du jeu de bataille.", "cartes à jouer"),
               ("la liste des plats d'un restaurant", "Le serveur nous apporte la carte du restaurant.", "restaurant")]),
    ("glace", [("de l'eau gelée", "Le lac est couvert de glace en hiver.", "eau"),
               ("un dessert froid", "Je mange une glace à la vanille au goûter.", "crème"),
               ("un miroir", "Elle se coiffe devant la glace de la salle de bains.", "miroir"),
               ("la vitre d'une voiture", "Le conducteur baisse la glace de sa portière.", "vitrage")]),
    ("pièce", [("une partie d'un logement", "Notre appartement a quatre pièces.", "logement"),
               ("un morceau de métal qui sert de monnaie", "J'ai une pièce de deux euros dans ma poche.", "monnaie"),
               ("une histoire jouée au théâtre", "Les élèves jouent une pièce de théâtre.", "théâtr"),
               ("un morceau d'un puzzle", "Il manque une pièce à mon puzzle.", "élément")]),
    ("bouton", [("une petite pièce pour fermer un vêtement", "Il ferme le bouton de sa veste.", "vêtement"),
                ("une petite boule sur la peau", "J'ai un bouton sur le nez.", "peau"),
                ("une fleur qui n'est pas encore ouverte", "Les boutons de rose vont bientôt s'ouvrir.", "fleur"),
                ("ce sur quoi on appuie pour faire marcher un appareil", "Appuie sur le bouton pour allumer la radio.",
                 "appareil")]),
    ("verre", [("une matière dure et transparente", "La fenêtre est en verre.", "transparent"),
               ("un récipient pour boire", "Je pose mon verre sur la table.", "récipient"),
               ("ce qui, dans les lunettes, aide à mieux voir", "Les verres de ses lunettes sont sales.", "lunettes")]),
    ("bureau", [("une table pour écrire ou travailler", "Je range mes cahiers dans le tiroir de mon bureau.", "table"),
                ("la pièce où l'on travaille", "La directrice reçoit les parents dans son bureau.", "endroit"),
                ("un lieu ouvert au public pour un service", "Nous allons au bureau de poste.", "public")]),
    ("note", [("un son de musique", "Le do est la première note de la gamme.", "son"),
              ("ce qui dit si un travail est réussi", "J'ai eu une bonne note en dictée.", "appréciation"),
              ("quelques mots écrits pour ne pas oublier", "Il écrit une note pour ne pas oublier le pain.", "écri")]),
    ("pied", [("la partie du corps au bout de la jambe", "Il a mal au pied droit.", "jambe"),
              ("ce qui soutient un meuble ou un objet", "Le pied de la table est cassé.", "soutenant"),
              ("le bas d'une montagne", "Le village est au pied de la montagne.", "bas")]),
    ("marche", [("l'action de marcher", "Après le repas, nous faisons une marche dans la forêt.", "marcher"),
                ("une partie d'un escalier", "Attention à la dernière marche de l'escalier !", "escalier"),
                ("le fait de fonctionner", "La machine à laver est en marche.", "fonctionne")]),
]

# Les sens que donnent les suffixes, par sorte de base. Une base verbale : (infinitif, 3e personne) ; un adjectif :
# (masculin, féminin) ; un nom : (singulier, pluriel, genre). Le sens juste est celui du suffixe du mot ; les faux sens,
# ceux des autres suffixes de la même sorte de base.
SENS = {
    "verbe": {"possible": "qu'on peut {inf}", "agent": "celui qui {il}", "action": "l'action de {inf}",
              "repetition": "{inf} de nouveau"},
    "adjectif": {"maniere": "de façon {fem}", "qualite": "le fait d'être {masc}", "devenir": "devenir {masc}",
                 "approchant": "un peu {masc}"},
    "nom": {"petit": "{un} petit{e} {sing}", "arbre": "l'arbre qui donne des {plur}",
            "marchand": "celui qui vend des {plur}", "contenu": "ce que contient {un} {sing}"},
}
# les suffixes de chaque sens (le sens « de nouveau » est celui du préfixe re- : jamais demandé, seulement un faux sens)
SUFFIXES_DU_SENS = {"possible": ("-able", "-ible"), "agent": ("-eur", "-euse"), "action": ("-age", "-ment"),
                    "maniere": ("-ment",), "qualite": ("-eur", "-esse", "-té"), "devenir": ("-ir",),
                    "approchant": ("-âtre",), "petit": ("-ette", "-et", "-on"), "arbre": ("-ier",),
                    "marchand": ("-ier", "-iste"), "contenu": ("-ée",)}
# (mot, suffixe, sorte de base, la base et ses formes, son sens, ses faux sens écrits à la main ou () : ceux des
# autres suffixes de la même sorte de base)
SUFFIXES = [
    ("lavable", "-able", "verbe", ("laver", "lave"), "possible", ()),
    ("mangeable", "-able", "verbe", ("manger", "mange"), "possible", ()),
    ("jetable", "-able", "verbe", ("jeter", "jette"), "possible", ()),
    ("lisible", "-ible", "verbe", ("lire", "lit"), "possible", ()),
    ("nageur", "-eur", "verbe", ("nager", "nage"), "agent", ()),
    ("chanteur", "-eur", "verbe", ("chanter", "chante"), "agent", ()),
    ("danseur", "-eur", "verbe", ("danser", "danse"), "agent", ()),
    ("coureur", "-eur", "verbe", ("courir", "court"), "agent", ()),
    ("lavage", "-age", "verbe", ("laver", "lave"), "action", ()),
    ("arrosage", "-age", "verbe", ("arroser", "arrose"), "action", ()),
    ("lancement", "-ment", "verbe", ("lancer", "lance"), "action", ()),
    ("rangement", "-ment", "verbe", ("ranger", "range"), "action", ()),
    ("nettoyage", "-age", "verbe", ("nettoyer", "nettoie"), "action", ()),
    ("lentement", "-ment", "adjectif", ("lent", "lente"), "maniere", ()),
    ("doucement", "-ment", "adjectif", ("doux", "douce"), "maniere", ()),
    ("rapidement", "-ment", "adjectif", ("rapide", "rapide"), "maniere", ()),
    ("faiblesse", "-esse", "adjectif", ("faible", "faible"), "qualite", ()),
    ("gentillesse", "-esse", "adjectif", ("gentil", "gentille"), "qualite", ()),
    ("douceur", "-eur", "adjectif", ("doux", "douce"), "qualite", ()),
    ("propreté", "-té", "adjectif", ("propre", "propre"), "qualite", ()),
    ("grandir", "-ir", "adjectif", ("grand", "grande"), "devenir", ()),
    ("rougir", "-ir", "adjectif", ("rouge", "rouge"), "devenir", ()),
    ("verdâtre", "-âtre", "adjectif", ("vert", "verte"), "approchant", ()),
    # les noms : les faux sens écrits à la main (ceux des autres suffixes seraient absurdes : « l'arbre qui donne des
    # chats »), jamais justes pour ce mot
    ("maisonnette", "-ette", "nom", ("maison", "maisons", "f"), "petit",
     ("une grande maison", "celui qui construit des maisons", "l'ensemble des maisons d'un village")),
    ("jardinet", "-et", "nom", ("jardin", "jardins", "m"), "petit",
     ("un grand jardin", "celui qui s'occupe des jardins", "l'arbre qui pousse dans un jardin")),
    ("camionnette", "-ette", "nom", ("camion", "camions", "m"), "petit",
     ("un gros camion", "celui qui conduit un camion", "ce que contient un camion")),
    ("tartelette", "-ette", "nom", ("tarte", "tartes", "f"), "petit",
     ("une grande tarte", "celui qui vend des tartes", "ce que contient une tarte")),
    ("chaton", "-on", "nom", ("chat", "chats", "m"), "petit",
     ("un gros chat", "un chat sauvage", "celui qui s'occupe des chats")),
    ("pommier", "-ier", "nom", ("pomme", "pommes", "f"), "arbre",
     ("une petite pomme", "celui qui vend des pommes", "un jus de pommes")),
    ("cerisier", "-ier", "nom", ("cerise", "cerises", "f"), "arbre",
     ("une petite cerise", "celui qui vend des cerises", "une confiture de cerises")),
    ("abricotier", "-ier", "nom", ("abricot", "abricots", "m"), "arbre",
     ("un petit abricot", "celui qui vend des abricots", "une confiture d'abricots")),
    ("poissonnier", "-ier", "nom", ("poisson", "poissons", "m"), "marchand",
     ("un petit poisson", "l'endroit où vivent les poissons", "un grand poisson")),
    ("fleuriste", "-iste", "nom", ("fleur", "fleurs", "f"), "marchand",
     ("une petite fleur", "l'endroit où poussent les fleurs", "un bouquet de fleurs")),
    ("cuillerée", "-ée", "nom", ("cuillère", "cuillères", "f"), "contenu",
     ("une petite cuillère", "celui qui fabrique des cuillères", "une grande cuillère")),
    ("assiettée", "-ée", "nom", ("assiette", "assiettes", "f"), "contenu",
     ("une petite assiette", "celui qui fabrique des assiettes", "une pile d'assiettes")),
]

# (mot, phrase où il manque, trois orthographes fausses, la régularité ou la formation)
MOTS_FREQUENTS = [
    ("beaucoup", "Il y a … de monde dans la rue.", ("baucoup", "beaucou", "boucoup"),
     "« eau » comme dans « beau », et un p muet à la fin"),
    ("longtemps", "Nous avons attendu … le bus.", ("lontemps", "longtemp", "longtant"),
     "long + temps : le g de « long » et le ps de « temps »"),
    ("toujours", "Le soleil se lève … à l'est.", ("toujour", "toujoure", "toujourt"),
     "tous + jours : un s à la fin, comme dans « jours »"),
    ("aujourd'hui", "…, nous allons à la piscine.", ("aujourdhui", "aujourdui", "aujour d'hui"),
     "au + jour + d'hui : une apostrophe entre le d et « hui »"),
    ("maintenant", "Range ta chambre … !", ("maintenent", "maintnant", "maintenan"),
     "il finit par -ant, comme « pendant »"),
    ("souvent", "Il pleut … en automne.", ("souvant", "souvend", "souven"), "il finit par -ent, comme « vent »"),
    ("pendant", "Le chat dort … la nuit.", ("pandant", "pendan", "pandan"), "il finit par -ant, comme « avant »"),
    ("quelquefois", "Nous allons … au cinéma.", ("quelquesfois", "quelquefoit", "kelquefois"),
     "quelque + fois, en un seul mot"),
    ("parfois", "Mon chien aboie … la nuit.", ("parfoi", "parfoit", "parfoix"),
     "par + fois : un s à la fin, comme dans « fois »"),
    ("bientôt", "Les vacances arrivent … .", ("bientot", "biento", "bientôs"),
     "bien + tôt : l'accent circonflexe et le t de « tôt »"),
    ("déjà", "Il est … huit heures !", ("deja", "déja", "dèjà"), "deux accents : é au début, à à la fin"),
    ("après", "… le repas, nous jouons dehors.", ("aprés", "apret", "aprè"),
     "un accent grave sur le e, et un s muet à la fin"),
    ("très", "Ce gâteau est … bon.", ("trés", "trè", "trèz"), "un accent grave sur le e, et un s muet à la fin"),
    ("assez", "Nous avons … de pain pour ce soir.", ("asez", "assé", "assès"),
     "deux s, et -ez à la fin, comme « nez »"),
    ("dehors", "Les enfants jouent … .", ("dehor", "déhors", "dehort"), "de + hors : un h au milieu, un s muet à la fin"),
    ("ailleurs", "Cherche ton livre … !", ("ailleur", "ailleure", "aïeurs"), "il finit par -eurs, avec un s"),
    ("plusieurs", "J'ai lu … livres cet été.", ("plusieur", "pluzieurs", "plusieures"),
     "toujours un s à la fin, et jamais de e"),
    ("chaque", "… élève a un cahier.", ("chaques", "chak", "chacque"), "« chaque » ne prend jamais de s"),
    ("pourquoi", "… pleures-tu ?", ("pourquoit", "pourkoi", "pourquois"), "pour + quoi, en un seul mot"),
    ("combien", "… coûte ce livre ?", ("conbien", "combiein", "combient"), "un m devant le b"),
    ("ensemble", "Nous chantons … .", ("ansemble", "ensenble", "emsemble"), "en- au début, et un m devant le b"),
    ("demain", "…, nous partirons en vacances.", ("demin", "demein", "deumain"),
     "il finit par -ain, comme « main »"),
    ("encore", "Il reste … un peu de soupe.", ("ancore", "encorre", "enkore"), "en- au début, un seul r"),
    ("jamais", "Mon frère ne mange … de légumes.", ("jamai", "jamès", "jamait"),
     "il finit par -ais, avec un s muet"),
    ("depuis", "J'habite ici … deux ans.", ("depui", "depuit", "deppuis"), "un s muet à la fin"),
    ("ensuite", "Lave-toi les mains, … viens manger.", ("ansuite", "ensuitte", "emsuite"),
     "en + suite : en- au début, un seul t"),
    ("d'abord", "…, je fais mes devoirs.", ("dabord", "d'abort", "d'abors"),
     "de + abord : une apostrophe, et un d muet à la fin"),
    ("tard", "Je me couche … le samedi.", ("tar", "tart", "tars"),
     "un d muet à la fin : on l'entend dans « tarder »"),
    ("tôt", "Je me lève … le matin.", ("tot", "tôs", "tho"), "un accent circonflexe sur le o, et un t muet à la fin"),
    ("aussi", "Mon frère vient … .", ("ausi", "aussit", "ossi"), "deux s, et « au » au début"),
    ("alors", "Il pleut, … nous restons à la maison.", ("alor", "allors", "alort"), "un seul l, et un s muet à la fin"),
]

SOURCES_SYNONYMES = {
    "wiktionnaire": {"nom": "Wiktionnaire, le dictionnaire libre (rubriques « Synonymes »)",
                     "url": "https://fr.wiktionary.org", "consulte": "2026-12-25"},
    "cnrtl": {"nom": "CNRTL, dictionnaire des synonymes (d'après le dictionnaire électronique des synonymes du CRISCO)",
              "url": "https://www.cnrtl.fr/synonymie/", "consulte": "2026-12-25"},
}
SOURCE_WIKTIONNAIRE = {"wiktionnaire": {"nom": "Wiktionnaire, le dictionnaire libre (définitions et étymologies)",
                                        "url": "https://fr.wiktionary.org", "consulte": "2026-12-25"}}
SOURCE_LEXIQUE = {"lexique": {"nom": "Lexique 3.83 (fréquences ; les orthographes fausses en sont absentes)",
                              "url": "http://www.lexique.org", "consulte": "2026-12-25"},
                  "projet": {"nom": "Les phrases et les régularités : écrites pour le projet ; le programme de français "
                                    "du cycle 3 (BO n° 16 du 17 avril 2025)",
                             "url": "https://www.education.gouv.fr/bo/2025/Hebdo16/MENE2504620A", "consulte": "2026-12-24"}}


def eliser(texte: str) -> str:
    """« l'action de arroser » → « l'action d'arroser » (critère de fin du lot 9)."""
    return re.sub(r"\bde (?=[aeiouyéèêàâîïôû])", "d'", texte)


def sens_du_suffixe(sorte: str, base: tuple, sens: str) -> str:
    return eliser(_sens_du_suffixe(sorte, base, sens))


def _sens_du_suffixe(sorte: str, base: tuple, sens: str) -> str:
    if sorte == "verbe":
        return SENS[sorte][sens].format(inf=base[0], il=base[1])
    if sorte == "adjectif":
        return SENS[sorte][sens].format(masc=base[0], fem=base[1])
    feminin = base[2] == "f"
    return SENS[sorte][sens].format(sing=base[0], plur=base[1], un="une" if feminin else "un", e="e" if feminin else "")


def ecrire(dossier: Path) -> None:
    lignes_suffixes = []
    for mot, suffixe, sorte, base, sens, ecrits in SUFFIXES:
        assert suffixe in SUFFIXES_DU_SENS[sens], mot
        faux = list(ecrits) or [sens_du_suffixe(sorte, base, s) for s in SENS[sorte] if s != sens]
        assert len(faux) == 3, mot
        lignes_suffixes.append({
            "mot": mot, "base": base[0], "suffixe": suffixe, "sorte": sorte, "sens": sens_du_suffixe(sorte, base, sens),
            "faux_sens": " | ".join(faux),
            # les suffixes pièges : d'un autre sens que le sien, jamais le sien (« -ment » pour « lavage » : l'action aussi)
            "pieges": " ".join(dict.fromkeys(s for autre in SENS[sorte] if autre not in (sens, "repetition")
                                             for s in SUFFIXES_DU_SENS[autre] if s != suffixe
                                             and s not in SUFFIXES_DU_SENS[sens])),
            "source": "wiktionnaire"})
    tables = {
        "synonymes": {
            "description": "Des paires de synonymes du CM1 et du CM2 et, pour chacune, trois pièges de la même classe et "
                           "d'un autre sens ; jamais deux synonymes parmi les propositions (décision 6 du 22/12).",
            "sources": SOURCES_SYNONYMES,
            "proprietes": {"mot": "texte", "synonyme": "texte", "classe": ["adjectif", "nom", "verbe"], "pieges": "texte"},
            "cle": ["mot"],
            "lignes": [{"mot": m, "synonyme": s, "classe": c, "pieges": " ".join(p), "source": "wiktionnaire"}
                       for c, m, s, p in SYNONYMES],
        },
        "polysemie": {
            "description": "Des mots de plusieurs sens (CM2 : la polysémie), chaque sens avec une phrase sans ambiguïté ; "
                           "chaque sens retrouvé dans une définition du Wiktionnaire (l'indice : un mot de la définition).",
            "sources": SOURCE_WIKTIONNAIRE,
            "proprietes": {"mot": "texte", "sens": "texte", "phrase": "texte", "indice": "texte"},
            "cle": ["mot", "sens"],
            "lignes": [{"mot": m, "sens": s, "phrase": p, "indice": i, "source": "wiktionnaire"}
                       for m, sens in POLYSEMIE for s, p, i in sens],
        },
        "suffixes": {
            "description": "Des mots dérivés par un suffixe, leur base, leur sens et les sens faux que donneraient d'autres "
                           "suffixes à la même base ; les suffixes pièges ont un autre sens que le suffixe du mot.",
            "sources": SOURCE_WIKTIONNAIRE,
            "proprietes": {"mot": "texte", "base": "texte", "suffixe": "texte", "sorte": ["verbe", "adjectif", "nom"],
                           "sens": "texte", "faux_sens": "texte", "pieges": "texte"},
            "cle": ["mot"],
            "lignes": lignes_suffixes,
        },
        "mots_frequents": {
            "description": "Des mots fréquents à l'orthographe difficile, une phrase où il manque, trois orthographes "
                           "fausses (absentes de Lexique 3.83) et la régularité ou la formation qui aide à l'écrire.",
            "sources": SOURCE_LEXIQUE,
            "proprietes": {"mot": "texte", "phrase": "texte", "pieges": "texte", "regle": "texte"},
            "cle": ["mot"],
            "lignes": [{"mot": m, "phrase": p, "pieges": " | ".join(f), "regle": r, "source": "lexique"}
                       for m, p, f, r in MOTS_FREQUENTS],
        },
    }
    for nom, donnees in tables.items():
        entete = ("# Table de référence (générateur procédural du français, lot 9, étape 9.8 : le vocabulaire, CM1 et "
                  "CM2), écrite\n# avec scripts/vocabulaire/construire_vocabulaire_cm.py.\n"
                  f"# À relire par l'utilisateur : python -m generateur.procedural.tables relire francais/{nom} --par \"…\"\n")
        (dossier / "francais" / f"{nom}.yaml").write_text(
            entete + yaml.safe_dump(donnees, allow_unicode=True, sort_keys=False, width=120), encoding="utf-8")
        print(f"francais/{nom}.yaml : {len(donnees['lignes'])} lignes")


if __name__ == "__main__":
    ecrire(Path(sys.argv[1]))
