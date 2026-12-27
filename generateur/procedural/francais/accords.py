"""Les accords, du CP au CM2 (lot 1, étape 1.2 : docs/Generateur-Procedural/lot-1-francais.md §4 ; le CM1 et le CM2 : lot
9, étape 9.5, docs/Generateur-Procedural/lot-9-francais-cm1-cm2.md).

Ce que le programme demande : masculin et féminin, singulier et pluriel, la « chaine d'accords » dans le groupe
nominal (CP .01 à .03, CE1 .01, CE2 .01), la relation sujet-verbe (CP .04, CE1 .02, CE2 .02) ; au CE2, les pluriels
irréguliers (-x, -al/-aux) et les féminins qui s'entendent (lecteur/lectrice, joyeux/joyeuse). Les mots se lisent dans
les tables `francais/noms`, `adjectifs`, `pluriels_irreguliers`, `feminins` (et les conjugaisons pour le verbe) ; les
mauvaises réponses sont d'autres formes du même mot, prises dans les tables, ou l'erreur typique écrite et relue
(« chevals », décision 4) ; jamais une forme fabriquée par le programme.

Au CM1 et au CM2 (le programme du cycle 3), en plus : les variations des déterminants (possessifs, démonstratifs : « cet
arbre », « mon école ») ; des adjectifs aux accords particuliers ; transformer un groupe nominal (« le cheval noir → les
chevaux noirs ») ; les critères de variation (le genre, le nombre, la personne, le temps) ; le participe passé avec être,
le sujet disant toujours son genre et son nombre (« la fille est partie ») ; au CM2, l'attribut du sujet et le participe
passé avec avoir et un COD placé avant (« Les tartes que nous avons faites »). Leurs lignes sont dans des tables à part,
que seuls le CM1 et le CM2 lisent.
"""

import random

from generateur.procedural import Precision, Retirer, Squelette, distracteurs, tables
from generateur.procedural.francais import CYCLE_2, ECOLE, avant_ou_egale
from generateur.procedural.francais import conjugaison as _conj

NOM, TITRE, NOTION, NIVEAU = "accords", "Les accords", "accords", "CE1"
MATIERE, NIVEAUX = "francais", ECOLE  # NIVEAU : la classe par défaut ; NIVEAUX : celles où il s'applique
MOTS_CLES = ("accord", "accorder", "masculin", "feminin", "singulier", "pluriel", "chaine d'accords",
             "groupe nominal", "determinant", "sujet et le verbe", "sujet-verbe", "sujet et verbe",
             # le CM1 et le CM2
             "accord du participe", "accorder le participe", "accord des participes", "accords du participe",
             "participe passe avec", "participes passes avec", "accord de l'attribut", "accorder l'attribut",
             "accords de l'attribut", "possessif", "demonstratif",
             "criteres de variation", "genre et nombre", "genre et le nombre")
TABLES = ("noms", "adjectifs", "pluriels_irreguliers", "feminins", "conjugaisons", "terminaisons")
# la construction du groupe nominal, son noyau, l'épithète, le complément du nom : les fonctions (étape 9.7)
EXCLUS = ("nom noyau", "epithete", "complement du nom", "expansion", "structure du groupe", "constituants du groupe",
          "analyser le groupe", "construction du groupe",
          # identifier le sujet et le verbe, sans les accorder : les fonctions (critère de fin du lot 9)
          "et le verbe conjugue", "identifier le sujet", "reperer le sujet", "trouver le sujet")
_TABLES_CM = ("determinants", "adjectifs_cm", "participes", "conjugaisons_cm", "terminaisons_cm")
TABLES_PAR_CLASSE = {"CM1": _TABLES_CM, "CM2": (*_TABLES_CM, "participes_avoir")}
# les notions précises, de la plus précise à la plus générale (« les pluriels en -aux » n'est pas « le pluriel »)
PRECISIONS = (
    # le CM1 et le CM2
    Precision(r"participes? passes? avec (?:l'auxiliaire )?avoir|participes? passes? et (?:le )?cod\b|accords? avec le cod",
              "le participe passé avec avoir", ("participe_avoir",)),
    Precision(r"participes? passes? avec (?:l'auxiliaire )?etre", "le participe passé avec être", ("participe_etre",)),
    Precision(r"accords? du participe|accorder le participe|accords? des participes|participes? passes?",
              "l'accord du participe passé", ("participe_etre", "participe_avoir")),
    Precision(r"attributs? du sujet", "l'attribut du sujet", ("attribut",)),
    Precision(r"(?:les )?determinants? (?:possessifs?|demonstratifs?)(?: et (?:les )?(?:possessifs?|demonstratifs?))?|"
              r"possessifs?|demonstratifs?|variations? des determinants", "les déterminants possessifs et démonstratifs",
              ("determinant_cm",)),
    Precision(r"criteres? de variations?|genre,? (?:le )?nombre,? (?:la )?personne", "les critères de variation",
              ("variation",)),
    Precision(r"transformer(?: (?:le|les|des|un) groupes? nomina(?:l|ux))?|(?:mettre|ecrire) au (?:pluriel|feminin)",
              "transformer le groupe nominal",
              ("transformer_gn",)),
    # du CP au CE2
    Precision(r"(?:pluriels?|feminins?) et (?:les )?(?:pluriels?|feminins?) (?:irreguliers?|particuliers?|difficiles?)",
              "les pluriels et les féminins particuliers", ("pluriel_irregulier", "feminin_irregulier")),
    Precision(r"pluriels? (?:irreguliers?|particuliers?|en -?(?:x|aux|al|eau|eu|ou)\b)|\b(?:noms? )?en -(?:al|aux)\b",
              "les pluriels particuliers", ("pluriel_irregulier",)),
    Precision(r"feminins? (?:irreguliers?|particuliers?|difficiles?)", "les féminins particuliers", ("feminin_irregulier",)),
    Precision(r"sujet[ -]et (?:le |du )?verbe|sujet-verbe|accords? du verbe|accorder le verbe|verbe avec (?:son|le) sujet",
              "l'accord du sujet et du verbe", ("sujet_verbe",)),
    Precision(r"groupe nominal|chaine d'accords?|\bgn\b|accords? de l'adjectif|accorder l'adjectif",
              "l'accord dans le groupe nominal", ("determinant", "accord_gn", "pluriel_irregulier", "feminin_irregulier")),
    Precision(r"\bmasculin|\bfeminin", "le masculin et le féminin", ("masculin_feminin", "accord_gn", "feminin_irregulier")),
    Precision(r"\bsinguliers?\b|\bpluriels?\b", "le singulier et le pluriel",
              ("singulier_pluriel", "determinant", "accord_gn", "pluriel_irregulier")),
    Precision(r"\bdeterminants?\b", "le déterminant", ("determinant",)),
)

