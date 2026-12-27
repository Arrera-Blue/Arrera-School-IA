"""La phrase, du CP au CM2 (lot 1, étape 1.3 : docs/Generateur-Procedural/lot-1-francais.md §5 ; le CM1 et le CM2 : lot 9,
étape 9.6, docs/Generateur-Procedural/lot-9-francais-cm1-cm2.md).

Ce que le programme demande (« Se repérer dans la phrase simple ») : les trois types de phrases à partir de la
ponctuation (CP .03, CE1 .02, CE2 .02) ; les formes négative et exclamative (CP .04, CE1 .03, CE2 .03) ; les classes de
mots : noms, verbes, déterminants, adjectifs, pronoms personnels au CP (.05), le nom propre en plus au CE1 (.04),
l'adverbe au CE2 (.04) ; la ponctuation de fin de phrase au CE2 (.05). Les phrases et la nature de chacun de leurs mots
se lisent dans la table `francais/phrases`, relue par l'enseignant ; on ne demande jamais la nature d'un mot hors du
programme de la classe (« ne », « où ») ni d'un mot qui revient deux fois dans la phrase.

Au CM1 et au CM2 (le programme du cycle 3), la nature est plus fine (l'article défini ou indéfini, le déterminant
possessif ou démonstratif, le pronom personnel sujet ou complément, la conjonction de coordination ; au CM2, la
préposition et la conjonction de subordination), lue dans la table `francais/phrases_cm` ; trois genres en plus : la forme
négative d'un temps composé (`negations`), les façons de poser une question (`interrogations`), le pronom qui remplace un
groupe (`pronoms`). Ces tables sont à part : celle du cycle 2 ne change pas.
"""

import random

from generateur.procedural import Precision, Retirer, Squelette, distracteurs, tables
from generateur.procedural.francais import CYCLE_2, ECOLE, avant_ou_egale, une

NOM, TITRE, NOTION, NIVEAU = "phrase", "La phrase", "phrase", "CE1"
MATIERE, NIVEAUX = "francais", ECOLE  # NIVEAU : la classe par défaut ; NIVEAUX : celles où il s'applique
MOTS_CLES = ("type de phrase", "types de phrases", "phrase declarative", "phrase interrogative", "phrase imperative",
             "phrases declaratives", "phrases interrogatives", "phrases imperatives", "exclamative", "forme negative",
             "formes negative", "phrase negative", "nature des mots", "nature d'un mot", "classe de mots",
             "classes de mots", "classe grammaticale", "classes grammaticales", "ponctuation", "point d'interrogation",
             "point d'exclamation",
             # le CM1 et le CM2
             "pronom personnel", "pronoms personnels", "conjonction", "conjonctions", "preposition", "prepositions",
             "adverbe", "adverbes", "articles definis", "article defini", "articles indefinis", "article indefini",
             "forme interrogative", "interrogation", "est-ce que", "inversion du sujet", "transformer une phrase",
             "transformer des phrases", "verbe ou nom", "nom ou verbe", "negation")
