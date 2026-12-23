"""Les tables de la phrase du CM1 et du CM2 (lot 9, étape 9.6 : docs/Generateur-Procedural/lot-9-francais-cm1-cm2.md), à
part de la table du cycle 2 (`francais/phrases`, qui ne change pas et reste relue) :

- `francais/phrases_cm` : des phrases et **la nature de chacun de leurs mots**, plus fine qu'au cycle 2 (le programme du
  CM1 : « articles définis, indéfinis, déterminants possessifs et démonstratifs », « conjonctions de coordination »,
  « adverbes », « pronoms personnels sujets » et « compléments » ; du CM2 : « prépositions », « conjonctions de
  subordination ») ; des mots qui sont un verbe ou un nom selon la phrase (« Les élèves élèvent des lapins ») ;
- `francais/negations` : la forme négative d'une phrase à un temps composé (« Le chat a mangé » → « Le chat n'a pas
  mangé »), et les erreurs de place de la négation, écrites par la règle (« a ne pas mangé », « n'a mangé pas », « ne pas
  a mangé ») ;
- `francais/interrogations` : une phrase déclarative et la même question de trois façons (l'intonation, « est-ce que »,
  l'inversion du sujet), écrites une à une ;
- `francais/pronoms` : un groupe sujet, complément d'objet direct (CM1) ou indirect (CM2), et le pronom personnel qui le
  remplace.

Aucun prénom (il pourrait être celui d'un élève), comme au cycle 2. Les natures : article_defini, article_indefini,
determinant_possessif, determinant_demonstratif, nom, nom_propre, adjectif, verbe, pronom_sujet, pronom_complement,
adverbe, conjonction_coordination, conjonction_subordination, preposition ; et, jamais interrogées, negation, auxiliaire
(« a », « est » d'un temps composé), participe.

Usage : python -I construire_phrases_cm.py <generateur/procedural/donnees>
Puis : verifier_phrases_cm.py (la nature de chaque mot comparée aux catégories de Lexique 3.83)."""
import sys
from pathlib import Path

import yaml

