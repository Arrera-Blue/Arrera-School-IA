"""Le vocabulaire, du CP au CM2 (lot 1, étape 1.4 : docs/Generateur-Procedural/lot-1-francais.md §6 ; le CM1 et le CM2 :
lot 9, étape 9.8, docs/Generateur-Procedural/lot-9-francais-cm1-cm2.md §6.6).

Ce que le programme demande : l'ordre alphabétique (CP vocabulaire.03) ; synonymes et antonymes (CP relations-mots.03 :
les contraires seulement, décision 6) ; les familles de mots et les dérivés par préfixe (CP relations-mots.01, CE1 .04,
CE2 .05) ; les termes génériques (CP .02, CE1 .01, CE2 .02) ; les niveaux de langue (CP reemployer.03, CE1
relations-mots.02, CE2 .03) ; la lettre muette finale par un mot de la même famille (CP et CE1 orthographe-lexicale.04).
L'ordre alphabétique se calcule (sur les noms déjà relus) ; tout le reste se lit dans des tables relues par
l'enseignant, dont les pièges ont été choisis pour n'être jamais justes (Lexique 3, scripts/vocabulaire/).

Au CM1 et au CM2 (le programme du cycle 3) : les synonymes et les contraires (CM1 relations-mots.02), les relations entre
les mots et la formation des mots par un suffixe (CM1 relations-mots.01, vocabulaire.03 ; CM2 relations-mots.02,
vocabulaire.02), la polysémie (CM2 relations-mots.01), l'orthographe des mots fréquents (CM1 et CM2
orthographe-lexicale.01) ; les contraires, les familles, les préfixes et les lettres muettes du cycle 2 servent aussi.
Les tables du CM sont à part (`synonymes`, `suffixes`, `mots_frequents`, `polysemie`) : celles du cycle 2 ne changent
pas. Jamais deux synonymes parmi les propositions (décision 6 du 22/12) : vérifié avec le Wiktionnaire et le CNRTL.
"""

import random
import unicodedata

from generateur.procedural import Precision, Retirer, Squelette, distracteurs, tables
from generateur.procedural.francais import CYCLE_2, ECOLE, avant_ou_egale, une

NOM, TITRE, NOTION, NIVEAU = "vocabulaire", "Le vocabulaire", "vocabulaire", "CE1"
MATIERE, NIVEAUX = "francais", ECOLE  # NIVEAU : la classe par défaut ; NIVEAUX : celles où il s'applique
MOTS_CLES = ("vocabulaire", "ordre alphabetique", "dictionnaire", "contraire", "antonyme", "famille de mots",
             "familles de mots", "meme famille", "generique", "categorie", "niveau de langue", "niveaux de langue",
             "langage familier", "langage soutenu", "familier", "soutenu", "lettre muette", "lettres muettes",
             "prefixe",
             # le CM1 et le CM2 (lot 9, étape 9.8)
             "synonyme", "synonymes", "synonymie", "antonymie", "polysemie", "polysemique", "plusieurs sens", "suffixe",
             "suffixes", "mots frequents", "mot frequent", "mots invariables", "mots inconnus", "mot inconnu", "formation des mots",
             "relations entre les mots", "orthographe lexicale", "orthographe d'usage", "derivation", "mots derives")
