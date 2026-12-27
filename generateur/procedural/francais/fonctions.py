"""Les fonctions dans la phrase, au CM1 et au CM2 (lot 9, étape 9.7 : docs/Generateur-Procedural/lot-9-francais-cm1-cm2.md
§6.5 ; décision 1 du 22/12 : un générateur à part, ses propres tables ; décision 5 : des phrases prototypiques et sans
ambiguïté, la terminologie du programme).

Ce que le programme demande (le français du cycle 3) : au CM1, identifier le verbe conjugué, le groupe sujet et sa sorte
(un pronom personnel, un groupe nominal, plusieurs noms), distinguer le complément d'objet du complément circonstanciel,
le COD du COI « dans des phrases prototypiques sans ambigüité », identifier les groupes circonstanciels « sans les
distinguer » ; le groupe nominal : sa construction, son nom noyau, l'épithète. Au CM2, en plus : le sujet inversé,
l'attribut du sujet, les compléments circonstanciels de temps, de lieu, de cause ; le complément du nom ; l'épithète et
l'attribut ; la phrase simple et la phrase complexe, par ses verbes conjugués. Les phrases et leurs groupes se lisent dans
les tables `francais/fonctions`, `groupes_nominaux` et `phrases_complexes`, relues par l'enseignant.
"""

import random

from generateur.procedural import Precision, Retirer, Squelette, distracteurs, tables
from generateur.procedural.francais import avant_ou_egale, une

NOM, TITRE, NOTION, NIVEAU = "fonctions", "Les fonctions", "fonctions dans la phrase", "CM1"
MATIERE, NIVEAUX = "francais", ("CM1", "CM2")
MOTS_CLES = ("fonction", "fonctions", "sujet", "complement d'objet", "complements d'objet", "cod", "coi",
             "complement circonstanciel", "complements circonstanciels", "groupe circonstanciel", "groupes circonstanciels",
             "attribut", "nom noyau", "noyau", "epithete", "complement du nom", "complements du nom", "expansion",
             "structure du groupe nominal", "constituants du groupe nominal", "analyser le groupe nominal", "groupe sujet",
             "groupe verbal", "phrase complexe", "phrases complexes", "phrase simple et", "verbe conjugue", "verbes conjugues",
             "identifier le verbe", "reperer le verbe", "trouver le verbe")
# l'accord du sujet et du verbe, de l'attribut : les accords ; les pronoms : la phrase
EXCLUS = ("accord", "accorder", "pronom")
TABLES = ("fonctions", "groupes_nominaux")
TABLES_PAR_CLASSE = {"CM2": ("phrases_complexes",)}

PRECISIONS = (
    Precision(r"phrases? (?:simples? et (?:les )?)?complexes?|phrases? simples? ou complexes?", "la phrase complexe",
              ("phrase_complexe",)),
    Precision(r"verbes? conjugues?", "le verbe conjugué", ("verbe",)),
    Precision(r"complements? d'objet|\bcod\b|\bcoi\b", "les compléments d'objet", ("fonction",),
              (("fonction", ("cod", "coi")),)),
    Precision(r"complements? circonstanciels?|groupes? circonstanciels?", "les compléments circonstanciels", ("fonction",),
              (("fonction", ("cc_lieu", "cc_temps", "cc_cause")),)),
    Precision(r"attributs?(?: du sujet)?", "l'attribut du sujet", ("fonction", "epithete_attribut"),
              (("fonction", ("attribut",)),)),
    Precision(r"\bsujets? inverses?|groupes? sujets?|\bsujets?\b", "le sujet", ("sujet",)),
    Precision(r"noms? noyaux?|\bnoyau", "le nom noyau", ("noyau",)),
    Precision(r"epithetes?", "l'épithète", ("epithete", "epithete_attribut")),
    Precision(r"complements? du nom|expansions? du nom", "le complément du nom", ("complement_du_nom",)),
    Precision(r"(?:structure|constituants?|construction) du groupe nominal|analyser le groupe nominal|groupes? nomina(?:l|ux)",
              "le groupe nominal", ("structure_gn", "noyau", "epithete", "complement_du_nom")),
)