# (mots annotés, type, négative, depuis) ; la phrase s'écrit à partir des mots. Une virgule : un jeton « , » sans nature
PHRASES = [
    # le CM1 : les déterminants, les conjonctions de coordination, les adverbes, les pronoms sujets et compléments
    ("Mon/determinant_possessif frère/nom range/verbe ses/determinant_possessif livres/nom .", "declarative", "non", "CM1"),
    ("Cette/determinant_demonstratif maison/nom est/verbe très/adverbe grande/adjectif .", "declarative", "non", "CM1"),
    ("Le/article_defini chat/nom dort/verbe et/conjonction_coordination le/article_defini chien/nom joue/verbe .",
     "declarative", "non", "CM1"),
    ("Ce/determinant_demonstratif garçon/nom court/verbe vite/adverbe mais/conjonction_coordination il/pronom_sujet "
     "tombe/verbe souvent/adverbe .", "declarative", "non", "CM1"),
    ("Une/article_indefini fille/nom lit/verbe un/article_indefini roman/nom .", "declarative", "non", "CM1"),
    ("Ma/determinant_possessif sœur/nom me/pronom_complement regarde/verbe .", "declarative", "non", "CM1"),
    ("Je/pronom_sujet le/pronom_complement vois/verbe .", "declarative", "non", "CM1"),
    ("Les/article_defini élèves/nom élèvent/verbe des/article_indefini lapins/nom .", "declarative", "non", "CM1"),
    ("Le/article_defini maître/nom ferme/verbe la/article_defini porte/nom .", "declarative", "non", "CM1"),
    ("La/article_defini ferme/nom est/verbe loin/adverbe .", "declarative", "non", "CM1"),
    ("Mon/determinant_possessif père/nom porte/verbe une/article_indefini valise/nom .", "declarative", "non", "CM1"),
    ("Nos/determinant_possessif voisins/nom arrivent/verbe ce/determinant_demonstratif soir/nom .", "declarative", "non",
     "CM1"),
    ("Vous/pronom_sujet nous/pronom_complement aidez/verbe toujours/adverbe .", "declarative", "non", "CM1"),
    ("Leurs/determinant_possessif enfants/nom chantent/verbe bien/adverbe .", "declarative", "non", "CM1"),
    ("Cet/determinant_demonstratif arbre/nom perd/verbe ses/determinant_possessif feuilles/nom .", "declarative", "non",
     "CM1"),
    ("Le/article_defini bébé/nom pleure/verbe car/conjonction_coordination il/pronom_sujet a/verbe faim/nom .",
     "declarative", "non", "CM1"),
    ("Ces/determinant_demonstratif fleurs/nom poussent/verbe lentement/adverbe .", "declarative", "non", "CM1"),
    ("Ton/determinant_possessif cousin/nom te/pronom_complement téléphone/verbe .", "declarative", "non", "CM1"),
    ("Range/verbe ta/determinant_possessif chambre/nom .", "imperative", "non", "CM1"),
    ("Ne/negation cours/verbe pas/negation dans/preposition le/article_defini couloir/nom .", "imperative", "oui", "CM1"),
    ("Mes/determinant_possessif amis/nom ne/negation viennent/verbe jamais/negation .", "declarative", "oui", "CM1"),
    ("Veux/verbe -tu/pronom_sujet une/article_indefini pomme/nom ou/conjonction_coordination un/article_indefini "
     "gâteau/nom ?", "interrogative", "non", "CM1"),
    ("Votre/determinant_possessif chien/nom aboie/verbe souvent/adverbe .", "declarative", "non", "CM1"),
    ("Ils/pronom_sujet nous/pronom_complement attendent/verbe déjà/adverbe .", "declarative", "non", "CM1"),
    # (ajoutées pour qu'une notion précise seule donne 15 questions : les conjonctions de coordination, les adverbes, les
    # articles)
    ("Le/article_defini soleil/nom brille/verbe donc/conjonction_coordination nous/pronom_sujet sortons/verbe .",
     "declarative", "non", "CM1"),
    ("Ma/determinant_possessif tante/nom chante/verbe et/conjonction_coordination danse/verbe .", "declarative", "non", "CM1"),
    ("Tu/pronom_sujet peux/verbe lire/verbe ou/conjonction_coordination dessiner/verbe .", "declarative", "non", "CM1"),
    ("Ce/determinant_demonstratif livre/nom est/verbe court/adjectif mais/conjonction_coordination difficile/adjectif .",
     "declarative", "non", "CM1"),
    ("Nous/pronom_sujet restons/verbe ici/adverbe car/conjonction_coordination il/pronom_sujet neige/verbe .",
     "declarative", "non", "CM1"),
    ("Une/article_indefini souris/nom entre/verbe or/conjonction_coordination le/article_defini chat/nom dort/verbe .",
     "declarative", "non", "CM1"),
    ("Mon/determinant_possessif voisin/nom travaille/verbe beaucoup/adverbe mais/conjonction_coordination il/pronom_sujet "
     "rit/verbe souvent/adverbe .", "declarative", "non", "CM1"),
    ("Les/article_defini poules/nom picorent/verbe et/conjonction_coordination les/article_defini canards/nom "
     "nagent/verbe .", "declarative", "non", "CM1"),
    ("Préfères/verbe -tu/pronom_sujet la/article_defini mer/nom ou/conjonction_coordination la/article_defini "
     "montagne/nom ?", "interrogative", "non", "CM1"),
    ("Il/pronom_sujet pleut/verbe donc/conjonction_coordination je/pronom_sujet prends/verbe mon/determinant_possessif "
     "parapluie/nom .", "declarative", "non", "CM1"),
    ("Cette/determinant_demonstratif soupe/nom est/verbe chaude/adjectif mais/conjonction_coordination bonne/adjectif .",
     "declarative", "non", "CM1"),
    ("Mon/determinant_possessif frère/nom joue/verbe calmement/adverbe et/conjonction_coordination sagement/adverbe .",
     "declarative", "non", "CM1"),
    ("Elle/pronom_sujet arrive/verbe toujours/adverbe tôt/adverbe car/conjonction_coordination elle/pronom_sujet "
     "habite/verbe près/adverbe .", "declarative", "non", "CM1"),
    ("Un/article_indefini oiseau/nom chante/verbe dehors/adverbe .", "declarative", "non", "CM1"),
    ("Une/article_indefini voiture/nom passe/verbe et/conjonction_coordination un/article_indefini camion/nom "
     "suit/verbe .", "declarative", "non", "CM1"),
    # le CM2 : les prépositions, les conjonctions de subordination, les pronoms compléments
    ("Le/article_defini chat/nom dort/verbe sous/preposition la/article_defini table/nom .", "declarative", "non", "CM2"),
    ("Nous/pronom_sujet jouons/verbe quand/conjonction_subordination il/pronom_sujet fait/verbe beau/adjectif .",
     "declarative", "non", "CM2"),
    # « Je pense que tu as raison » : écartée (Lexique ne range « que » que comme pronom, une conjonction discutée en classe)
    ("Puisque/conjonction_subordination tu/pronom_sujet es/verbe prêt/adjectif , nous/pronom_sujet partons/verbe .",
     "declarative", "non", "CM2"),
    ("Il/pronom_sujet lit/verbe pendant/preposition la/article_defini récréation/nom .", "declarative", "non", "CM2"),
    ("Mon/determinant_possessif oncle/nom habite/verbe en/preposition Bretagne/nom_propre .", "declarative", "non", "CM2"),
    ("Je/pronom_sujet viendrai/verbe si/conjonction_subordination tu/pronom_sujet m'/pronom_complement invites/verbe .",
     "declarative", "non", "CM2"),
    ("Le/article_defini maître/nom leur/pronom_complement parle/verbe .", "declarative", "non", "CM2"),
    ("Ma/determinant_possessif sœur/nom lui/pronom_complement offre/verbe un/article_indefini cadeau/nom .",
     "declarative", "non", "CM2"),
    ("Ils/pronom_sujet partent/verbe avant/preposition la/article_defini nuit/nom .", "declarative", "non", "CM2"),
    ("Nous/pronom_sujet attendons/verbe depuis/preposition une/article_indefini heure/nom .", "declarative", "non", "CM2"),
    ("Lorsque/conjonction_subordination la/article_defini cloche/nom sonne/verbe , nous/pronom_sujet sortons/verbe .",
     "declarative", "non", "CM2"),
    ("Elle/pronom_sujet nous/pronom_complement regarde/verbe avec/preposition attention/nom .", "declarative", "non",
     "CM2"),
    ("Vous/pronom_sujet les/pronom_complement trouverez/verbe dans/preposition le/article_defini placard/nom .",
     "declarative", "non", "CM2"),
    ("Comme/conjonction_subordination il/pronom_sujet pleut/verbe , nous/pronom_sujet restons/verbe à/preposition "
     "la/article_defini maison/nom .", "declarative", "non", "CM2"),
    ("Mon/determinant_possessif ami/nom arrive/verbe après/preposition le/article_defini repas/nom .", "declarative",
     "non", "CM2"),
    # (ajoutées pour qu'une notion précise seule donne 15 questions : les conjonctions de subordination, les prépositions)
    ("Je/pronom_sujet lis/verbe quand/conjonction_subordination il/pronom_sujet pleut/verbe .", "declarative", "non", "CM2"),
    ("Nous/pronom_sujet sortirons/verbe si/conjonction_subordination le/article_defini soleil/nom brille/verbe .",
     "declarative", "non", "CM2"),
    ("Lorsque/conjonction_subordination le/article_defini maître/nom parle/verbe , les/article_defini élèves/nom "
     "écoutent/verbe .", "declarative", "non", "CM2"),
    ("Comme/conjonction_subordination il/pronom_sujet fait/verbe froid/adjectif , je/pronom_sujet mets/verbe "
     "un/article_indefini bonnet/nom .", "declarative", "non", "CM2"),
    ("Puisque/conjonction_subordination tu/pronom_sujet as/verbe faim/nom , mange/verbe une/article_indefini pomme/nom .",
     "imperative", "non", "CM2"),
    ("Il/pronom_sujet sourit/verbe quand/conjonction_subordination sa/determinant_possessif mère/nom arrive/verbe .",
     "declarative", "non", "CM2"),
    ("Si/conjonction_subordination tu/pronom_sujet cours/verbe , tu/pronom_sujet tomberas/verbe .", "declarative", "non",
     "CM2"),
    ("Quand/conjonction_subordination la/article_defini nuit/nom tombe/verbe , les/article_defini chouettes/nom "
     "chassent/verbe .", "declarative", "non", "CM2"),
    ("Nous/pronom_sujet chantons/verbe lorsque/conjonction_subordination la/article_defini musique/nom commence/verbe .",
     "declarative", "non", "CM2"),
    ("Comme/conjonction_subordination la/article_defini route/nom est/verbe longue/adjectif , nous/pronom_sujet "
     "partons/verbe tôt/adverbe .", "declarative", "non", "CM2"),
    ("Puisque/conjonction_subordination il/pronom_sujet neige/verbe , nous/pronom_sujet faisons/verbe un/article_indefini "
     "bonhomme/nom .", "declarative", "non", "CM2"),
    ("Le/article_defini livre/nom est/verbe sur/preposition l'/article_defini étagère/nom .", "declarative", "non", "CM2"),
    ("Je/pronom_sujet vais/verbe chez/preposition ma/determinant_possessif grand-mère/nom .", "declarative", "non", "CM2"),
    ("Le/article_defini chat/nom saute/verbe par/preposition la/article_defini fenêtre/nom .", "declarative", "non", "CM2"),
    ("Il/pronom_sujet marche/verbe vers/preposition la/article_defini forêt/nom .", "declarative", "non", "CM2"),
    ("Nous/pronom_sujet jouons/verbe entre/preposition les/article_defini arbres/nom .", "declarative", "non", "CM2"),
    ("Elle/pronom_sujet part/verbe sans/preposition son/determinant_possessif sac/nom .", "declarative", "non", "CM2"),
]