TABLES = ("phrases",)
_TABLES_CM = ("phrases_cm", "negations", "interrogations", "pronoms")
TABLES_PAR_CLASSE = {"CM1": _TABLES_CM, "CM2": _TABLES_CM}
# les notions précises, de la plus précise à la plus générale (« le point d'exclamation » est la ponctuation, pas la
# phrase exclamative) ; la négation se reconnaît en cherchant la phrase négative, ou la seule qui ne l'est pas
PRECISIONS = (
    # le CM1 et le CM2 : une classe de mots précise (la nature, ses critères), les pronoms, l'interrogation, la négation
    # d'un temps composé
    Precision(r"conjonctions? de coordination", "les conjonctions de coordination", ("nature",),
              (("nature", ("conjonction_coordination",)),)),
    Precision(r"conjonctions? de subordination", "les conjonctions de subordination", ("nature",),
              (("nature", ("conjonction_subordination",)),)),
    Precision(r"\bconjonctions?", "les conjonctions", ("nature",),
              (("nature", ("conjonction_coordination", "conjonction_subordination")),)),
    Precision(r"\bprepositions?", "les prépositions", ("nature",), (("nature", ("preposition",)),)),
    Precision(r"\badverbes?", "les adverbes", ("nature",), (("nature", ("adverbe",)),)),
    Precision(r"\barticles? (?:definis?|indefinis?)(?: et (?:les )?(?:definis?|indefinis?))?|\barticles?\b", "les articles",
              ("nature",), (("nature", ("article_defini", "article_indefini")),)),
    Precision(r"verbe ou (?:un )?nom|nom ou (?:un )?verbe", "un verbe ou un nom", ("nature",), (("nature", ("verbe", "nom")),)),
    # « les pronoms personnels COD et COI » : les compléments seuls (critère de fin du lot 9)
    Precision(r"pronoms? (?:personnels? )?(?:complements?(?: d'objet)?|cod|coi)\b(?:,? (?:et|ou) (?:cod|coi)\b)?",
              "les pronoms compléments", ("pronom",), (("fonction", ("cod", "coi")),)),
    Precision(r"pronoms? personnels?|\bpronoms?\b", "les pronoms personnels", ("pronom",)),
    Precision(r"forme interrogative|\binterrogation|est-ce que|inversion du sujet|poser une question", "l'interrogation",
              ("interrogation",)),
    Precision(r"transformer (?:une |la |des |les )?phrases?|negation des temps composes|temps composes? a la forme negative",
              "transformer une phrase", ("negation_cm",)),
    # du CP au CE2
    Precision(r"ponctuation|point d'interrogation|point d'exclamation|signes? de fin", "la ponctuation", ("ponctuation",)),
    Precision(r"formes? negatives?|phrases? negatives?|\bnegation", "la forme négative", ("forme", "negation_cm"),
              (("forme", ("negative", "affirmative")),)),
    Precision(r"formes? affirmatives?|phrases? affirmatives?", "la forme affirmative", ("forme",),
              (("forme", ("affirmative", "negative")),)),
    Precision(r"exclamati", "la phrase exclamative", ("forme",), (("forme", ("exclamative",)),)),
    Precision(r"types? de phrases?|declarative|interrogative|imperative", "les types de phrases", ("type_de_phrase",)),
    Precision(r"\bnature|classes? (?:de|des) mots|classes? grammaticales?", "la nature des mots", ("nature",)),
    Precision(r"formes? de (?:la )?phrases?", "les formes de phrases", ("forme",)),
)

# les classes de mots du programme, classe par classe (le nom propre au CE1, l'adverbe au CE2)
LIBELLES = {
    "CP": {"determinant": "un déterminant", "nom": "un nom", "adjectif": "un adjectif", "verbe": "un verbe",
           "pronom": "un pronom"},
    "CE1": {"determinant": "un déterminant", "nom": "un nom commun", "nom_propre": "un nom propre",
            "adjectif": "un adjectif", "verbe": "un verbe", "pronom": "un pronom personnel"},
}
LIBELLES["CE2"] = {**LIBELLES["CE1"], "adverbe": "un adverbe"}
# le CM1 et le CM2 : les natures de leur table (`phrases_cm`)
LIBELLES["CM1"] = {"article_defini": "un article défini", "article_indefini": "un article indéfini",
                   "determinant_possessif": "un déterminant possessif", "determinant_demonstratif": "un déterminant démonstratif",
                   "nom": "un nom commun", "nom_propre": "un nom propre", "adjectif": "un adjectif", "verbe": "un verbe",
                   "pronom_sujet": "un pronom personnel sujet", "pronom_complement": "un pronom personnel complément",
                   "adverbe": "un adverbe", "conjonction_coordination": "une conjonction de coordination"}
LIBELLES["CM2"] = {**LIBELLES["CM1"], "preposition": "une préposition",
                   "conjonction_subordination": "une conjonction de subordination"}