# le vocabulaire d'un thème (« le vocabulaire des émotions », « le champ lexical de la mer ») : un vocabulaire ouvert, sans
# liste fermée à tenir, au modèle (décision 7 du lot 9 ; critère de fin du lot 9)
EXCLUS = ("vocabulaire des ", "vocabulaire du ", "vocabulaire de la ", "vocabulaire de l'", "champ lexical", "champs lexicaux")
TABLES = ("noms", "contraires", "prefixes", "familles", "lettres_muettes", "categories", "niveaux_de_langue")
_TABLES_CM = ("synonymes", "suffixes", "mots_frequents")
TABLES_PAR_CLASSE = {"CM1": _TABLES_CM, "CM2": (*_TABLES_CM, "polysemie")}
# les notions précises, de la plus précise à la plus générale (« les contraires avec un préfixe » : les préfixes seuls)
PRECISIONS = (
    # le CM1 et le CM2 (lot 9, étape 9.8)
    Precision(r"synonym\w* et (?:les |l'|de l')?(?:contraires?|antonym\w*)|(?:contraires?|antonym\w*) et (?:les |la )?synonym\w*",
              "les synonymes et les contraires", ("synonyme", "contraire", "relation")),
    Precision(r"synonym\w*", "les synonymes", ("synonyme",)),
    Precision(r"polysemi\w*|(?:mots? (?:a|de) )?plusieurs sens", "la polysémie", ("polysemie",)),
    Precision(r"suffixes?", "les suffixes", ("suffixe", "suffixe_choix")),
    Precision(r"mots? (?:les plus )?frequents?|mots? invariables?|orthographe (?:lexicale|d'usage|des mots)",
              "l'orthographe des mots fréquents", ("mot_frequent",)),
    Precision(r"mots? inconnus?|formation des mots|derivation|mots? derives?", "la formation des mots",
              ("suffixe", "suffixe_choix", "contraire_prefixe")),
    Precision(r"relations? (?:entre (?:les )?mots|semantiques?|morphologiques?)", "les relations entre les mots",
              ("relation", "synonyme", "contraire", "famille")),
    Precision(r"ordre alphabetique|dictionnaire", "l'ordre alphabétique", ("ordre_alphabetique",)),
    Precision(r"lettres? muettes?|lettres? finales?", "les lettres muettes", ("lettre_muette",)),
    Precision(r"contraires? (?:avec|par|grace a) (?:un |des |les )?prefixes?|prefixes?", "les préfixes",
              ("contraire_prefixe",)),
    Precision(r"contraires?|antonymes?", "les contraires", ("contraire", "contraire_prefixe")),
    Precision(r"familles? de mots|meme famille", "les familles de mots", ("famille",)),
    Precision(r"generiques?|categories?", "les mots génériques", ("generique",)),
    Precision(r"niveaux? de langue|registres? de langue|langage (?:familier|courant|soutenu)|\bfamilier|\bsoutenu",
              "les niveaux de langue", ("niveau_de_langue",)),
)

REGISTRES = ("familier", "courant", "soutenu")


def _table(nom: str) -> tables.Table:
    return tables.charger(MATIERE, nom)


def _de_la_classe(nom: str, niveau: str) -> list[dict]:
    return [l for l in _table(nom).lignes if "depuis" not in l or avant_ou_egale(niveau, l["depuis"])]


def cle_alphabetique(mot: str) -> str:
    """« école » se range comme « ecole », « sœur » comme « soeur »."""
    mot = mot.lower().replace("œ", "oe").replace("æ", "ae")
    return "".join(c for c in unicodedata.normalize("NFD", mot) if not unicodedata.combining(c))


# --- les genres --------------------------------------------------------------------------------------------