GENRE = {"m": "masculin", "f": "féminin"}
FORME = {("m", "s"): "ms", ("f", "s"): "fs", ("m", "p"): "mp", ("f", "p"): "fp"}
ARTICLES = ("le", "la", "l'", "les")
# les verbes qui vont avec un sujet de cette sorte, sans complément (« les enfants jouent », « le chat mange »)
VERBES = {"personne": ("chanter", "jouer", "parler", "danser", "marcher", "écouter", "arriver", "manger", "regarder"),
          "animal": ("marcher", "manger", "arriver")}
# le pronom qui remplace le sujet : il, elle, ils, elles (le verbe se conjugue comme avec il, ils)
PRONOM = {("m", False): "il", ("f", False): "elle", ("m", True): "ils", ("f", True): "elles"}
TEMPS = {"present": "au présent", "imparfait": "à l'imparfait", "futur": "au futur", "passe_compose": "au passé composé"}
# le CM1 et le CM2 : des verbes en plus pour l'accord du sujet et du verbe (le 2e groupe, des radicaux qui changent) ;
# au CM2, le passé simple
VERBES_CM = {"personne": ("finir", "choisir", "réussir", "grandir", "appeler", "acheter", "nettoyer", "remplir"),
             "animal": ("grandir",)}
TEMPS_CM = {**TEMPS, "passe_simple": "au passé simple", "plus_que_parfait": "au plus-que-parfait"}
NOMBRE = {"s": "singulier", "p": "pluriel"}


def _table(nom: str) -> tables.Table:
    return tables.charger(MATIERE, nom)


def noms(niveau: str, **criteres) -> list[dict]:
    return [n for n in _table("noms").filtrer(**criteres) if avant_ou_egale(niveau, n["depuis"])]


def au_cm(niveau: str) -> bool:
    return niveau in ("CM1", "CM2")


def adjectifs(niveau: str) -> list[dict]:
    """Ceux du cycle 2, et au CM1 et au CM2 ceux de leur table (les accords particuliers)."""
    return [*_table("adjectifs").lignes, *(_table("adjectifs_cm").lignes if au_cm(niveau) else ())]


def avec_l_article(article: str, nom: str) -> str:
    return f"l'{nom}" if article == "l'" else f"{article} {nom}"


def invariable(nom: dict) -> bool:
    return nom["pluriel"] == nom["nom"]


# --- les genres --------------------------------------------------------------------------------------------