# les fonctions, dites comme le programme : sans les distinguer au CM1, les compléments circonstanciels ; au CM2, de
# temps, de lieu, de cause, et l'attribut du sujet
FONCTIONS = {
    "CM1": {"sujet": "le sujet", "cod": "un complément d'objet direct (COD)", "coi": "un complément d'objet indirect (COI)",
            "cc_lieu": "un complément circonstanciel", "cc_temps": "un complément circonstanciel",
            "cc_cause": "un complément circonstanciel"},
    "CM2": {"sujet": "le sujet", "cod": "un complément d'objet direct (COD)", "coi": "un complément d'objet indirect (COI)",
            "cc_lieu": "un complément circonstanciel de lieu", "cc_temps": "un complément circonstanciel de temps",
            "cc_cause": "un complément circonstanciel de cause", "attribut": "un attribut du sujet"},
}
POURQUOI = {
    "sujet": "c'est lui qui fait l'action ou dont on dit quelque chose ; on le trouve en demandant « qui est-ce qui ? »",
    "cod": "il complète le verbe directement, sans préposition (« quoi ? », « qui ? ») ; on ne peut ni le supprimer ni le "
           "déplacer",
    "coi": "il complète le verbe avec une préposition (« à qui ? », « à quoi ? ») ; on ne peut ni le supprimer ni le déplacer",
    "cc_lieu": "il dit où ; on peut le supprimer ou le déplacer",
    "cc_temps": "il dit quand ; on peut le supprimer ou le déplacer",
    "cc_cause": "il dit pourquoi ; on peut le supprimer ou le déplacer",
    "attribut": "il dit comment est le sujet, après le verbe être (ou sembler, devenir, rester…) ; il s'accorde avec lui",
}
# en toutes lettres : « Dét. + Nom » serait contenu dans « Dét. + Nom + Adj. » (N3) ; la notation du programme dans
# l'explication
CONSTRUCTIONS = {"det_nom": "un déterminant et un nom", "det_nom_adj": "un déterminant, un nom et un adjectif",
                 "det_adj_nom": "un déterminant, un adjectif et un nom",
                 "det_nom_cdn": "un déterminant, un nom et un complément du nom"}
NOTATIONS = {"det_nom": "Dét. + Nom", "det_nom_adj": "Dét. + Nom + Adj.", "det_adj_nom": "Dét. + Adj. + Nom",
             "det_nom_cdn": "Dét. + Nom + complément du nom"}
SORTES_SUJET = {"pronom": "un pronom personnel", "groupe_nominal": "un groupe nominal", "plusieurs_noms": "plusieurs noms"}


def _table(nom: str) -> tables.Table:
    return tables.charger(MATIERE, nom)


def phrases(niveau: str) -> list[dict]:
    return [p for p in _table("fonctions").lignes if avant_ou_egale(niveau, p["depuis"])]


def groupes_de(phrase: dict) -> list[tuple[str, str]]:
    """[(texte du groupe, fonction)…], dans l'ordre de la phrase."""
    return [tuple(g.rsplit("/", 1)) for g in phrase["groupes"].split(" | ")]


def groupes_nominaux(niveau: str, **criteres) -> list[dict]:
    return [g for g in _table("groupes_nominaux").filtrer(**criteres) if avant_ou_egale(niveau, g["depuis"])]


def _au_plus_trois(bonne: str, candidats: list[str]) -> tuple[str, ...]:
    """Trois mauvaises réponses, ou deux quand la phrase (le groupe) n'en offre pas plus : « Ils partent demain. » n'a que
    deux autres groupes ; trois propositions, comme pour les pluriels particuliers du cycle 2."""
    distinctes = {c for c in candidats if c != bonne}
    if len(distinctes) < 2:
        raise Retirer("moins de deux mauvaises réponses")
    return distracteurs(bonne, candidats, min(3, len(distinctes)))