# la forme négative d'un temps composé (CM1 : le passé composé ; CM2 : le plus-que-parfait) : (sujet, auxiliaire,
# l'adverbe de la phrase affirmative (« déjà »), participe, reste, négation, depuis)
NEGATIONS = [
    ("Le chat", "a", "", "mangé", "sa pâtée", "pas", "CM1"),
    ("Nous", "avons", "", "fini", "nos devoirs", "pas", "CM1"),
    ("Mon frère", "a", "", "pris", "le bus", "pas", "CM1"),
    ("Tu", "as", "", "vu", "ce film", "pas", "CM1"),
    ("Ils", "ont", "", "joué", "dehors", "pas", "CM1"),
    ("Ma sœur", "a", "", "fait", "son lit", "pas", "CM1"),
    ("Vous", "avez", "", "dit", "la vérité", "pas", "CM1"),
    ("Il", "est", "", "venu", "à la fête", "pas", "CM1"),
    ("Les enfants", "sont", "", "allés", "au parc", "pas", "CM1"),
    ("Il", "a", "déjà", "vu", "la mer", "jamais", "CM1"),
    ("Nous", "avons", "déjà", "pris", "le train", "jamais", "CM1"),
    ("La maîtresse", "a", "", "corrigé", "nos cahiers", "pas", "CM1"),
    ("Mes amis", "ont", "", "regardé", "le match", "pas", "CM1"),
    ("Tu", "as", "déjà", "visité", "ce musée", "jamais", "CM1"),
    ("Le facteur", "est", "", "passé", "ce matin", "pas", "CM1"),
    ("Le train", "était", "", "parti", "", "pas", "CM2"),
    ("Nous", "avions", "", "fini", "le gâteau", "pas", "CM2"),
    ("Tu", "avais", "", "compris", "la consigne", "pas", "CM2"),
    ("Les invités", "étaient", "", "arrivés", "", "pas", "CM2"),
    ("Elle", "avait", "déjà", "lu", "ce livre", "jamais", "CM2"),
]
VOYELLES = "aeéèêiîoôuy"