def determinant(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """« Choisis le bon mot : … école » → l' ; les mauvaises réponses : les trois autres (le, la, les). Pas de nom
    invariable : « … souris » irait avec la et les."""
    nom = rng.choice([n for n in noms(niveau) if not invariable(n)])
    pluriel = rng.random() < 1 / 3
    forme, bonne = (nom["pluriel"], "les") if pluriel else (nom["nom"], nom["article"])
    if pluriel:
        explication = f"« {forme} » est au pluriel : on écrit les {forme}."
    elif bonne == "l'":
        explication = (f"« {forme} » est un nom {GENRE[nom['genre']]} qui commence par une voyelle : le ou la devient "
                       f"l' : l'{forme}.")
    else:
        explication = f"« {forme} » est un nom {GENRE[nom['genre']]} singulier : on écrit {bonne} {forme}."
    return Squelette(
        genre=f"{NOM}.determinant",
        enonce=f"Choisis le bon mot : … {forme}",
        reponse=bonne,
        distracteurs=tuple(a for a in ARTICLES if a != bonne),
        explication=explication,
        cle=("determinant", forme),
    )


# plusieurs formulations : deux questions d'un même exercice n'ont jamais le même énoncé (N3 le refuserait)
FORMULES_GENRE = ("Quel nom est {g} ? (on dit « {un} … »)", "Lequel de ces noms est {g} ?",
                  "Trouve le nom {g} (on dit « {un} … »).", "Quel mot est un nom {g} ?")
FORMULES_NOMBRE = ("Quel groupe de mots est au {n} ?", "Lequel de ces groupes est au {n} ?",
                   "Trouve le groupe de mots au {n}.", "Quel groupe de mots est écrit au {n} ?")


def masculin_feminin(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """« Quel nom est féminin ? (on dit « une … ») » → table ; les mauvaises réponses : trois noms masculins (ou
    l'inverse)."""
    cherche = rng.choice(("f", "m"))
    autre = "m" if cherche == "f" else "f"
    bon = rng.choice(noms(niveau, genre=cherche))
    faux = rng.sample(noms(niveau, genre=autre), 3)
    un, un_autre = ("une", "un") if cherche == "f" else ("un", "une")
    enonce = rng.choice(FORMULES_GENRE).format(g=GENRE[cherche], un=un)
    return Squelette(
        genre=f"{NOM}.masculin_feminin",
        enonce=enonce,
        reponse=bon["nom"],
        distracteurs=tuple(n["nom"] for n in faux),
        explication=(f"On dit « {un} {bon['nom']} » : {bon['nom']} est {GENRE[cherche]}. On dit "
                     + ", ".join(f"« {un_autre} {n['nom']} »" for n in faux) + f" : ils sont {GENRE[autre]}s."),
        cle=("masculin_feminin", enonce),
    )


def _groupe(rng: random.Random, nom: dict, pluriel: bool) -> tuple[str, str]:
    """(groupe nominal, déterminant) : « les pommes », « une table », « l'arbre »."""
    if pluriel:
        det = rng.choice(("les", "des"))
        return f"{det} {nom['pluriel']}", det
    det = rng.choice((nom["article"], "un" if nom["genre"] == "m" else "une"))
    return avec_l_article(det, nom["nom"]), det


def singulier_pluriel(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """« Quel groupe de mots est au pluriel ? » → les pommes ; trois groupes au singulier, dont si possible un nom qui
    finit par -s ou -x (la souris) : le s n'est pas le seul indice. Ou l'inverse (« au singulier »)."""
    au_pluriel = rng.random() < 0.5
    tous = noms(niveau)
    bon = rng.choice(tous)
    autres = [n for n in tous if n["nom"] != bon["nom"]]
    rng.shuffle(autres)
    if au_pluriel:  # le piège d'abord : un singulier qui finit par s ou x
        autres.sort(key=lambda n: not n["nom"].endswith(("s", "x")))
    groupe, det = _groupe(rng, bon, au_pluriel)
    faux = [_groupe(rng, n, not au_pluriel)[0] for n in autres[:3]]
    if au_pluriel:
        indice = ("le nom ne change pas, c'est le déterminant qui le dit" if invariable(bon)
                  else f"le nom prend la marque du pluriel ({bon['pluriel'][len(bon['nom']):] or 's'})")
        explication = f"« {groupe} » : le déterminant « {det} » dit qu'il y en a plusieurs ; {indice}."
    else:
        explication = f"« {groupe} » : le déterminant « {det} » dit qu'il n'y en a qu'un : c'est le singulier."
    enonce = rng.choice(FORMULES_NOMBRE).format(n="pluriel" if au_pluriel else "singulier")
    return Squelette(
        genre=f"{NOM}.singulier_pluriel",
        enonce=enonce,
        reponse=groupe,
        distracteurs=distracteurs(groupe, faux),
        explication=explication,
        cle=("singulier_pluriel", au_pluriel, enonce),
    )


def _regulier(adjectif: dict) -> bool:
    ms = adjectif["ms"]
    return (adjectif["fs"], adjectif["mp"], adjectif["fp"]) == (ms + "e", ms + "s", ms + "es")


def accord_gn(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """« Complète : les chattes … (noir) » → noires ; les mauvaises réponses : les trois autres formes de l'adjectif
    (toutes différentes, par construction de la table). Au CP, seulement les accords réguliers (+e, +s)."""
    adjectif = rng.choice([a for a in adjectifs(niveau) if niveau != "CP" or _regulier(a)])
    sortes = adjectif["pour"].split()
    nom = rng.choice([n for n in noms(niveau) if "tout" in sortes or n["sorte"] in sortes])
    nombre = rng.choice(("s", "p"))
    bonne = adjectif[FORME[(nom["genre"], nombre)]]
    forme_nom = nom["pluriel"] if nombre == "p" else nom["nom"]
    det = "les" if nombre == "p" else ("un" if nom["genre"] == "m" else "une")
    if adjectif["place"] == "avant":
        trou, complet = f"{det} … {forme_nom}", f"{det} {bonne} {forme_nom}"
    else:
        trou, complet = f"{det} {forme_nom} …", f"{det} {forme_nom} {bonne}"
    return Squelette(
        genre=f"{NOM}.accord_gn",
        enonce=f"Complète : {trou} ({adjectif['ms']})",
        reponse=bonne,
        distracteurs=tuple(adjectif[f] for f in ("ms", "fs", "mp", "fp") if adjectif[f] != bonne),
        explication=(f"« {forme_nom} » est {GENRE[nom['genre']]} {'pluriel' if nombre == 'p' else 'singulier'} : "
                     f"l'adjectif {adjectif['ms']} s'accorde avec le nom : {complet}."),
        cle=("accord_gn", adjectif["ms"], nom["nom"], nombre),
    )


def pluriel_irregulier(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """« Écris au pluriel : cheval → … » → chevaux ; les mauvaises réponses : l'erreur typique (chevals) et le
    singulier. Trois propositions : il n'y a pas d'autre forme vraisemblable."""
    l = rng.choice(_table("pluriels_irreguliers").lignes)
    return Squelette(
        genre=f"{NOM}.pluriel_irregulier",
        enonce=f"Écris au pluriel : {l['singulier']} → …",
        reponse=l["pluriel"],
        distracteurs=distracteurs(l["pluriel"], [l["erreur"], l["singulier"]], 2),
        explication=f"Règle : {l['regle']}. Donc {l['singulier']} → {l['pluriel']}, et non « {l['erreur']} ».",
        cle=("pluriel_irregulier", l["singulier"]),
    )


def feminin_irregulier(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """« Écris au féminin : un lecteur → une … » → lectrice ; les mauvaises réponses : l'erreur typique (lecteuse) et le
    masculin."""
    l = rng.choice(_table("feminins").lignes)
    enonce = (f"Écris au féminin : un {l['masculin']} → une …" if l["nature"] == "nom"
              else f"Écris au féminin : {l['masculin']} → …")
    return Squelette(
        genre=f"{NOM}.feminin_irregulier",
        enonce=enonce,
        reponse=l["feminin"],
        distracteurs=distracteurs(l["feminin"], [l["erreur"], l["masculin"]], 2),
        explication=f"Règle : {l['regle']}. Donc {l['masculin']} → {l['feminin']}, et non « {l['erreur']} ».",
        cle=("feminin_irregulier", l["masculin"]),
    )


def sujet_verbe(rng: random.Random, niveau: str = NIVEAU) -> Squelette:
    """« Complète au présent : les enfants … (jouer) » → jouent ; les mauvaises réponses : le même verbe, au même temps,
    à d'autres personnes (joue, joues, jouons). Au CP, le présent avec il et ils seulement (« le chat miaule / les
    chats miaulent », l'exemple du programme) ; ensuite les 4 temps, sauf le passé composé avec être (allé / allée)."""
    nom = rng.choice([n for n in noms(niveau) if n["sorte"] in VERBES])
    if au_cm(niveau):
        return _sujet_verbe_cm(rng, niveau, nom)
    infinitif = rng.choice(VERBES[nom["sorte"]])
    temps = "present" if niveau == "CP" else rng.choice(tuple(TEMPS))
    if temps == "passe_compose" and infinitif == "arriver":
        raise Retirer("passé composé avec être : l'accord du participe dépend du genre")
    pluriel = rng.random() < 0.5
    personne = "ils" if pluriel else "il"
    conj = _table("conjugaisons")
    bonne = conj.filtrer(infinitif=infinitif, temps=temps, personne=personne)[0]["forme"]
    autres = [l["forme"] for l in conj.filtrer(infinitif=infinitif, temps=temps) if l["personne"] != personne]
    rng.shuffle(autres)
    autres.sort(key=lambda f: f != conj.filtrer(infinitif=infinitif, temps=temps,
                                                personne="il" if pluriel else "ils")[0]["forme"])
    groupe = (f"les {nom['pluriel']}" if pluriel else avec_l_article(nom["article"], nom["nom"]))
    if temps == "passe_compose":
        regle = f"au passé composé, l'auxiliaire avoir s'accorde avec lui ({bonne.split()[0]})"
    else:
        fin = _table("terminaisons").filtrer(temps=temps, personne=personne)[0]["terminaison"]
        regle = f"{TEMPS[temps]}, le verbe se termine par {fin}"
    return Squelette(
        genre=f"{NOM}.sujet_verbe",
        enonce=f"Complète {TEMPS[temps]} : {groupe} … ({infinitif})",
        reponse=bonne,
        distracteurs=distracteurs(bonne, autres),
        explication=(f"Le sujet « {groupe} » est au {'pluriel' if pluriel else 'singulier'} (on peut dire "
                     f"« {PRONOM[(nom['genre'], pluriel)]} ») ; {regle} : {groupe} {bonne}."),
        cle=("sujet_verbe", nom["nom"], pluriel, infinitif, temps),
    )


def _forme(niveau: str, infinitif: str, temps: str, personne: str) -> str:
    lignes = _conj.lignes(niveau, infinitif=infinitif, temps=temps, personne=personne)
    if not lignes:  # céder n'a pas de futur (deux graphies justes) ; avec être, seulement il et ils
        raise Retirer(f"{infinitif} n'a pas de forme {temps} à cette personne dans les tables")
    return lignes[0]["forme"]


def _sujet_verbe_cm(rng: random.Random, niveau: str, nom: dict) -> Squelette:
    """Au CM1 et au CM2 : les verbes du cycle 2 et ceux du CM (le 2e groupe, des radicaux qui changent) ; au CM2, le passé
    simple en plus (« Complète au passé simple : les enfants … (finir) » → finirent)."""
    infinitif = rng.choice(VERBES[nom["sorte"]] + VERBES_CM.get(nom["sorte"], ()))
    temps = rng.choice(tuple(TEMPS) + (("passe_simple",) if niveau == "CM2" else ()))
    if temps == "passe_compose" and infinitif == "arriver":
        raise Retirer("passé composé avec être : l'accord du participe dépend du genre (le participe passé)")
    pluriel = rng.random() < 0.5
    personne = "ils" if pluriel else "il"
    lignes = _conj.lignes(niveau, infinitif=infinitif, temps=temps)
    bonne = _forme(niveau, infinitif, temps, personne)
    autres = [l["forme"] for l in lignes if l["personne"] != personne]
    rng.shuffle(autres)
    autres.sort(key=lambda f: f != _forme(niveau, infinitif, temps, "il" if pluriel else "ils"))
    groupe = f"les {nom['pluriel']}" if pluriel else avec_l_article(nom["article"], nom["nom"])
    if temps == "passe_compose":
        regle = f"au passé composé, l'auxiliaire avoir s'accorde avec lui ({bonne.split()[0]})"
    else:
        groupe_du_verbe = lignes[0]["groupe"]
        regle = f"{TEMPS_CM[temps]}, le verbe se termine par {_conj._terminaison(temps, personne, groupe_du_verbe)}"
    return Squelette(
        genre=f"{NOM}.sujet_verbe",
        enonce=f"Complète {TEMPS_CM[temps]} : {groupe} … ({infinitif})",
        reponse=bonne,
        distracteurs=distracteurs(bonne, autres),
        explication=(f"Le sujet « {groupe} » est au {'pluriel' if pluriel else 'singulier'} (on peut dire "
                     f"« {PRONOM[(nom['genre'], pluriel)]} ») ; {regle} : {groupe} {bonne}."),
        cle=("sujet_verbe", nom["nom"], pluriel, infinitif, temps),
    )


# --- le CM1 et le CM2 -----------------------------------------------------------------------------------

A_QUI = {"moi": "c'est à moi", "toi": "c'est à toi", "lui": "c'est à lui ou à elle", "nous": "c'est à nous",
         "vous": "c'est à vous", "eux": "c'est à eux ou à elles"}


def determinant_cm(rng: random.Random, niveau: str = "CM1") -> Squelette:
    """« Complète avec un déterminant démonstratif : … arbre » → cet ; « Complète avec un déterminant possessif (c'est à
    moi) : … école » → mon ; les mauvaises réponses : les autres formes de la même sorte, puis d'autres personnes (« à
    moi » : jamais ton). Pas de nom invariable (« souris » irait avec ma et mes)."""
    table = _table("determinants")
    sorte = rng.choice(("demonstratif", "possessif"))
    personne = "aucune" if sorte == "demonstratif" else rng.choice(tuple(A_QUI))
    nom = rng.choice([n for n in noms(niveau) if not invariable(n)])
    nombre = "p" if rng.random() < 1 / 3 else "s"
    voyelle = "oui" if nom["article"] == "l'" else "non"
    bonne = table.filtrer(sorte=sorte, personne=personne, genre=nom["genre"], nombre=nombre, voyelle=voyelle)[0]["forme"]
    memes = [l["forme"] for l in table.filtrer(sorte=sorte, personne=personne)]
    autres = [l["forme"] for l in table.filtrer(sorte=sorte) if l["personne"] != personne]
    rng.shuffle(autres)
    forme_nom = nom["pluriel"] if nombre == "p" else nom["nom"]
    if sorte == "demonstratif":
        enonce = f"Complète avec un déterminant démonstratif : … {forme_nom}"
    else:
        enonce = f"Complète avec un déterminant possessif ({A_QUI[personne]}) : … {forme_nom}"
    if nombre == "s" and voyelle == "oui" and bonne in ("cet", "mon", "ton", "son") and nom["genre"] == "f" or (
            bonne == "cet"):
        raison = (f"« {forme_nom} » commence par une voyelle (ou un h muet) : on écrit {bonne} {forme_nom}"
                  + (f", même s'il est féminin" if nom["genre"] == "f" else "") + ".")
    else:
        raison = f"« {forme_nom} » est {GENRE[nom['genre']]} {NOMBRE[nombre]} : {bonne} {forme_nom}."
    return Squelette(
        genre=f"{NOM}.determinant_cm", enonce=enonce, reponse=bonne,
        distracteurs=distracteurs(bonne, memes + autres),
        explication=raison, cle=("determinant_cm", sorte, personne, forme_nom),
        # « les déterminants possessifs et démonstratifs » : les deux sortes, à parts égales (critère de fin du lot 9 :
        # 5 possessifs sur 5)
        equilibre=(sorte, ("demonstratif", "possessif")),
    )


def _gn(article: str, nom: str, adjectif: str, place: str) -> str:
    groupe = f"{adjectif} {nom}" if place == "avant" else f"{nom} {adjectif}"
    return f"l'{groupe}" if article == "l'" else f"{article} {groupe}"


def _feminins_de_noms(niveau: str) -> list[tuple[dict, str, str | None]]:
    """(le nom masculin, son féminin, l'erreur typique ou None) : les paires de la table des noms (voisin, voisine) et
    les noms de la table des féminins qui y sont (le boulanger, la boulangère)."""
    tous = noms(niveau)
    feminins = {n["nom"] for n in tous if n["genre"] == "f"}
    paires = [(n, n["nom"] + "e", None) for n in tous if n["genre"] == "m" and n["nom"] + "e" in feminins]
    for f in _table("feminins").lignes:
        if f["nature"] == "nom":
            masc = [n for n in tous if n["nom"] == f["masculin"] and n["genre"] == "m"]
            paires += [(masc[0], f["feminin"], f["erreur"])] if masc and f["feminin"] in feminins else []
    return paires


def transformer_gn(rng: random.Random, niveau: str = "CM1") -> Squelette:
    """« Écris au pluriel : le cheval noir → … » → les chevaux noirs ; ou au féminin : « un voisin gentil → … » → une
    voisine gentille. Les mauvaises réponses : le nom sans sa marque (ou avec l'erreur typique, « chevals »), l'adjectif
    sans son accord. Les mots se lisent dans les tables ; seul leur assemblage est fait ici."""
    if rng.random() < 0.6:
        nom = rng.choice([n for n in noms(niveau) if not invariable(n)])
        possibles = [a for a in adjectifs(niveau) if "tout" in a["pour"].split() or nom["sorte"] in a["pour"].split()]
        if not possibles:
            raise Retirer("aucun adjectif pour ce nom")
        adjectif = rng.choice(possibles)
        # devant un adjectif placé avant le nom, « des » deviendrait « de » (de petits chats) : l'article défini
        defini = adjectif["place"] == "avant" or rng.random() < 0.5
        g = nom["genre"]
        article = nom["article"] if defini else ("un" if g == "m" else "une")
        if article == "l'" and adjectif["place"] == "avant":  # « le petit arbre », pas « l'petit arbre »
            article = "le" if g == "m" else "la"
        pluriel_art = "les" if defini else "des"
        depart = _gn(article, nom["nom"], adjectif[g + "s"], adjectif["place"])
        juste = _gn(pluriel_art, nom["pluriel"], adjectif[g + "p"], adjectif["place"])
        erreur = next((l["erreur"] for l in _table("pluriels_irreguliers").lignes if l["singulier"] == nom["nom"]), None)
        mauvaises = [_gn(pluriel_art, nom["nom"], adjectif[g + "p"], adjectif["place"]),
                     _gn(pluriel_art, nom["pluriel"], adjectif[g + "s"], adjectif["place"]),
                     _gn(pluriel_art, erreur, adjectif[g + "p"], adjectif["place"]) if erreur else
                     _gn(pluriel_art, nom["pluriel"], adjectif[("f" if g == "m" else "m") + "p"], adjectif["place"])]
        sens, regle = "au pluriel", (f"au pluriel, le nom prend sa marque ({nom['pluriel']}) et l'adjectif s'accorde "
                                     f"avec lui ({adjectif[g + 'p']})")
        cle = ("transformer_gn", "pluriel", nom["nom"], adjectif["ms"], defini)
    else:
        paires = _feminins_de_noms(niveau)
        nom, feminin, erreur = rng.choice(paires)
        possibles = [a for a in adjectifs(niveau) if "tout" in a["pour"].split() or "personne" in a["pour"].split()]
        adjectif = rng.choice(possibles)
        depart = _gn("un", nom["nom"], adjectif["ms"], adjectif["place"])
        juste = _gn("une", feminin, adjectif["fs"], adjectif["place"])
        mauvaises = [_gn("une", nom["nom"], adjectif["fs"], adjectif["place"]),
                     _gn("une", feminin, adjectif["ms"], adjectif["place"]),
                     _gn("une", erreur, adjectif["fs"], adjectif["place"]) if erreur else
                     _gn("un", nom["nom"], adjectif["fs"], adjectif["place"])]
        sens, regle = "au féminin", (f"au féminin, le nom change ({feminin}) et l'adjectif s'accorde avec lui "
                                     f"({adjectif['fs']})")
        cle = ("transformer_gn", "feminin", nom["nom"], adjectif["ms"], True)
    return Squelette(
        genre=f"{NOM}.transformer_gn", enonce=f"Écris {sens} : {depart} → …", reponse=juste,
        distracteurs=distracteurs(juste, mauvaises),
        explication=f"{regle.capitalize()} : {depart} → {juste}.", cle=cle,
    )


# « la fille est … (aller) » : un complément pour que la phrase se tienne
COMPLEMENTS = {"aller": " à l'école", "rester": " à la maison", "entrer": " dans la classe", "monter": " dans le bus",
               "descendre": " du bus", "venir": " avec nous"}


def participe_etre(rng: random.Random, niveau: str = "CM1") -> Squelette:
    """« Complète au passé composé : la fille est … (partir) » → partie ; au CM2, au plus-que-parfait aussi (« les
    garçons étaient … (arriver) » → arrivés). Le sujet est un nom d'un seul genre (décision 3 : il dit toujours son genre
    et son nombre). Les mauvaises réponses : les trois autres formes du participe."""
    participe = rng.choice(_table("participes").filtrer(auxiliaire="être"))
    nom = rng.choice(noms(niveau, sorte="personne"))
    nombre = "p" if rng.random() < 0.5 else "s"
    temps = rng.choice(("passe_compose",) + (("plus_que_parfait",) if niveau == "CM2" else ()))
    auxiliaire = _forme(niveau, "être", "present" if temps == "passe_compose" else "imparfait",
                        "ils" if nombre == "p" else "il")
    groupe = f"les {nom['pluriel']}" if nombre == "p" else avec_l_article(nom["article"], nom["nom"])
    bonne = participe[FORME[(nom["genre"], nombre)]]
    complement = COMPLEMENTS.get(participe["infinitif"], "")
    return Squelette(
        genre=f"{NOM}.participe_etre",
        enonce=f"Complète {TEMPS_CM[temps]} : {groupe} {auxiliaire} …{complement} ({participe['infinitif']})",
        reponse=bonne,
        distracteurs=tuple(participe[c] for c in ("ms", "fs", "mp", "fp") if participe[c] != bonne),
        explication=(f"Avec l'auxiliaire être, le participe passé s'accorde avec le sujet : « {groupe} » est "
                     f"{GENRE[nom['genre']]} {NOMBRE[nombre]} : {groupe} {auxiliaire} {bonne}{complement}."),
        cle=("participe_etre", participe["infinitif"], nom["nom"], nombre, temps),
    )


def participe_avoir(rng: random.Random, niveau: str = "CM2") -> Squelette:
    """« Complète avec le participe passé : Les tartes que nous avons … sont délicieuses. (faire) » → faites ; « Nous
    avons … des tartes aux pommes. (faire) » → fait. Les phrases sont dans leur table (décision 4) ; les mauvaises
    réponses : les autres formes du participe, puis l'infinitif."""
    ligne = rng.choice(_table("participes_avoir").lignes)
    participe = _table("participes").filtrer(infinitif=ligne["infinitif"])[0]
    bonne = ligne["reponse"]
    mauvaises = [participe[c] for c in ("ms", "fs", "mp", "fp") if participe[c] != bonne] + [ligne["infinitif"]]
    if ligne["place"] == "avant":
        regle = (f"le COD {ligne['cod']} est placé avant le verbe : le participe passé s'accorde avec lui "
                 f"({GENRE[ligne['genre']]} {NOMBRE[ligne['nombre']]}) : {bonne}")
    else:
        regle = (f"le COD « {ligne['cod']} » est placé après le verbe : le participe passé ne s'accorde pas, ni avec le "
                 f"COD, ni avec le sujet : {bonne}")
    return Squelette(
        genre=f"{NOM}.participe_avoir",
        enonce=f"Complète avec le participe passé : {ligne['phrase']} ({ligne['infinitif']})",
        reponse=bonne, distracteurs=distracteurs(bonne, mauvaises),
        explication=f"Avec l'auxiliaire avoir, {regle}.", cle=("participe_avoir", ligne["phrase"]),
    )


def attribut(rng: random.Random, niveau: str = "CM2") -> Squelette:
    """« Complète au présent : les filles sont … (content) » → contentes ; l'attribut du sujet s'accorde avec le sujet
    (« Conjointement à la notion de la fonction d'attribut du sujet, identifier et appliquer la chaîne d'accords
    sujet/verbe, sujet/attribut du sujet », CM2). Le verbe être au présent, à l'imparfait ou au futur."""
    nom = rng.choice([n for n in noms(niveau) if n["sorte"] in ("personne", "animal")])
    possibles = [a for a in adjectifs(niveau) if a["place"] == "apres" and nom["sorte"] in a["pour"].split()]
    adjectif = rng.choice(possibles)
    nombre = "p" if rng.random() < 0.5 else "s"
    temps = rng.choice(("present", "imparfait", "futur"))
    etre = _forme(niveau, "être", temps, "ils" if nombre == "p" else "il")
    groupe = f"les {nom['pluriel']}" if nombre == "p" else avec_l_article(nom["article"], nom["nom"])
    bonne = adjectif[FORME[(nom["genre"], nombre)]]
    return Squelette(
        genre=f"{NOM}.attribut",
        # le temps n'est pas ce qu'on complète : le verbe est donné (critère de fin du lot 9)
        enonce=f"Accorde l'adjectif ({adjectif['ms']}) : {groupe} {etre} …",
        reponse=bonne,
        distracteurs=tuple(adjectif[c] for c in ("ms", "fs", "mp", "fp") if adjectif[c] != bonne),
        explication=(f"« {adjectif['ms']} » est l'attribut du sujet : il s'accorde avec le sujet « {groupe} » "
                     f"({GENRE[nom['genre']]} {NOMBRE[nombre]}) : {groupe} {etre} {bonne}."),
        cle=("attribut", nom["nom"], nombre, adjectif["ms"], temps),
    )


CRITERES = {"genre": "le genre", "nombre": "le nombre", "personne": "la personne", "temps": "le temps"}
# deux personnes du même nombre : seule la personne change (« je chante » et « tu chantes »)
MEME_NOMBRE = (("je", "tu"), ("je", "il"), ("tu", "il"), ("nous", "vous"), ("nous", "ils"), ("vous", "ils"))


def variation(rng: random.Random, niveau: str = "CM1") -> Squelette:
    """« Qu'est-ce qui change entre « petit » et « petite » ? » → le genre ; « … « un chat » et « des chats » ? » → le
    nombre ; « … « je chante » et « tu chantes » ? » → la personne (deux personnes du même nombre) ; « … « il chantait »
    et « il chantera » ? » → le temps (la même personne). Les formes se lisent dans les tables, toujours différentes."""
    critere = rng.choice(tuple(CRITERES))
    if critere in ("genre", "nombre"):
        adjectif = rng.choice(adjectifs(niveau))
        if critere == "genre":
            a, b = adjectif["ms"], adjectif["fs"]
            raison = f"« {a} » est au masculin, « {b} » au féminin"
        elif rng.random() < 0.5:
            a, b = adjectif["ms"], adjectif["mp"]
            raison = f"« {a} » est au singulier, « {b} » au pluriel"
        else:
            nom = rng.choice([n for n in noms(niveau) if not invariable(n)])
            un = "un" if nom["genre"] == "m" else "une"
            a, b = f"{un} {nom['nom']}", f"des {nom['pluriel']}"
            raison = f"« {a} » est au singulier, « {b} » au pluriel"
    else:
        ligne = rng.choice([l for l in _conj.lignes(niveau) if l["infinitif"] not in ("être", "avoir")
                            and l["temps"] in ("present", "imparfait", "futur")])
        if critere == "personne":
            p1, p2 = rng.choice(MEME_NOMBRE)
            f1 = _forme(niveau, ligne["infinitif"], ligne["temps"], p1)
            f2 = _forme(niveau, ligne["infinitif"], ligne["temps"], p2)
            a, b = _conj.avec_le_pronom(p1, f1), _conj.avec_le_pronom(p2, f2)
            raison = f"« {a} » et « {b} » sont au même temps et au même nombre, mais pas à la même personne"
        else:
            t2 = rng.choice([t for t in ("present", "imparfait", "futur") if t != ligne["temps"]])
            f2 = _forme(niveau, ligne["infinitif"], t2, ligne["personne"])
            f1 = ligne["forme"]
            a, b = _conj.avec_le_pronom(ligne["personne"], f1), _conj.avec_le_pronom(ligne["personne"], f2)
            raison = f"« {a} » est {TEMPS[ligne['temps']]}, « {b} » {TEMPS[t2]} : la même personne, un autre temps"
        if f1 == f2:
            raise Retirer("les deux formes s'écrivent pareil")
    return Squelette(
        genre=f"{NOM}.variation", enonce=f"Qu'est-ce qui change entre « {a} » et « {b} » ?", reponse=CRITERES[critere],
        distracteurs=tuple(v for k, v in CRITERES.items() if k != critere),
        explication=f"{raison} : c'est {CRITERES[critere]} qui change.", cle=("variation", a, b),
    )


GENRES = (determinant, masculin_feminin, singulier_pluriel, accord_gn, pluriel_irregulier, feminin_irregulier,
          sujet_verbe, determinant_cm, transformer_gn, participe_etre, participe_avoir, attribut, variation)
CM = ("CM1", "CM2")
CLASSES_DU_GENRE = {"determinant": ECOLE, "masculin_feminin": ("CP",), "singulier_pluriel": ("CP",),
                    "accord_gn": ECOLE, "pluriel_irregulier": ("CE2", *CM), "feminin_irregulier": ("CE2", *CM),
                    "sujet_verbe": ECOLE, "determinant_cm": CM, "transformer_gn": CM, "participe_etre": CM,
                    "participe_avoir": ("CM2",), "attribut": ("CM2",), "variation": CM}
# les objectifs du programme (francais-cp.yaml…)
_GN = {"CE1": ("francais.ce1.orthographe-grammaticale.01",), "CE2": ("francais.ce2.orthographe-grammaticale.01",)}
ATTENDUS = {
    "determinant": {"CP": ("francais.cp.orthographe-grammaticale.01", "francais.cp.orthographe-grammaticale.02"), **_GN},
    "masculin_feminin": {"CP": ("francais.cp.orthographe-grammaticale.01",)},
    "singulier_pluriel": {"CP": ("francais.cp.orthographe-grammaticale.02",)},
    "accord_gn": {"CP": ("francais.cp.orthographe-grammaticale.03",), **_GN},
    "pluriel_irregulier": {"CE2": ("francais.ce2.orthographe-grammaticale.01",)},
    "feminin_irregulier": {"CE2": ("francais.ce2.orthographe-grammaticale.01",)},
    "sujet_verbe": {"CP": ("francais.cp.orthographe-grammaticale.04",), "CE1": ("francais.ce1.orthographe-grammaticale.02",),
                    "CE2": ("francais.ce2.orthographe-grammaticale.02",)},
}
# le CM1 et le CM2 (francais-cm1.yaml, francais-cm2.yaml)
_CM_ATTENDUS = {
    "determinant": {"CM1": ("classes-variables.02",), "CM2": ("classes-variables.01",)},
    "determinant_cm": {"CM1": ("classes-variables.02",), "CM2": ("classes-variables.01",)},
    "accord_gn": {"CM1": ("accords-gn.01", "accords-gn.05"), "CM2": ("accords-gn.01", "accords-gn.02")},
    "transformer_gn": {"CM1": ("accords-gn.03", "accords-gn.01"), "CM2": ("accords-gn.01",)},
    "pluriel_irregulier": {"CM1": ("accords-gn.01",), "CM2": ("accords-gn.02",)},
    "feminin_irregulier": {"CM1": ("accords-gn.01",), "CM2": ("accords-gn.02",)},
    "sujet_verbe": {"CM1": ("accord-sujet-verbe.03",), "CM2": ("accord-sujet-verbe.02",)},
    "participe_etre": {"CM1": ("accord-sujet-verbe.02",), "CM2": ("conjugaison.02",)},
    "participe_avoir": {"CM2": ("conjugaison.03",)},
    "attribut": {"CM2": ("accord-sujet-verbe.02",)},
    "variation": {"CM1": ("classes-variables.01",), "CM2": ("classes-variables.01",)},
}
for _genre, _classes in _CM_ATTENDUS.items():
    ATTENDUS.setdefault(_genre, {}).update(
        {c: tuple(f"francais.{c.lower()}.{o}" for o in objectifs) for c, objectifs in _classes.items()})