# pourquoi ; l'explication finit par le libellé de la classe (« un nom commun » au CE1, « un nom » au CP)
POURQUOI = {
    "determinant": "présente un nom",
    "nom": "désigne une personne, un animal ou une chose (on peut mettre « le » ou « un » devant)",
    "nom_propre": "commence par une majuscule et désigne un lieu précis",
    "adjectif": "dit comment est le nom qu'il accompagne",
    "verbe": "change avec le temps (hier, demain) et avec la personne",
    "pronom": "dit qui fait l'action (je, tu, il, elle, nous, vous, ils, elles)",
    "adverbe": "précise le verbe (comment, quand, où) et ne s'accorde jamais",
    # le CM1 et le CM2
    "article_defini": "présente un nom que l'on connaît déjà (le, la, l', les)",
    "article_indefini": "présente un nom que l'on ne connaît pas encore (un, une, des)",
    "determinant_possessif": "présente un nom en disant à qui il est (mon, ton, son, notre, votre, leur…)",
    "determinant_demonstratif": "présente un nom que l'on montre (ce, cet, cette, ces)",
    "pronom_sujet": "remplace un nom et dit qui fait l'action (je, tu, il, elle, nous, vous, ils, elles)",
    "pronom_complement": "remplace un nom complément du verbe (me, te, le, la, les, lui, leur, nous, vous)",
    "conjonction_coordination": "relie deux mots ou deux groupes de même rôle (mais, ou, et, donc, or, ni, car)",
    "conjonction_subordination": "introduit une proposition qui dépend d'une autre (quand, lorsque, si, comme, puisque)",
    "preposition": "introduit un groupe de mots (à, dans, sous, pendant, avec…) et ne varie jamais",
}
TYPES = {"declarative": "déclarative", "interrogative": "interrogative", "imperative": "impérative"}
POURQUOI_TYPE = {
    "declarative": "dit quelque chose et se termine par un point : elle est déclarative",
    "interrogative": "pose une question et se termine par un point d'interrogation : elle est interrogative",
    "imperative": "donne un ordre ; le verbe n'a pas de sujet écrit : elle est impérative",
}
SIGNES = {".": "le point (.)", "?": "le point d'interrogation (?)", "!": "le point d'exclamation (!)"}
# plusieurs formulations : deux questions d'un exercice n'ont jamais le même énoncé (N3 le refuserait)
FORMULES_FORME = {
    # neuf chacune : une notion seule (« la forme négative » : la négative et l'affirmative) doit pouvoir donner 15
    # questions différentes (critère de fin du lot 1 : six n'en donnaient que 12)
    "negative": ("Quelle phrase est à la forme négative ?", "Laquelle de ces phrases est négative ?",
                 "Trouve la phrase à la forme négative.", "Quelle phrase contient une négation ?",
                 "Une seule phrase est négative : laquelle ?", "Quelle phrase est écrite à la forme négative ?",
                 "Parmi ces phrases, laquelle est négative ?", "Choisis la phrase à la forme négative.",
                 "Repère la phrase négative."),
    "affirmative": ("Quelle phrase est à la forme affirmative ?", "Laquelle de ces phrases est affirmative ?",
                    "Trouve la phrase à la forme affirmative.", "Quelle phrase n'est pas négative ?",
                    "Une seule phrase est affirmative : laquelle ?", "Quelle phrase est écrite à la forme affirmative ?",
                    "Parmi ces phrases, laquelle est affirmative ?", "Choisis la phrase à la forme affirmative.",
                    "Repère la phrase affirmative."),
    "exclamative": ("Quelle phrase est exclamative ?", "Laquelle de ces phrases est exclamative ?",
                    "Trouve la phrase exclamative.", "Quelle phrase exprime une émotion ?",
                    "Une seule phrase est exclamative : laquelle ?", "Quelle phrase se dit avec une émotion ?",
                    "Parmi ces phrases, laquelle est exclamative ?", "Choisis la phrase exclamative.",
                    "Repère la phrase exclamative."),
}


def au_cm(niveau: str) -> bool:
    return niveau in ("CM1", "CM2")


def phrases(niveau: str, **criteres) -> list[dict]:
    """Celles du cycle 2, et au CM1 et au CM2 celles de leur table."""
    noms = ("phrases", "phrases_cm") if au_cm(niveau) else ("phrases",)
    return [p for nom in noms for p in tables.charger(MATIERE, nom).filtrer(**criteres)
            if avant_ou_egale(niveau, p["depuis"])]


def mots(phrase: dict) -> list[tuple[str, str]]:
    """[(mot, nature)…], sans le signe final."""
    return [tuple(j.split("/")) for j in phrase["mots"].split() if "/" in j]


def sans_signe(phrase: dict) -> str:
    return phrase["phrase"].rstrip(" .?!")


# --- les genres --------------------------------------------------------------------------------------------