# (déclarative, intonation, « est-ce que », inversion)
INTERROGATIONS = [
    ("Tu viens avec nous.", "Tu viens avec nous ?", "Est-ce que tu viens avec nous ?", "Viens-tu avec nous ?"),
    ("Vous aimez le chocolat.", "Vous aimez le chocolat ?", "Est-ce que vous aimez le chocolat ?", "Aimez-vous le chocolat ?"),
    ("Il joue au football.", "Il joue au football ?", "Est-ce qu'il joue au football ?", "Joue-t-il au football ?"),
    ("Elle a fini son dessin.", "Elle a fini son dessin ?", "Est-ce qu'elle a fini son dessin ?", "A-t-elle fini son dessin ?"),
    ("Nous partons demain.", "Nous partons demain ?", "Est-ce que nous partons demain ?", "Partons-nous demain ?"),
    ("Tu as faim.", "Tu as faim ?", "Est-ce que tu as faim ?", "As-tu faim ?"),
    ("Ils habitent ici.", "Ils habitent ici ?", "Est-ce qu'ils habitent ici ?", "Habitent-ils ici ?"),
    ("Elle parle anglais.", "Elle parle anglais ?", "Est-ce qu'elle parle anglais ?", "Parle-t-elle anglais ?"),
    ("Vous avez vu ce film.", "Vous avez vu ce film ?", "Est-ce que vous avez vu ce film ?", "Avez-vous vu ce film ?"),
    ("Il viendra à la fête.", "Il viendra à la fête ?", "Est-ce qu'il viendra à la fête ?", "Viendra-t-il à la fête ?"),
    ("Tu connais la réponse.", "Tu connais la réponse ?", "Est-ce que tu connais la réponse ?", "Connais-tu la réponse ?"),
    ("Elles vont à la piscine.", "Elles vont à la piscine ?", "Est-ce qu'elles vont à la piscine ?", "Vont-elles à la piscine ?"),
]