def ordre_alphabetique(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """« Quel mot vient en premier dans l'ordre alphabétique ? » ; au CP, quatre mots aux premières lettres
    différentes ; au CE1 et au CE2, la même première lettre (la deuxième, ou plus loin, décide)."""
    noms = [n["nom"] for n in _de_la_classe("noms", niveau)]
    if niveau == "CP":
        par_initiale: dict[str, list[str]] = {}
        for nom in noms:
            par_initiale.setdefault(cle_alphabetique(nom)[0], []).append(nom)
        initiales = rng.sample(sorted(par_initiale), 4)
        mots = [rng.choice(par_initiale[i]) for i in initiales]
    else:
        initiale = rng.choice(sorted({cle_alphabetique(n)[0] for n in noms}))
        meme = [n for n in noms if cle_alphabetique(n)[0] == initiale]
        if len(meme) < 4:
            raise Retirer("pas assez de mots avec cette initiale")
        mots = rng.sample(meme, 4)
    if len({cle_alphabetique(m) for m in mots}) < 4:
        raise Retirer("deux mots se rangent au même endroit")
    sens = rng.choice(("premier", "dernier"))
    ranges = sorted(mots, key=cle_alphabetique)
    bon = ranges[0] if sens == "premier" else ranges[-1]
    # les mots dans l'énoncé : deux questions d'un exercice n'ont jamais le même (N3 le refuserait)
    enonce = f"Dans l'ordre alphabétique, quel mot vient en {sens} : {', '.join(mots)} ?"
    comment = "la première lettre" if niveau == "CP" else "les lettres une à une, après la première, qui est la même"
    return Squelette(
        genre=f"{NOM}.ordre_alphabetique",
        enonce=enonce,
        reponse=bon,
        distracteurs=tuple(m for m in mots if m != bon),
        explication=(f"On compare {comment} : l'ordre alphabétique est {', '.join(ranges)}. « {bon} » vient en {sens}."),
        cle=("ordre_alphabetique", tuple(sorted(mots)), sens),
    )


def contraire(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """« Quel est le contraire de « grand » ? » → petit ; les mauvaises réponses : des mots de la même classe, pris
    dans d'autres champs de sens (jamais un autre mot de la taille, comme « court »)."""
    lignes = _table("contraires").lignes
    l = rng.choice(lignes)
    mot, bon = (l["mot"], l["contraire"]) if rng.random() < 0.5 else (l["contraire"], l["mot"])
    autres = [m for x in lignes if x["classe"] == l["classe"] and x["sens"] != l["sens"]
              for m in (x["mot"], x["contraire"])]
    rng.shuffle(autres)
    if len(autres) < 2:
        raise Retirer("pas assez de mots d'un autre champ")
    return Squelette(
        genre=f"{NOM}.contraire",
        enonce=f"Quel est le contraire de « {mot} » ?",
        reponse=bon,
        distracteurs=distracteurs(bon, autres, min(3, len(autres))),
        explication=f"« {mot} » et « {bon} » ont des sens opposés : ce sont des contraires.",
        cle=("contraire", mot),
        sujet=("contraire", l["mot"]),  # « allumer » puis « éteindre » : la même paire
    )


def contraire_prefixe(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """« Quel préfixe donne le contraire de « possible » ? » → im- ; les préfixes pièges ne font aucun vrai mot avec
    « possible » (vérifié avec Lexique 3 à la construction de la table)."""
    l = rng.choice(_de_la_classe("prefixes", niveau))
    regle = {"im-": " (devant p, b ou m, in- s'écrit im-)", "il-": " (devant l, in- s'écrit il-)",
             "ir-": " (devant r, in- s'écrit ir-)"}.get(l["prefixe"], "")
    return Squelette(
        genre=f"{NOM}.contraire_prefixe",
        enonce=f"Quel préfixe donne le contraire de « {l['mot']} » ?",
        reponse=l["prefixe"],
        distracteurs=tuple(l["pieges"].split()),
        explication=(f"{l['prefixe'][:-1]} + {l['mot']} = {l['contraire']} : c'est le contraire de « {l['mot']} »"
                     f"{regle}."),
        cle=("contraire_prefixe", l["mot"]),
    )


def famille(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """« Quel mot est de la même famille que « dent » ? » → dentiste ; les pièges lui ressemblent sans en être (danse,
    dinde, dans), écrits à la main."""
    l = rng.choice(_de_la_classe("familles", niveau))
    return Squelette(
        genre=f"{NOM}.famille",
        enonce=f"Quel mot est de la même famille que « {l['mot']} » ?",
        reponse=l["parent"],
        distracteurs=tuple(l["pieges"].split()),
        explication=(f"« {l['parent']} » est de la même famille que « {l['mot']} » : un radical commun et un sens lié. "
                     "Les autres mots lui ressemblent seulement par le son ou l'écriture."),
        cle=("famille", l["mot"]),
    )


def generique(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """« Lequel de ces mots est un fruit ? » → pomme (trois mots d'autres catégories) ; ou « Pomme, poire, cerise : ce
    sont des… » → fruits (trois autres termes génériques)."""
    lignes = _table("categories").lignes
    par_categorie: dict[str, list[dict]] = {}
    for l in lignes:
        par_categorie.setdefault(l["categorie"], []).append(l)
    categorie = rng.choice(sorted(par_categorie))
    autres = [c for c in sorted(par_categorie) if c != categorie]
    if rng.random() < 0.5:
        bon = rng.choice(par_categorie[categorie])["mot"]
        faux_cat = rng.sample(autres, 3)
        faux = [rng.choice(par_categorie[c])["mot"] for c in faux_cat]
        enonce = f"Lequel de ces mots est un {categorie} ?"
        return Squelette(
            genre=f"{NOM}.generique", enonce=enonce, reponse=bon, distracteurs=tuple(faux),
            explication=(f"« {bon} » est un {categorie}. "
                         + ", ".join(f"« {m} » est un {c}" for m, c in zip(faux, faux_cat)) + "."),
            cle=("generique", enonce))
    exemples = rng.sample(par_categorie[categorie], 3)
    pluriel = exemples[0]["pluriel"]
    noms = [e["mot"] for e in exemples]
    enonce = f"{noms[0].capitalize()}, {noms[1]}, {noms[2]} : ce sont des…"
    return Squelette(
        genre=f"{NOM}.generique", enonce=enonce, reponse=pluriel,
        distracteurs=tuple(par_categorie[c][0]["pluriel"] for c in rng.sample(autres, 3)),
        explication=f"« {pluriel} » est le mot générique : il désigne {', '.join(noms)} et d'autres encore.",
        cle=("generique", enonce))


def niveau_de_langue(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """« Quel mot familier veut dire « voiture » ? » → bagnole ; « En classe, on ne dit pas « bagnole » mais : » →
    voiture ; « Quel mot soutenu veut dire « voiture » ? » → automobile (pas au CP : deux niveaux seulement). Une seule
    réponse a le bon sens **et** le bon niveau : les pièges ont le bon sens et un autre niveau (automobile), ou le bon
    niveau et un autre sens (bouquin). Un mot qui a aussi ce sens (la colonne « aussi » : « ouvrage » veut aussi dire
    travail) n'est jamais un piège."""
    trios = _table("niveaux_de_langue").lignes
    trio = rng.choice(trios)
    autres = [t for t in trios if t is not trio]
    rng.shuffle(autres)
    cherche = rng.choice(("familier", "courant") if niveau == "CP" else REGISTRES)
    if cherche == "courant":  # en classe : ni le mot familier du même sens, ni un mot d'un autre sens
        enonce = f"En classe, on ne dit pas « {trio['familier']} » mais :"
        pieges = [t["familier"] for t in autres]
    else:
        enonce = f"Quel mot {cherche} veut dire « {trio['courant']} » ?"
        meme_sens = [] if niveau == "CP" else [trio[r] for r in REGISTRES if r not in (cherche, "courant")]
        pieges = meme_sens + [t[cherche] for t in autres]
    pieges = [p for p in pieges if p not in trio["aussi"].split()]
    bon = trio[cherche]
    niveaux = ("familier", "courant") if niveau == "CP" else REGISTRES
    return Squelette(
        genre=f"{NOM}.niveau_de_langue",
        enonce=enonce,
        reponse=bon,
        distracteurs=distracteurs(bon, pieges),
        # « En classe… » : « laid est le mot courant qui veut dire laid » tournait en rond (critère de fin, 13/11)
        explication=((f"« {trio['familier']} » est un mot familier ; en classe, on dit « {bon} », le mot courant."
                      if cherche == "courant" else f"« {bon} » est le mot {cherche} qui veut dire « {trio['courant']} ».")
                     + " Pour dire la même chose : " + ", ".join(f"« {trio[r]} » ({r})" for r in niveaux) + "."),
        cle=("niveau_de_langue", enonce),
        sujet=("niveau_de_langue", trio["courant"]),  # « boulot » puis « labeur » : le même sens
    )


def lettre_muette(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """« Pense à « chaton » : quelle lettre muette finit « cha… » ? » → t ; les lettres pièges ne font aucun vrai mot
    (« chas » existe : s n'est jamais proposé pour chat)."""
    l = rng.choice(_de_la_classe("lettres_muettes", niveau))
    return Squelette(
        genre=f"{NOM}.lettre_muette",
        enonce=f"Pense à « {l['famille']} » : quelle lettre muette finit « {l['mot'][:-1]}… » ?",
        reponse=l["lettre"],
        distracteurs=tuple(l["pieges"].split()),
        explication=(f"On entend le « {l['lettre']} » dans « {l['famille']} » : on l'écrit à la fin de « {l['mot']} », "
                     "même si on ne l'entend pas."),
        cle=("lettre_muette", l["mot"]),
    )


# --- le CM1 et le CM2 (lot 9, étape 9.8) -------------------------------------------------------------------

def synonyme(rng: random.Random, niveau: str = "CM1") -> Squelette:
    """« Quel mot est un synonyme de « content » ? » → heureux (et dans l'autre sens) ; les pièges : trois mots de la même
    classe, d'un autre sens, qu'aucune source (le Wiktionnaire, le CNRTL) ne range parmi les synonymes d'un autre mot de
    la question."""
    l = une(rng, _table("synonymes").lignes)
    mot, bon = (l["mot"], l["synonyme"]) if rng.random() < 0.5 else (l["synonyme"], l["mot"])
    return Squelette(
        genre=f"{NOM}.synonyme",
        enonce=f"Quel mot est un synonyme de « {mot} » ?",
        reponse=bon, distracteurs=tuple(l["pieges"].split()),
        explication=(f"« {bon} » veut dire presque la même chose que « {mot} » : ce sont des synonymes. Les autres mots ont "
                     "un tout autre sens."),
        cle=("synonyme", mot),
        sujet=("synonyme", l["mot"]),  # « content » puis « heureux » : la même paire
    )


RELATIONS = ("des synonymes", "des contraires", "des mots de la même famille")


def relation(rng: random.Random, niveau: str = "CM1") -> Squelette:
    """« « content » et « heureux » sont : » → des synonymes ; des contraires (« allumer » et « éteindre ») ; des mots de
    la même famille (« dent » et « dentiste ») : les paires des tables relues."""
    paires = ([(l["mot"], l["synonyme"], 0) for l in _table("synonymes").lignes]
              + [(l["mot"], l["contraire"], 1) for l in _table("contraires").lignes]
              + [(l["mot"], l["parent"], 2) for l in _de_la_classe("familles", niveau)])
    a, b, sorte = une(rng, paires)
    if rng.random() < 0.5:
        a, b = b, a
    pourquoi = ("ils veulent dire presque la même chose", "ils ont des sens opposés",
                "ils ont un radical commun et un sens lié")[sorte]
    return Squelette(
        genre=f"{NOM}.relation",
        enonce=f"« {a} » et « {b} » sont :",
        reponse=RELATIONS[sorte], distracteurs=tuple(r for r in RELATIONS if r != RELATIONS[sorte]),
        explication=f"« {a} » et « {b} » : {pourquoi} ; ce sont {RELATIONS[sorte]}.",
        cle=("relation", *sorted((a, b))),
    )


def suffixe(rng: random.Random, niveau: str = "CM1") -> Squelette:
    """« Que veut dire « lavable » ? » → qu'on peut laver ; les mauvaises réponses : les sens que d'autres suffixes
    donneraient à la même base (celui qui lave, l'action de laver), jamais justes pour ce mot (le programme : comprendre
    un mot inconnu par sa morphologie)."""
    l = une(rng, _table("suffixes").lignes)
    return Squelette(
        genre=f"{NOM}.suffixe",
        enonce=f"Que veut dire « {l['mot']} » ?",
        reponse=l["sens"], distracteurs=tuple(l["faux_sens"].split(" | ")),
        explication=(f"« {l['mot']} » est formé de « {l['base']} » et du suffixe {l['suffixe']} : il veut dire "
                     f"« {l['sens']} »."),
        cle=("suffixe", l["mot"]),
        sujet=("suffixe", l["mot"]),
    )


def suffixe_choix(rng: random.Random, niveau: str = "CM1") -> Squelette:
    """« Quel suffixe ajouter à « laver » pour former un mot qui veut dire « qu'on peut laver » ? » → -able ; les suffixes
    pièges ont un autre sens (-eur, -age) : aucun ne donne ce sens à la base."""
    l = une(rng, _table("suffixes").lignes)
    return Squelette(
        genre=f"{NOM}.suffixe_choix",
        enonce=f"Quel suffixe ajouter à « {l['base']} » pour former un mot qui veut dire « {l['sens']} » ?",
        reponse=l["suffixe"], distracteurs=distracteurs(l["suffixe"], l["pieges"].split()),
        explication=f"{l['base']} + {l['suffixe']} = {l['mot']} : « {l['sens']} ».",
        cle=("suffixe_choix", l["mot"]),
        sujet=("suffixe", l["mot"]),
    )


def polysemie(rng: random.Random, niveau: str = "CM2") -> Squelette:
    """Deux questions sur un mot de plusieurs sens (CM2 : la polysémie) :
    - « Dans « J'écris mon nom en haut de la feuille. », que veut dire « feuille » ? » → un morceau de papier ; les
      mauvaises réponses : ses autres sens ;
    - « Dans quelle phrase le mot « feuille » veut-il dire « un morceau de papier » ? » → la phrase de ce sens ; les
      mauvaises réponses : les phrases de ses autres sens.
    Un mot de trois sens donne trois propositions (critère de fin du lot 9 : en demandant trois mauvaises réponses, seuls
    les mots de quatre sens sortaient, et un exercice de 6 questions en avait trois sur « pièce »)."""
    lignes = _table("polysemie").lignes
    l = une(rng, lignes)
    autres = [x for x in lignes if x["mot"] == l["mot"] and x["sens"] != l["sens"]]
    explication = (f"Le mot « {l['mot']} » a plusieurs sens : " + " ; ".join(f"« {x['sens']} »" for x in [l, *autres])
                   + f". Dans « {l['phrase']} », il veut dire « {l['sens']} ».")
    if rng.random() < 0.5:
        return Squelette(
            genre=f"{NOM}.polysemie",
            enonce=f"Dans « {l['phrase']} », que veut dire « {l['mot']} » ?",
            reponse=l["sens"], distracteurs=distracteurs(l["sens"], [x["sens"] for x in autres], min(3, len(autres))),
            explication=explication, cle=("polysemie", l["phrase"]), sujet=("polysemie", l["mot"]),
        )
    return Squelette(
        genre=f"{NOM}.polysemie",
        enonce=f"Dans quelle phrase le mot « {l['mot']} » veut-il dire « {l['sens']} » ?",
        reponse=l["phrase"], distracteurs=distracteurs(l["phrase"], [x["phrase"] for x in autres], min(3, len(autres))),
        explication=explication, cle=("polysemie_phrase", l["mot"], l["sens"]), sujet=("polysemie", l["mot"]),
    )


def mot_frequent(rng: random.Random, niveau: str = "CM1") -> Squelette:
    """« Quelle est la bonne orthographe du mot qui manque : « Il y a … de monde dans la rue. » ? » → beaucoup ; les
    orthographes fausses sont absentes de Lexique 3.83 ; l'explication donne la régularité ou la formation du mot."""
    l = une(rng, _table("mots_frequents").lignes)
    return Squelette(
        genre=f"{NOM}.mot_frequent",
        enonce=f"Quelle est la bonne orthographe du mot qui manque : « {l['phrase']} » ?",
        reponse=l["mot"], distracteurs=tuple(l["pieges"].split(" | ")),
        explication=f"On écrit « {l['mot']} » : {l['regle']}.",
        cle=("mot_frequent", l["mot"]),
    )


CM = ("CM1", "CM2")
GENRES = (ordre_alphabetique, contraire, contraire_prefixe, famille, generique, niveau_de_langue, lettre_muette,
          synonyme, relation, suffixe, suffixe_choix, polysemie, mot_frequent)
CLASSES_DU_GENRE = {"ordre_alphabetique": CYCLE_2, "contraire": ECOLE, "contraire_prefixe": ("CE1", "CE2", *CM),
                    "famille": ECOLE, "generique": CYCLE_2, "niveau_de_langue": CYCLE_2,
                    "lettre_muette": ("CP", "CE1", "CM1"), "synonyme": CM, "relation": CM, "suffixe": CM,
                    "suffixe_choix": CM, "polysemie": ("CM2",), "mot_frequent": CM}
ATTENDUS = {
    "ordre_alphabetique": {"CP": ("francais.cp.vocabulaire.03",)},
    "contraire": {"CP": ("francais.cp.relations-mots.03",)},
    "contraire_prefixe": {"CE1": ("francais.ce1.relations-mots.04",), "CE2": ("francais.ce2.relations-mots.05",)},
    "famille": {"CP": ("francais.cp.relations-mots.01",), "CE1": ("francais.ce1.relations-mots.04",),
                "CE2": ("francais.ce2.relations-mots.05",)},
    "generique": {"CP": ("francais.cp.relations-mots.02",), "CE1": ("francais.ce1.relations-mots.01",),
                  "CE2": ("francais.ce2.relations-mots.02",)},
    "niveau_de_langue": {"CP": ("francais.cp.reemployer.03",), "CE1": ("francais.ce1.relations-mots.02",),
                         "CE2": ("francais.ce2.relations-mots.03", "francais.ce2.reemployer.03")},
    "lettre_muette": {"CP": ("francais.cp.orthographe-lexicale.04",), "CE1": ("francais.ce1.orthographe-lexicale.04",)},
}
_CM_ATTENDUS = {
    "contraire": {"CM1": ("relations-mots.02",), "CM2": ("relations-mots.02",)},
    "contraire_prefixe": {"CM1": ("vocabulaire.03", "relations-mots.01"), "CM2": ("vocabulaire.02", "relations-mots.02")},
    "famille": {"CM1": ("relations-mots.01",), "CM2": ("relations-mots.02",)},
    "lettre_muette": {"CM1": ("orthographe-lexicale.02",)},
    "synonyme": {"CM1": ("relations-mots.02",), "CM2": ("relations-mots.02",)},
    "relation": {"CM1": ("relations-mots.01", "relations-mots.02"), "CM2": ("relations-mots.02",)},
    "suffixe": {"CM1": ("vocabulaire.03", "relations-mots.01", "orthographe-lexicale.02"),
                "CM2": ("vocabulaire.02", "relations-mots.02")},
    "suffixe_choix": {"CM1": ("relations-mots.01", "orthographe-lexicale.02"), "CM2": ("relations-mots.02",)},
    "polysemie": {"CM2": ("relations-mots.01", "vocabulaire.02")},
    "mot_frequent": {"CM1": ("orthographe-lexicale.01",), "CM2": ("orthographe-lexicale.01",)},
}
for _genre, _classes in _CM_ATTENDUS.items():
    ATTENDUS.setdefault(_genre, {}).update({c: tuple(f"francais.{c.lower()}.{o}" for o in objectifs)
                                            for c, objectifs in _classes.items()})