def type_de_phrase(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """« Quel type de phrase : « Range ta chambre. » ? » → impérative ; les mauvaises réponses : les deux autres types.
    Pas de phrase exclamative (« Quel beau jardin ! » : une forme, pour le programme). Le type est tiré d'abord, puis une
    phrase de ce type : sinon la déclarative, la plus fréquente de la table, était la réponse 5 fois sur 5."""
    p = une(rng, phrases(niveau, exclamative="non", type=rng.choice(sorted(TYPES))))
    return Squelette(
        genre=f"{NOM}.type_de_phrase",
        enonce=f"Quel type de phrase : « {p['phrase']} » ?",
        reponse=TYPES[p["type"]],
        distracteurs=tuple(v for k, v in TYPES.items() if k != p["type"]),
        explication=f"« {p['phrase']} » {POURQUOI_TYPE[p['type']]}.",
        cle=("type_de_phrase", p["phrase"]),
    )


def forme(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Quelle phrase est à la forme négative ? » → Je ne mange pas. ; trois phrases affirmatives (ou l'inverse) ; ou
    « Quelle phrase est exclamative ? ». Au CP, pour la négation, seulement des phrases déclaratives sans exclamation :
    la négation seule les distingue (« Tu aimes les bonbons ? », affirmative, troublait). `criteres` : {"forme":
    (…)}, les formes cherchées (une notion précise : « la phrase négative »)."""
    cherche = une(rng, [c for c in FORMULES_FORME if c in (criteres or {}).get("forme", (c,))])
    oui = {"negative": {"negative": "oui"}, "affirmative": {"negative": "non"}, "exclamative": {"exclamative": "oui"}}
    non = {"negative": {"negative": "non"}, "affirmative": {"negative": "oui"}, "exclamative": {"exclamative": "non"}}
    simples = {"type": "declarative", "exclamative": "non"} if niveau == "CP" and cherche != "exclamative" else {}
    bonne = rng.choice(phrases(niveau, **oui[cherche], **simples))
    if au_cm(niveau):
        # au CM, des phrases de toutes longueurs (celles du CM sont plus longues) : les mauvaises réponses sont choisies
        # parmi celles de longueur voisine, pour que la bonne ne se trahisse pas (N3)
        candidates = phrases(niveau, **non[cherche], **simples)
        rng.shuffle(candidates)
        candidates.sort(key=lambda p: abs(len(p["phrase"].split()) - len(bonne["phrase"].split())))
        fausses = candidates[:3]
    else:
        fausses = rng.sample(phrases(niveau, **non[cherche], **simples), 3)
    enonce = rng.choice(FORMULES_FORME[cherche])
    if cherche == "negative":
        negation = [m for m, n in mots(bonne) if n == "negation"]
        explication = (f"Dans « {bonne['phrase']} », les mots « {negation[0]} … {negation[-1]} » entourent le verbe : "
                       "la phrase est à la forme négative.")
    elif cherche == "affirmative":
        explication = (f"« {bonne['phrase']} » n'a pas de « ne … pas » : elle est à la forme affirmative ; les autres "
                       "phrases sont négatives.")
    else:
        explication = (f"« {bonne['phrase']} » exprime une émotion et se termine par un point d'exclamation : elle est "
                       "exclamative.")
    return Squelette(
        genre=f"{NOM}.forme",
        enonce=enonce,
        reponse=bonne["phrase"],
        distracteurs=tuple(p["phrase"] for p in fausses),
        explication=explication,
        cle=("forme", enonce),
    )


def nature(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Dans « Le petit chat dort. », le mot « petit » est : » → un adjectif ; les mauvaises réponses : d'autres classes
    de mots du programme de la classe. (« quelle est la nature de… » dépassait 12 mots avec une phrase de 6.) La classe
    de mots est tirée d'abord, puis un mot de cette classe : sinon le verbe, présent dans chaque phrase, revenait 7
    fois sur 10."""
    libelles = LIBELLES[niveau]
    voulues = [n for n in sorted(libelles) if n in (criteres or {}).get("nature", (n,))]
    sa_nature = une(rng, voulues)
    # au CM, la table du CM seule : ses natures sont plus fines que celles du cycle 2 (« un déterminant »)
    sources = [p for p in phrases(niveau) if p in tables.charger(MATIERE, "phrases_cm").lignes] if au_cm(niveau) \
        else phrases(niveau)
    candidats = [(p, m) for p in sources for m, n in mots(p) if n == sa_nature
                 and sum(x.lower() == m.lower() for x, _ in mots(p)) == 1]
    if not candidats:
        raise Retirer("aucun mot de cette classe dans les phrases de la classe")
    p, mot = rng.choice(candidats)
    mot = mot.lstrip("-")  # « Veux-tu » : le mot « tu »
    autres = [v for k, v in libelles.items() if k != sa_nature]
    rng.shuffle(autres)
    return Squelette(
        genre=f"{NOM}.nature",
        enonce=f"Dans « {p['phrase']} », le mot « {mot} » est :",
        reponse=libelles[sa_nature],
        distracteurs=distracteurs(libelles[sa_nature], autres),
        explication=f"Dans cette phrase, « {mot} » {POURQUOI[sa_nature]} : c'est {libelles[sa_nature]}.",
        cle=("nature", p["phrase"], mot),
    )


def ponctuation(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """« Quel signe termine cette phrase : « Où est le chat … » ? » → le point d'interrogation ; seulement les phrases
    dont le signe est imposé par un mot (« Où », « Quel ») : « Il fait beau » irait avec un point ou un point
    d'exclamation."""
    p = rng.choice(phrases(niveau, signe_impose="oui"))
    signe = p["phrase"][-1]
    indice = next(m for m, n in mots(p) if n in ("interrogatif", "exclamatif", "determinant"))
    pourquoi = ("pose une question : la phrase se termine par un point d'interrogation" if signe == "?"
                else "marque une exclamation (une émotion) : la phrase se termine par un point d'exclamation")
    return Squelette(
        genre=f"{NOM}.ponctuation",
        enonce=f"Quel signe termine cette phrase : « {sans_signe(p)} … » ?",
        reponse=SIGNES[signe],
        distracteurs=tuple(v for k, v in SIGNES.items() if k != signe),
        explication=f"« {indice} » {pourquoi} (« {p['phrase']} »).",
        cle=("ponctuation", p["phrase"]),
    )


# --- le CM1 et le CM2 -----------------------------------------------------------------------------------

def negation_cm(rng: random.Random, niveau: str = "CM1", criteres: dict | None = None) -> Squelette:
    """« Quelle est la forme négative de : « Le chat a mangé sa pâtée. » ? » → Le chat n'a pas mangé sa pâtée. ; avec « ne
    … jamais » si la phrase dit « déjà ». Les mauvaises réponses : les erreurs de place de la négation (« a ne pas
    mangé », « n'a mangé pas », « ne pas a mangé »), écrites dans la table. Au CM2, le plus-que-parfait en plus."""
    ligne = une(rng, [l for l in tables.charger(MATIERE, "negations").lignes if avant_ou_egale(niveau, l["depuis"])])
    avec = " (avec « ne … jamais »)" if ligne["adverbe"] == "jamais" else ""
    auxiliaire = ligne["negative"].split("'")[1].split()[0] if "n'" in ligne["negative"] else \
        ligne["negative"].split(" ne ")[1].split()[0]
    return Squelette(
        genre=f"{NOM}.negation_cm",
        enonce=f"Quelle est la forme négative{avec} de : « {ligne['affirmative']} » ?",
        reponse=ligne["negative"],
        distracteurs=tuple(e.strip() for e in ligne["erreurs"].split("|")),
        explication=(f"Avec un temps composé, la négation entoure l'auxiliaire « {auxiliaire} » : « ne » (ou « n' » devant "
                     f"une voyelle) avant lui, « {ligne['adverbe']} » juste après : {ligne['negative']}"),
        cle=("negation_cm", ligne["affirmative"]),
    )


TOURNURES = {"intonation": "seulement par l'intonation", "est_ce_que": "avec « est-ce que »",
             "inversion": "avec l'inversion du sujet"}


def interrogation(rng: random.Random, niveau: str = "CM1") -> Squelette:
    """« Comment cette question est-elle posée : « Viens-tu avec nous ? » ? » → avec l'inversion du sujet ; les mauvaises
    réponses : les deux autres façons (avec « est-ce que », seulement par l'intonation). Une seule question montrée :
    quatre versions de la même phrase se recouperaient (N3)."""
    ligne = rng.choice(tables.charger(MATIERE, "interrogations").lignes)
    tournure = rng.choice(tuple(TOURNURES))
    question = ligne[tournure]
    pourquoi = {
        "inversion": "le sujet est placé après le verbe, relié par un trait d'union"
                     + (" (avec un -t- entre deux voyelles)" if "-t-" in question else ""),
        "est_ce_que": "« est-ce que » ouvre la question, sans changer l'ordre des mots",
        "intonation": "l'ordre des mots est celui de la phrase déclarative : seuls le point d'interrogation (à l'écrit) "
                      "et l'intonation (à l'oral) en font une question",
    }[tournure]
    return Squelette(
        genre=f"{NOM}.interrogation",
        enonce=f"Comment cette question est-elle posée : « {question} » ?",
        reponse=TOURNURES[tournure],
        distracteurs=tuple(v for k, v in TOURNURES.items() if k != tournure),
        explication=f"Dans « {question} », {pourquoi}.",
        cle=("interrogation", ligne["declarative"], tournure),
    )


FONCTIONS = {"sujet": "le sujet", "cod": "le complément d'objet direct", "coi": "le complément d'objet indirect"}
PRONOMS_DE = {"sujet": ("il", "elle", "ils", "elles", "nous", "vous"), "cod": ("le", "la", "les", "lui", "leur"),
              "coi": ("lui", "leur", "le", "la", "les")}
GENRE_NOMBRE = {("m", "s"): "masculin singulier", ("f", "s"): "féminin singulier", ("m", "p"): "masculin pluriel",
                ("f", "p"): "féminin pluriel"}


def pronom(rng: random.Random, niveau: str = "CM1", criteres: dict | None = None) -> Squelette:
    """« Quel pronom peut remplacer « les pommes » dans « Nous mangeons les pommes. » ? » → les ; le sujet et le complément
    d'objet direct au CM1, le complément d'objet indirect en plus au CM2. Les mauvaises réponses : d'autres pronoms
    personnels, d'un autre genre, d'un autre nombre ou d'une autre fonction."""
    fonctions = (criteres or {}).get("fonction")
    ligne = une(rng, [l for l in tables.charger(MATIERE, "pronoms").lignes if avant_ou_egale(niveau, l["depuis"])
                      and (not fonctions or l["fonction"] in fonctions)])
    autres = [x for x in PRONOMS_DE[ligne["fonction"]] if x != ligne["pronom"]]
    rng.shuffle(autres)
    return Squelette(
        genre=f"{NOM}.pronom",
        enonce=f"Quel pronom peut remplacer « {ligne['groupe']} » dans « {ligne['phrase']} » ?",
        reponse=ligne["pronom"],
        distracteurs=distracteurs(ligne["pronom"], autres),
        explication=(f"« {ligne['groupe']} » est {FONCTIONS[ligne['fonction']]}, "
                     f"{GENRE_NOMBRE[(ligne['genre'], ligne['nombre'])]} : on le remplace par « {ligne['pronom']} » : "
                     f"{ligne['avec_le_pronom']}"),
        cle=("pronom", ligne["phrase"], ligne["groupe"]),
    )


GENRES = (type_de_phrase, forme, nature, ponctuation, negation_cm, interrogation, pronom)
CM = ("CM1", "CM2")
CLASSES_DU_GENRE = {"type_de_phrase": ECOLE, "forme": ECOLE, "nature": ECOLE, "ponctuation": ("CE2",),
                    "negation_cm": CM, "interrogation": CM, "pronom": CM}
ATTENDUS = {
    "type_de_phrase": {"CP": ("francais.cp.phrase-simple.03",), "CE1": ("francais.ce1.phrase-simple.02",),
                       "CE2": ("francais.ce2.phrase-simple.02",)},
    "forme": {"CP": ("francais.cp.phrase-simple.04",), "CE1": ("francais.ce1.phrase-simple.03",),
              "CE2": ("francais.ce2.phrase-simple.03",)},
    "nature": {"CP": ("francais.cp.phrase-simple.05",), "CE1": ("francais.ce1.phrase-simple.04",),
               "CE2": ("francais.ce2.phrase-simple.04",)},
    "ponctuation": {"CE2": ("francais.ce2.phrase-simple.05",)},
}
# le CM1 et le CM2 (francais-cm1.yaml, francais-cm2.yaml)
_CM_ATTENDUS = {
    "type_de_phrase": {"CM1": ("types-phrases.01",), "CM2": ("types-phrases.01",)},
    "forme": {"CM1": ("types-phrases.02",), "CM2": ("types-phrases.01",)},
    "nature": {"CM1": ("nature-mots.01", "nature-mots.02", "nature-mots.03", "nature-mots.04", "accord-sujet-verbe.05"),
               "CM2": ("nature-mots.01", "nature-mots.02", "nature-mots.03")},
    "negation_cm": {"CM1": ("types-phrases.03", "conjugaison.02"), "CM2": ("conjugaison.04",)},
    "interrogation": {"CM1": ("types-phrases.04", "types-phrases.03"), "CM2": ("types-phrases.01",)},
    "pronom": {"CM1": ("nature-mots.05", "nature-mots.06", "nature-mots.04"),
               "CM2": ("nature-mots.04", "nature-mots.05", "nature-mots.03")},
}
for _genre, _classes in _CM_ATTENDUS.items():
    ATTENDUS.setdefault(_genre, {}).update(
        {c: tuple(f"francais.{c.lower()}.{o}" for o in objectifs) for c, objectifs in _classes.items()})