# (phrase, groupe remplacé, fonction, genre, nombre, pronom, la phrase avec le pronom, depuis)
PRONOMS = [
    ("Les enfants jouent dans la cour.", "Les enfants", "sujet", "m", "p", "ils", "Ils jouent dans la cour.", "CM1"),
    ("Ma sœur lit un roman.", "Ma sœur", "sujet", "f", "s", "elle", "Elle lit un roman.", "CM1"),
    ("Le facteur apporte le courrier.", "Le facteur", "sujet", "m", "s", "il", "Il apporte le courrier.", "CM1"),
    ("Les filles chantent une chanson.", "Les filles", "sujet", "f", "p", "elles", "Elles chantent une chanson.", "CM1"),
    ("Mon frère et moi partons demain.", "Mon frère et moi", "sujet", "m", "p", "nous", "Nous partons demain.", "CM1"),
    ("Ton ami et toi venez avec nous.", "Ton ami et toi", "sujet", "m", "p", "vous", "Vous venez avec nous.", "CM1"),
    ("La voisine et sa fille arrivent.", "La voisine et sa fille", "sujet", "f", "p", "elles", "Elles arrivent.", "CM1"),
    ("Le chat et la souris jouent.", "Le chat et la souris", "sujet", "m", "p", "ils", "Ils jouent.", "CM1"),
    ("Ma mère regarde le film.", "le film", "cod", "m", "s", "le", "Ma mère le regarde.", "CM1"),
    ("Mon père répare la voiture.", "la voiture", "cod", "f", "s", "la", "Mon père la répare.", "CM1"),
    ("Nous mangeons les pommes.", "les pommes", "cod", "f", "p", "les", "Nous les mangeons.", "CM1"),
    ("Tu ranges tes jouets.", "tes jouets", "cod", "m", "p", "les", "Tu les ranges.", "CM1"),
    ("Le maître ferme la fenêtre.", "la fenêtre", "cod", "f", "s", "la", "Le maître la ferme.", "CM1"),
    ("Les enfants regardent les oiseaux.", "les oiseaux", "cod", "m", "p", "les", "Les enfants les regardent.", "CM1"),
    ("Ma sœur cherche son livre.", "son livre", "cod", "m", "s", "le", "Ma sœur le cherche.", "CM1"),
    ("Je lave la table.", "la table", "cod", "f", "s", "la", "Je la lave.", "CM1"),
    ("Le maître parle aux élèves.", "aux élèves", "coi", "m", "p", "leur", "Le maître leur parle.", "CM2"),
    ("Ma sœur téléphone à sa grand-mère.", "à sa grand-mère", "coi", "f", "s", "lui", "Ma sœur lui téléphone.", "CM2"),
    ("Nous écrivons à nos cousins.", "à nos cousins", "coi", "m", "p", "leur", "Nous leur écrivons.", "CM2"),
    ("Tu souris à ton voisin.", "à ton voisin", "coi", "m", "s", "lui", "Tu lui souris.", "CM2"),
    ("Le facteur donne une lettre à mon père.", "à mon père", "coi", "m", "s", "lui", "Le facteur lui donne une lettre.",
     "CM2"),
    ("Les parents racontent une histoire aux enfants.", "aux enfants", "coi", "m", "p", "leur",
     "Les parents leur racontent une histoire.", "CM2"),
    ("Je réponds à mes parents.", "à mes parents", "coi", "m", "p", "leur", "Je leur réponds.", "CM2"),
    ("Il répond à la maîtresse.", "à la maîtresse", "coi", "f", "s", "lui", "Il lui répond.", "CM2"),
]