# --- les genres --------------------------------------------------------------------------------------------

TONIQUES = {"je": "moi", "tu": "toi", "il": "lui", "elle": "elle", "nous": "nous", "vous": "vous", "ils": "eux",
            "elles": "elles"}


def encadrement(phrase: dict, sujet: str, verbe: str) -> str:
    """« Ce sont les élèves qui écoutent », « C'est moi qui mange », « C'est le ciel qui est bleu » : le sujet encadré par
    « c'est … qui » (critère de fin du lot 9 : « Qui est-ce qui écoutent ? » recopiait le verbe pluriel)."""
    if phrase["sorte_sujet"] == "pronom":
        groupe = TONIQUES[sujet.lower()]
    else:
        groupe = sujet[0].lower() + sujet[1:]
    pluriel = verbe.split()[0].endswith("nt") and groupe not in ("nous", "vous")
    attribut = [t for t, f in groupes_de(phrase) if f == "attribut"]
    return f"{'Ce sont' if pluriel else 'C’est'} {groupe} qui {' '.join([verbe, *attribut])}".replace("’", "'")


def sujet(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """« Quel est le sujet du verbe « aboie » dans « Le petit chien de ma voisine aboie le soir. » ? » → Le petit chien de
    ma voisine ; les mauvaises réponses : les autres groupes de la phrase et le verbe (jamais une partie du sujet, « ma
    voisine » : elle serait dans la bonne réponse, N3). Au CM2, le sujet peut être inversé (« Dans la cour jouent les
    enfants. »)."""
    p = une(rng, phrases(niveau))
    groupes = groupes_de(p)
    bon = next(t for t, f in groupes if f == "sujet")
    verbe = next(t for t, f in groupes if f == "verbe")
    autres = [t for t, f in groupes if f not in ("sujet", "verbe")]
    inverse = [f for _, f in groupes].index("sujet") > [f for _, f in groupes].index("verbe")
    sorte = SORTES_SUJET[p["sorte_sujet"]]
    return Squelette(
        genre=f"{NOM}.sujet",
        enonce=f"Quel est le sujet du verbe « {verbe} » dans « {p['phrase']} » ?",
        reponse=bon,
        distracteurs=_au_plus_trois(bon, autres + [verbe]),
        explication=(f"On peut l'encadrer : « {encadrement(p, bon, verbe)} ». « {bon} » est le sujet ({sorte}"
                     + (f", son nom noyau : {p['noyau_sujet']}" if p["sorte_sujet"] == "groupe_nominal" else "")
                     + (") ; il est placé après le verbe : c'est un sujet inversé." if inverse else ").")),
        cle=("sujet", p["phrase"]),
    )


def verbe(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """« Quel est le verbe conjugué dans « Les vaches broutent dans le pré. » ? » → broutent ; les mauvaises réponses : le
    nom noyau des autres groupes (vaches, pré)."""
    p = une(rng, phrases(niveau))
    groupes = groupes_de(p)
    bon = next(t for t, f in groupes if f == "verbe")
    autres = [t.split()[-1].split("'")[-1] for t, f in groupes if f != "verbe"]
    if len(set(autres) - {bon}) < 2:
        raise Retirer("pas assez d'autres mots")
    return Squelette(
        genre=f"{NOM}.verbe",
        enonce=f"Quel est le verbe conjugué dans « {p['phrase']} » ?",
        reponse=bon, distracteurs=_au_plus_trois(bon, autres),
        explication=(f"« {bon} » change avec le temps (hier, demain) et avec la personne : c'est le verbe conjugué de la "
                     "phrase."),
        cle=("verbe", p["phrase"]),
    )


def fonction(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Dans « Elle range ses livres dans son sac. », quelle est la fonction de « dans son sac » ? » → un complément
    circonstanciel (au CM2 : de lieu) ; les mauvaises réponses : d'autres fonctions de la classe. Jamais le verbe."""
    libelles = FONCTIONS[niveau]
    voulues = (criteres or {}).get("fonction", tuple(libelles))
    candidats = [(p, t, f) for p in phrases(niveau) for t, f in groupes_de(p) if f in libelles and f in voulues]
    p, groupe, sa_fonction = une(rng, candidats)
    bonne = libelles[sa_fonction]
    autres = list(dict.fromkeys(v for v in libelles.values() if v != bonne))
    rng.shuffle(autres)
    return Squelette(
        genre=f"{NOM}.fonction",
        enonce=f"Dans « {p['phrase']} », quelle est la fonction de « {groupe} » ?",
        reponse=bonne, distracteurs=distracteurs(bonne, autres),
        explication=f"« {groupe} » : {POURQUOI[sa_fonction]} : c'est {bonne}.",
        cle=("fonction", p["phrase"], groupe),
    )


def structure_gn(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """« Comment est construit le groupe nominal « un petit chien » ? » → un déterminant, un adjectif et un nom ; les
    mauvaises réponses : les autres constructions de la classe (le complément du nom au CM2)."""
    g = une(rng, groupes_nominaux(niveau))
    possibles = [c for c in CONSTRUCTIONS if niveau == "CM2" or c != "det_nom_cdn"]
    bonne = CONSTRUCTIONS[g["construction"]]
    return Squelette(
        genre=f"{NOM}.structure_gn",
        enonce=f"Comment est construit le groupe nominal « {g['groupe']} » ?",
        reponse=bonne,
        distracteurs=tuple(CONSTRUCTIONS[c] for c in possibles if c != g["construction"]),
        explication=f"« {g['groupe']} » : {bonne} ({NOTATIONS[g['construction']]}) ; son nom noyau est « {g['noyau']} ».",
        cle=("structure_gn", g["groupe"]),
    )


def noyau(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """« Quel est le nom noyau du groupe nominal « la maison de ma tante » ? » → maison ; les mauvaises réponses : les
    autres mots du groupe (le nom du complément du nom, l'adjectif, le déterminant). Pas de groupe d'un seul nom."""
    g = une(rng, [x for x in groupes_nominaux(niveau) if x["construction"] != "det_nom"])
    mots = [m.split("'")[-1] for m in g["groupe"].split()]
    autres = [m for m in mots if m != g["noyau"] and m not in ("de", "du", "aux", "à", "en")]
    autres.sort(key=lambda m: m in ("le", "la", "les", "un", "une", "des", "mon", "ma", "ces", "ce"))
    return Squelette(
        genre=f"{NOM}.noyau",
        enonce=f"Quel est le nom noyau du groupe nominal « {g['groupe']} » ?",
        reponse=g["noyau"], distracteurs=_au_plus_trois(g["noyau"], autres),
        explication=(f"Dans « {g['groupe']} », le nom principal, celui que les autres mots complètent, est « {g['noyau']} » : "
                     "c'est le nom noyau ; c'est lui qui donne son genre et son nombre au groupe."),
        cle=("noyau", g["groupe"]),
    )


def epithete(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """« Dans le groupe nominal « un chat noir », quel mot est épithète ? » → noir ; les mauvaises réponses : les autres
    mots du groupe."""
    g = une(rng, [x for x in groupes_nominaux(niveau) if x["epithete"] != "—"])
    autres = [m for m in g["groupe"].split() if m != g["epithete"]]
    return Squelette(
        genre=f"{NOM}.epithete",
        enonce=f"Dans le groupe nominal « {g['groupe']} », quel mot est épithète ?",
        reponse=g["epithete"], distracteurs=_au_plus_trois(g["epithete"], autres),
        explication=(f"« {g['epithete']} » est un adjectif placé à côté du nom « {g['noyau']} », dans le groupe nominal : "
                     "il est épithète du nom."),
        cle=("epithete", g["groupe"]),
    )


FORMULES_CDN = ("Quel groupe nominal contient un complément du nom ?", "Lequel de ces groupes a un complément du nom ?",
                "Dans quel groupe le nom est-il complété par un complément du nom ?",
                "Trouve le groupe nominal avec un complément du nom.", "Quel groupe a une expansion introduite par une "
                "préposition ?", "Lequel de ces groupes nominaux a un complément du nom ?")


def complement_du_nom(rng: random.Random, niveau: str = "CM2") -> Squelette:
    """Deux questions :
    - « Dans le groupe nominal « la maison de ma tante », quel est le complément du nom ? » → de ma tante ; les mauvaises
      réponses : le déterminant et le nom (« la maison »), le nom seul (« maison ») ;
    - « Quel groupe nominal contient un complément du nom ? » → la maison de ma tante ; les mauvaises réponses : trois
      groupes sans complément du nom ; chaque formulation une seule fois par exercice (la clé), pour que deux énoncés ne
      se répètent pas."""
    g = une(rng, groupes_nominaux(niveau, construction="det_nom_cdn"))
    explication = (f"Dans « {g['groupe']} », « {g['complement_du_nom']} » complète le nom « {g['noyau']} » ; il est "
                   "introduit par une préposition : c'est un complément du nom.")
    if rng.random() < 0.6:
        avant = g["groupe"][: g["groupe"].index(g["complement_du_nom"])].strip()
        return Squelette(
            genre=f"{NOM}.complement_du_nom",
            enonce=f"Dans le groupe nominal « {g['groupe']} », quel est le complément du nom ?",
            reponse=g["complement_du_nom"], distracteurs=_au_plus_trois(g["complement_du_nom"], [avant, g["noyau"]]),
            explication=explication, cle=("complement_du_nom", g["groupe"]),
        )
    # jamais un groupe contenu dans la bonne réponse (« le chat » face à « le chat de la voisine » : N3)
    sans = [x["groupe"] for x in groupes_nominaux(niveau) if x["construction"] != "det_nom_cdn"
            and x["groupe"] not in g["groupe"] and x["noyau"] != g["noyau"]]
    enonce = rng.choice(FORMULES_CDN)
    return Squelette(
        genre=f"{NOM}.complement_du_nom", enonce=enonce, reponse=g["groupe"], distracteurs=tuple(rng.sample(sans, 3)),
        explication=explication, cle=("complement_du_nom", enonce),
    )


EPITHETE_OU_ATTRIBUT = ("attribut du sujet", "épithète du nom", "complément du nom", "complément d'objet direct")


def epithete_attribut(rng: random.Random, niveau: str = "CM2", criteres: dict | None = None) -> Squelette:
    """« Dans « Le ciel est bleu. », le mot « bleu » est : » → un attribut du sujet ; « Dans « un ciel gris », le mot
    « gris » est : » → un épithète du nom (le programme du CM2 : « Différencier épithète et attribut du sujet »)."""
    attribut = (criteres or {}).get("fonction") == ("attribut",) or rng.random() < 0.5
    if attribut:
        p = une(rng, [x for x in phrases(niveau) if any(f == "attribut" for _, f in groupes_de(x))])
        mot = next(t for t, f in groupes_de(p) if f == "attribut")
        texte, bonne = p["phrase"], EPITHETE_OU_ATTRIBUT[0]
        pourquoi = f"il est séparé du sujet par le verbe « {next(t for t, f in groupes_de(p) if f == 'verbe')} »"
    else:
        g = une(rng, [x for x in groupes_nominaux(niveau) if x["epithete"] != "—"])
        mot, texte, bonne = g["epithete"], g["groupe"], EPITHETE_OU_ATTRIBUT[1]
        pourquoi = f"il est placé à côté du nom « {g['noyau']} », sans verbe entre eux"
    return Squelette(
        genre=f"{NOM}.epithete_attribut",
        enonce=f"Dans « {texte} », le mot « {mot} » est :",
        reponse=bonne, distracteurs=tuple(x for x in EPITHETE_OU_ATTRIBUT if x != bonne),
        explication=f"« {mot} » est un adjectif ; {pourquoi} : il est {bonne}.",
        cle=("epithete_attribut", texte, mot),
    )


SORTES_PHRASE = ("simple : un seul verbe conjugué", "complexe : deux verbes conjugués", "complexe : trois verbes conjugués",
                 "simple : aucun verbe conjugué")


def phrase_complexe(rng: random.Random, niveau: str = "CM2") -> Squelette:
    """« La phrase « Le chat dort et le chien joue. » est : » → complexe : deux verbes conjugués ; un infinitif ne compte
    pas (« Les enfants veulent jouer dehors. » : simple)."""
    p = une(rng, _table("phrases_complexes").lignes)
    verbes = [v.strip() for v in p["verbes_conjugues"].split("|")]
    bonne = SORTES_PHRASE[0] if len(verbes) == 1 else SORTES_PHRASE[1] if len(verbes) == 2 else SORTES_PHRASE[2]
    infinitif = " (un verbe à l'infinitif n'est pas conjugué)" if p["sorte"] == "simple" and any(
        m.endswith(("er", "ir", "re")) and m not in verbes for m in p["phrase"].rstrip(".").split()[1:]) else ""
    return Squelette(
        genre=f"{NOM}.phrase_complexe",
        enonce=f"La phrase « {p['phrase']} » est :",
        reponse=bonne, distracteurs=tuple(x for x in SORTES_PHRASE if x != bonne),
        explication=(f"Ses verbes conjugués : {', '.join(verbes)}{infinitif} ; une phrase simple n'en a qu'un, une phrase "
                     f"complexe en a plusieurs : elle est {p['sorte']}."),
        cle=("phrase_complexe", p["phrase"]),
    )


GENRES = (sujet, verbe, fonction, structure_gn, noyau, epithete, complement_du_nom, epithete_attribut, phrase_complexe)
CLASSES_DU_GENRE = {"sujet": NIVEAUX, "verbe": NIVEAUX, "fonction": NIVEAUX, "structure_gn": NIVEAUX, "noyau": NIVEAUX,
                    "epithete": NIVEAUX, "complement_du_nom": ("CM2",), "epithete_attribut": ("CM2",),
                    "phrase_complexe": ("CM2",)}
_ATTENDUS = {
    "sujet": {"CM1": ("phrase-simple.02", "phrase-simple.03", "accord-sujet-verbe.01"),
              "CM2": ("phrase-simple.01", "phrase-simple.02", "accord-sujet-verbe.01")},
    "verbe": {"CM1": ("phrase-simple.01",), "CM2": ("phrase-simple.03",)},
    "fonction": {"CM1": ("phrase-simple.04", "phrase-simple.05", "phrase-simple.06", "nature-fonction.01"),
                 "CM2": ("phrase-simple.03", "phrase-simple.04", "phrase-simple.05", "phrase-simple.06",
                         "nature-fonction.01", "nature-fonction.02")},
    "structure_gn": {"CM1": ("groupe-nominal.01",), "CM2": ("groupe-nominal.01",)},
    "noyau": {"CM1": ("groupe-nominal.02", "accords-gn.02"), "CM2": ("groupe-nominal.01",)},
    "epithete": {"CM1": ("groupe-nominal.03",), "CM2": ("groupe-nominal.03",)},
    "complement_du_nom": {"CM2": ("groupe-nominal.02",)},
    "epithete_attribut": {"CM2": ("groupe-nominal.03", "phrase-simple.04")},
    "phrase_complexe": {"CM2": ("phrase-complexe.01",)},
}
ATTENDUS = {g: {c: tuple(f"francais.{c.lower()}.{o}" for o in objectifs) for c, objectifs in classes.items()}
            for g, classes in _ATTENDUS.items()}