def ecrite(mots: str) -> str:
    """La phrase à partir de ses mots : pas d'espace après une apostrophe, ni avant un trait d'union (« Veux-tu »), un
    point ou une virgule ; une espace avant « ? » et « ! », comme dans la table du cycle 2."""
    texte = ""
    for jeton in mots.split():
        mot = jeton.split("/")[0]
        if not texte:
            texte = mot
        elif texte.endswith("'") or mot.startswith("-") or mot in (".", ","):
            texte += mot
        else:
            texte += " " + mot
    return texte


def _ne(auxiliaire: str) -> str:
    return "n'" if auxiliaire[0] in VOYELLES else "ne "


def negation(sujet, auxiliaire, deja, participe, reste, adverbe):
    """(l'affirmative, la négative juste, les trois erreurs de place)."""
    fin = f" {reste}" if reste else ""
    affirmative = f"{sujet} {auxiliaire} {deja + ' ' if deja else ''}{participe}{fin}."
    juste = f"{sujet} {_ne(auxiliaire)}{auxiliaire} {adverbe} {participe}{fin}."
    erreurs = (f"{sujet} {auxiliaire} ne {adverbe} {participe}{fin}.",
               f"{sujet} {_ne(auxiliaire)}{auxiliaire} {participe} {adverbe}{fin}.",
               f"{sujet} ne {adverbe} {auxiliaire} {participe}{fin}.")
    return affirmative, juste, erreurs


PROJET = {"projet": {"nom": "Phrases écrites pour le projet ; la nature de chaque mot comparée aux catégories de Lexique "
                             "3.83 ; les notions : le programme de français du cycle 3 (BO n° 16 du 17 avril 2025)",
                     "url": "https://www.education.gouv.fr/bo/2025/Hebdo16/MENE2504620A", "consulte": "2026-12-23"}}


def ecrire(dossier: Path) -> None:
    tables = {
        "phrases_cm": {
            "description": "Des phrases du CM1 et du CM2 et la nature de chacun de leurs mots, plus fine qu'au cycle 2 "
                           "(les sortes de déterminants, les pronoms sujets et compléments, les conjonctions, les "
                           "prépositions) ; des mots qui sont un verbe ou un nom selon la phrase.",
            "sources": PROJET,
            "proprietes": {"phrase": "texte", "mots": "texte", "type": ["declarative", "interrogative", "imperative"],
                           "negative": ["oui", "non"], "exclamative": ["oui", "non"], "signe_impose": ["oui", "non"],
                           "depuis": ["CM1", "CM2"]},
            "cle": ["phrase"],
            "lignes": [{"phrase": ecrite(m), "mots": m, "type": t, "negative": n, "exclamative": "non",
                        "signe_impose": "non", "depuis": d, "source": "projet"} for m, t, n, d in PHRASES],
        },
        "negations": {
            "description": "La forme négative d'une phrase à un temps composé (CM1 : le passé composé ; CM2 : le "
                           "plus-que-parfait) : « ne » (ou « n' ») avant l'auxiliaire, « pas » ou « jamais » après ; "
                           "les erreurs de place de la négation, écrites par la règle.",
            "sources": PROJET,
            "proprietes": {"affirmative": "texte", "negative": "texte", "erreurs": "texte", "adverbe": ["pas", "jamais"],
                           "depuis": ["CM1", "CM2"]},
            "cle": ["affirmative"],
            "lignes": [],
        },
        "interrogations": {
            "description": "Une phrase déclarative et la même question de trois façons : par l'intonation (le point "
                           "d'interrogation), avec « est-ce que », avec l'inversion du sujet (CM1 : « différentes "
                           "réalisations du type interrogatif »).",
            "sources": PROJET,
            "proprietes": {"declarative": "texte", "intonation": "texte", "est_ce_que": "texte", "inversion": "texte",
                           "depuis": ["CM1"]},
            "cle": ["declarative"],
            "lignes": [{"declarative": d, "intonation": i, "est_ce_que": e, "inversion": v, "depuis": "CM1",
                        "source": "projet"} for d, i, e, v in INTERROGATIONS],
        },
        "pronoms": {
            "description": "Un groupe sujet, complément d'objet direct (CM1) ou indirect (CM2), et le pronom personnel "
                           "qui le remplace, avec la phrase réécrite.",
            "sources": PROJET,
            "proprietes": {"phrase": "texte", "groupe": "texte", "fonction": ["sujet", "cod", "coi"], "genre": ["m", "f"],
                           "nombre": ["s", "p"], "pronom": "texte", "avec_le_pronom": "texte", "depuis": ["CM1", "CM2"]},
            "cle": ["phrase", "groupe"],
            "lignes": [{"phrase": ph, "groupe": g, "fonction": f, "genre": ge, "nombre": n, "pronom": pr,
                        "avec_le_pronom": avec, "depuis": d, "source": "projet"}
                       for ph, g, f, ge, n, pr, avec, d in PRONOMS],
        },
    }
    for sujet, aux, deja, participe, reste, adverbe, depuis in NEGATIONS:
        affirmative, juste, erreurs = negation(sujet, aux, deja, participe, reste, adverbe)
        tables["negations"]["lignes"].append({"affirmative": affirmative, "negative": juste, "erreurs": " | ".join(erreurs),
                                              "adverbe": adverbe, "depuis": depuis, "source": "projet"})
    entete = ("# Table de référence (générateur procédural du français, lot 9, étape 9.6 : le CM1 et le CM2), écrite avec\n"
              "# scripts/phrase/construire_phrases_cm.py, puis comparée (verifier_phrases_cm.py).\n"
              "# À relire par l'utilisateur : python -m generateur.procedural.tables relire francais/{nom} --par \"…\"\n")
    for nom, donnees in tables.items():
        texte = entete.format(nom=nom) + yaml.safe_dump(donnees, allow_unicode=True, sort_keys=False, width=120)
        (dossier / "francais" / f"{nom}.yaml").write_text(texte, encoding="utf-8")
        print(f"francais/{nom}.yaml : {len(donnees['lignes'])} lignes")


if __name__ == "__main__":
    ecrire(Path(sys.argv[1]))
