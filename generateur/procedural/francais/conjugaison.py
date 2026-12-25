"""La conjugaison, du CP au CM2 (lot 1, étape 1.1 : docs/Generateur-Procedural/lot-1-francais.md §3 ; le CM1 et le CM2 :
lot 9, étape 9.4, docs/Generateur-Procedural/lot-9-francais-cm1-cm2.md).

Ce que le programme demande, et rien de plus : au CP, être et avoir au présent ; au CE1, le présent, l'imparfait, le
futur et le passé composé de l'indicatif, d'être, d'avoir et des verbes en -er ; au CE2, en plus, faire, aller, dire,
venir, pouvoir, voir, vouloir, prendre. Les formes se lisent dans la table `francais/conjugaisons` (relue par
l'enseignant, chaque forme comparée à Verbiste) ; les mauvaises réponses sont d'autres formes **du même verbe**, prises
dans la table (jamais une forme inventée) ; l'explication sort de la règle (`francais/terminaisons`).

Au CM1, en plus (le programme du cycle 3) : les verbes du 2e groupe et ceux du 1er groupe dont le radical change ; la
composition du passé composé (l'auxiliaire et le participe passé) ; les marques de temps (-ai-, -i-, -r-) et de
personne. Au CM2 : le passé simple et le plus-que-parfait. Leurs lignes sont dans des tables à part
(`conjugaisons_cm`, `terminaisons_cm`, `marques`), que seuls le CM1 et le CM2 lisent : celles du cycle 2 ne changent pas.
"""

import random

from generateur.procedural import Precision, Retirer, Squelette, distracteurs, tables
from generateur.procedural.francais import CYCLE_2, ECOLE, avant_ou_egale, respecte, une

NOM, TITRE, NOTION, NIVEAU = "conjugaison", "La conjugaison", "conjugaison", "CE1"
MATIERE, NIVEAUX = "francais", ECOLE  # NIVEAU : la classe par défaut ; NIVEAUX : celles où il s'applique
MOTS_CLES = ("conjugaison", "conjuguer", "conjugue", "present de l'indicatif", "au present", "imparfait", "futur",
             "passe compose", "verbe etre", "verbe avoir", "etre et avoir", "terminaison", "infinitif",
             # le CM1 et le CM2
             "passe simple", "plus-que-parfait", "plus que parfait", "2e groupe", "deuxieme groupe", "marque de temps",
             "marques de temps", "marque de personne", "marques de personne", "temps compose", "temps composes",
             "auxiliaire", "participe passe")
# l'accord du participe passé : les accords (étape 9.5)
EXCLUS = ("accord du participe", "accorder le participe", "accord des participes", "accords du participe",
          "participe passe avec", "participes passes avec", "attribut",
          # l'accord du sujet et du verbe : les accords (sur un objectif seul, deux générateurs se valaient)
          "sujet-verbe", "sujet et le verbe", "sujet et verbe", "accord du verbe", "accorder le verbe",
          # la négation, même d'un temps composé : la phrase (lot 9, étape 9.6)
          "negation", "forme negative", "phrase negative", "phrases negatives",
          # repérer le verbe conjugué dans une phrase : les fonctions (étape 9.7)
          "identifier le verbe", "reperer le verbe", "trouver le verbe")
TABLES = ("conjugaisons", "terminaisons")
TABLES_CM = ("conjugaisons_cm", "terminaisons_cm", "marques")
TABLES_PAR_CLASSE = {"CM1": TABLES_CM, "CM2": TABLES_CM}
# les notions précises, de la plus précise à la plus générale : un temps, des verbes, une sorte de question. Le temps et
# les verbes choisissent la ligne de la question ; les mauvaises réponses peuvent venir d'un autre temps (l'erreur
# typique). La terminaison n'est demandée qu'au présent et à l'imparfait, et aux verbes en -er.
PRECISIONS = (
    # le CM1 et le CM2
    Precision(r"\bmarques? de (?:temps|personne)", "les marques de temps et de personne", ("marque",)),
    Precision(r"\btemps composes?\b|participes? passes?|\bauxiliaires? et (?:le |les )?participes?|composition",
              "l'auxiliaire et le participe passé", ("composition",)),
    Precision(r"\bpasse simple\b", "le passé simple", ("forme", "terminaison"), (("temps", ("passe_simple",)),)),
    Precision(r"plus-que-parfait|plus que parfait", "le plus-que-parfait", ("forme", "composition"),
              (("temps", ("plus_que_parfait",)),)),
    Precision(r"\b(?:2e|deuxieme|second) groupe|verbes? en -?ir\b", "les verbes du 2e groupe", (), (("groupe", ("2",)),)),
    Precision(r"verbes? en -(?:cer|ger|yer|eler|eter)\b|radicaux? (?:qui )?changent|radical (?:qui )?change|"
              r"variations? du radical",
              "les verbes dont le radical change", ("forme",), (("infinitif", ("manger", "commencer", "appeler", "jeter",
                                                                            "acheter", "lever", "céder", "nettoyer",
                                                                            "essuyer")),)),
    # du CP au CE2
    Precision(r"\bpasse compose\b", "le passé composé", ("forme",), (("temps", ("passe_compose",)),)),
    Precision(r"\bimparfait\b", "l'imparfait", ("forme", "terminaison"), (("temps", ("imparfait",)),)),
    Precision(r"\bfutur\b", "le futur", ("forme",), (("temps", ("futur",)),)),
    Precision(r"\bpresent\b", "le présent", ("forme", "terminaison"), (("temps", ("present",)),)),
    Precision(r"\betre et avoir\b|\bavoir et etre\b|\bauxiliaires? (?:etre|avoir)\b", "être et avoir", (),
              (("infinitif", ("être", "avoir")),)),
    Precision(r"\bverbes? etre\b", "le verbe être", (), (("infinitif", ("être",)),)),
    Precision(r"\bverbes? avoir\b", "le verbe avoir", (), (("infinitif", ("avoir",)),)),
    Precision(r"verbes? en -?er\b|\b(?:1er|premier) groupe", "les verbes en -er", (), (("groupe", ("1",)),)),
    Precision(r"verbes? irreguliers?|\b(?:3e|troisieme) groupe", "les verbes irréguliers", (), (("groupe", ("3",)),)),
    Precision(r"\binfinitif", "l'infinitif", ("infinitif",)),
    Precision(r"\bterminaisons?\b|\bradical\b(?! (?:qui )?change)", "le radical et la terminaison", ("terminaison",)),
    Precision(r"\b(?:reconnaitre|trouver|identifier) (?:le|les) temps\b|\bquel temps\b", "reconnaître le temps",
              ("temps",)),
)

TEMPS = {"present": ("au présent", "le présent"), "imparfait": ("à l'imparfait", "l'imparfait"),
         "futur": ("au futur", "le futur"), "passe_compose": ("au passé composé", "le passé composé"),
         "passe_simple": ("au passé simple", "le passé simple"),
         "plus_que_parfait": ("au plus-que-parfait", "le plus-que-parfait")}
# les temps qu'une classe connait : le passé simple et le plus-que-parfait au CM2 (jamais une mauvaise réponse d'un temps
# pas encore appris)
TEMPS_DU_CM2 = ("passe_simple", "plus_que_parfait")


def temps_de_la_classe(niveau: str) -> tuple[str, ...]:
    return tuple(t for t in TEMPS if niveau == "CM2" or t not in TEMPS_DU_CM2)


# les verbes du 1er groupe dont le radical change (le CM1) : ce qui change, pour l'explication
RADICAUX = {"appeler": "le l se double devant un e muet (j'appelle, nous appelons)",
            "jeter": "le t se double devant un e muet (je jette, nous jetons)",
            "acheter": "le e devient è devant un e muet (j'achète, nous achetons)",
            "lever": "le e devient è devant un e muet (je lève, nous levons)",
            "céder": "le é devient è devant un e muet (je cède, nous cédons)",
            "nettoyer": "le y devient i devant un e muet (je nettoie, nous nettoyons)",
            "essuyer": "le y devient i devant un e muet (j'essuie, nous essuyons)",
            "manger": "le g garde le son « je » devant a et o grâce au e (nous mangeons)",
            "commencer": "le c garde le son « se » devant a et o grâce à la cédille (nous commençons)"}
AUXILIAIRES_ETRE = ("est", "sont", "était", "étaient")
VOYELLES = "aeéèêiîoôuy"
# « elle » et « elles » lisent les lignes de il et ils, sauf au passé composé avec être (allé / allée)
AUSSI = {"il": "elle", "ils": "elles"}


def _table(nom: str) -> tables.Table:
    return tables.charger(MATIERE, nom)


def au_cm(niveau: str) -> bool:
    return niveau in ("CM1", "CM2")


def lignes(niveau: str, criteres: dict | None = None, **egalites) -> list[dict]:
    """Les lignes des tables des conjugaisons qui servent à cette classe (et qui respectent les critères d'une notion
    précise, s'il y en a) ; au CM1 et au CM2, celles de leur table en plus."""
    noms = ("conjugaisons", "conjugaisons_cm") if au_cm(niveau) else ("conjugaisons",)
    return [l for nom in noms for l in _table(nom).filtrer(**egalites)
            if avant_ou_egale(niveau, l["depuis"]) and respecte(l, criteres)]


def avec_le_pronom(pronom: str, forme: str) -> str:
    """« je » + « aime » → « j'aime » ; « nous » + « chantons » → « nous chantons »."""
    return f"j'{forme}" if pronom == "je" and forme[0] in VOYELLES else f"{pronom} {forme}"


def pronom_du_trou(pronom: str, forme: str) -> str:
    """Le pronom devant le trou de l'énoncé : « j'… » devant une voyelle, « je … » sinon."""
    return "j'…" if pronom == "je" and forme[0] in VOYELLES else f"{pronom} …"


def _pronom(rng: random.Random, ligne: dict) -> str:
    etre = ligne["temps"] in ("passe_compose", "plus_que_parfait") and ligne["forme"].split()[0] in AUXILIAIRES_ETRE
    if ligne["personne"] in AUSSI and not etre:
        return rng.choice((ligne["personne"], AUSSI[ligne["personne"]]))
    return ligne["personne"]


def _terminaison(temps: str, personne: str, groupe: str = "1") -> str:
    """La terminaison d'un verbe en -er (la table du cycle 2 ; le passé simple : celle du CM) ou du 2e groupe."""
    if groupe == "1" and temps in ("present", "imparfait", "futur"):
        return _table("terminaisons").filtrer(temps=temps, personne=personne)[0]["terminaison"]
    return _table("terminaisons_cm").filtrer(groupe=groupe, temps=temps, personne=personne)[0]["terminaison"]


def regle(ligne: dict, pronom: str) -> str:
    """La règle qui donne la forme : pour une explication."""
    temps, forme, groupe = ligne["temps"], ligne["forme"], ligne["groupe"]
    ecrite = avec_le_pronom(pronom, forme)
    if temps in ("passe_compose", "plus_que_parfait"):
        auxiliaire, participe = forme.split(" ", 1)
        aux = "être" if auxiliaire in AUXILIAIRES_ETRE else "avoir"
        temps_aux = "au présent" if temps == "passe_compose" else "à l'imparfait"
        return (f"{TEMPS[temps][0].capitalize()}, on écrit l'auxiliaire {aux} {temps_aux} ({auxiliaire}), puis le "
                f"participe passé {participe} : {ecrite}.")
    if groupe == "1":
        radical = f" Attention, le radical change : {RADICAUX[ligne['infinitif']]}." if (
            ligne["infinitif"] in RADICAUX and temps in ("present", "futur")) else ""
        return (f"{TEMPS[temps][0].capitalize()}, avec « {pronom} », les verbes en -er se terminent par "
                f"{_terminaison(temps, ligne['personne'])} : {ecrite}.{radical}")
    if groupe == "2":
        return (f"{TEMPS[temps][0].capitalize()}, avec « {pronom} », les verbes du 2e groupe (comme finir : nous "
                f"finissons) se terminent par {_terminaison(temps, ligne['personne'], '2')} : {ecrite}.")
    sorte = "est irrégulier : il s'apprend par cœur" if groupe == "3" else "s'apprend par cœur"
    return f"Le verbe {ligne['infinitif']} {sorte}. {TEMPS[temps][0].capitalize()}, avec « {pronom} » : {ecrite}."


# --- les genres --------------------------------------------------------------------------------------------

def forme(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Complète au présent : nous … (chanter) » → chantons ; les mauvaises réponses : les autres personnes du
    même temps (chante, chantez, chantent : l'erreur la plus fréquente), puis la même personne à un autre temps."""
    ligne = une(rng, lignes(niveau, criteres))
    pronom = _pronom(rng, ligne)
    meme_temps = [l["forme"] for l in lignes(niveau, infinitif=ligne["infinitif"], temps=ligne["temps"])
                  if l["personne"] != ligne["personne"]]
    autres_temps = [l["forme"] for l in lignes(niveau, infinitif=ligne["infinitif"], personne=ligne["personne"])
                    if l["temps"] != ligne["temps"]]
    rng.shuffle(meme_temps)
    rng.shuffle(autres_temps)
    return Squelette(
        genre=f"{NOM}.forme",
        enonce=f"Complète {TEMPS[ligne['temps']][0]} : {pronom_du_trou(pronom, ligne['forme'])} ({ligne['infinitif']})",
        reponse=ligne["forme"],
        distracteurs=distracteurs(ligne["forme"], meme_temps + autres_temps),
        explication=regle(ligne, pronom),
        cle=("forme", ligne["infinitif"], ligne["temps"], pronom),
    )


def temps(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« À quel temps est le verbe : nous chanterons ? » → le futur ; les mauvaises réponses : les trois autres temps.
    Une forme que la même personne écrit pareil à un autre temps serait ambiguë : tirée à nouveau."""
    ligne = une(rng, lignes(niveau, criteres))
    autres = lignes(niveau, infinitif=ligne["infinitif"], personne=ligne["personne"])
    if [l["temps"] for l in autres if l["forme"] == ligne["forme"]] != [ligne["temps"]]:
        raise Retirer("la même forme à deux temps")
    pronom = _pronom(rng, ligne)
    ecrite = avec_le_pronom(pronom, ligne["forme"])
    autres_temps = [TEMPS[t][1] for t in temps_de_la_classe(niveau) if t != ligne["temps"]]
    rng.shuffle(autres_temps)
    return Squelette(
        genre=f"{NOM}.temps",
        enonce=f"À quel temps est le verbe : {ecrite} ?",
        reponse=TEMPS[ligne["temps"]][1],
        distracteurs=tuple(autres_temps[:3]),
        explication=f"« {ecrite} » est {TEMPS[ligne['temps']][0]}. " + regle(ligne, pronom),
        cle=("temps", ligne["infinitif"], ligne["temps"], ligne["personne"]),
    )


def infinitif(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Quel est l'infinitif du verbe : ils jouaient ? » → jouer ; les mauvaises réponses : d'autres formes du même
    verbe (joue, jouait, jouons), qui ne sont pas l'infinitif."""
    ligne = une(rng, lignes(niveau, criteres))
    pronom = _pronom(rng, ligne)
    autres = [l["forme"] for l in lignes(niveau, infinitif=ligne["infinitif"]) if l["forme"] != ligne["forme"]]
    rng.shuffle(autres)
    ecrite = avec_le_pronom(pronom, ligne["forme"])
    # une forme écrite pareil à deux temps (« tu choisis » : présent et passé simple, au CM2) : une seule question, la clé
    # du premier de ces temps
    pareils = [l["temps"] for l in lignes(niveau, infinitif=ligne["infinitif"], personne=ligne["personne"])
               if l["forme"] == ligne["forme"]]
    temps_de_la_cle = min(pareils, key=list(TEMPS).index)
    return Squelette(
        genre=f"{NOM}.infinitif",
        enonce=f"Quel est l'infinitif du verbe : {ecrite} ?",
        reponse=ligne["infinitif"],
        distracteurs=distracteurs(ligne["infinitif"], autres),
        explication=(f"L'infinitif est le nom du verbe, celui du dictionnaire : « {ecrite} » est une forme du verbe "
                     f"{ligne['infinitif']}."),
        cle=("infinitif", ligne["infinitif"], temps_de_la_cle, ligne["personne"]),
    )


def terminaison(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« Quelle est la terminaison de : vous chantez ? » → -ez ; verbes en -er, au présent et à l'imparfait (au futur,
    les manuels ne coupent pas tous le mot au même endroit) ; les mauvaises réponses : les terminaisons des autres
    personnes au même temps."""
    possibles = ("present", "imparfait") + (("passe_simple",) if niveau == "CM2" else ())
    temps_ = une(rng, [t for t in possibles if t in (criteres or {}).get("temps", (t,))])
    ligne = une(rng, lignes(niveau, criteres, groupe="1", temps=temps_))
    pronom = _pronom(rng, ligne)
    bonne = _terminaison(temps_, ligne["personne"])
    table = "terminaisons" if temps_ != "passe_simple" else "terminaisons_cm"
    autres = [t["terminaison"] for t in _table(table).filtrer(temps=temps_) if t["terminaison"] != bonne]
    rng.shuffle(autres)
    radical = ligne["forme"][: -len(bonne) + 1]
    return Squelette(
        genre=f"{NOM}.terminaison",
        enonce=f"Quelle est la terminaison de : {avec_le_pronom(pronom, ligne['forme'])} ?",
        reponse=bonne,
        distracteurs=distracteurs(bonne, autres),
        explication=f"Le radical est « {radical} », la terminaison {bonne}. " + regle(ligne, pronom),
        cle=("terminaison", ligne["infinitif"], temps_, ligne["personne"]),
    )


def composition(rng: random.Random, niveau: str = "CM1", criteres: dict | None = None) -> Squelette:
    """Un temps composé (le CM1 : le passé composé ; le CM2 : le plus-que-parfait aussi) : « Quel auxiliaire est employé
    dans : ils sont venus ? » → être ; « Quel est le participe passé dans : nous avons pris ? » → pris ; au CM2, « À
    quel temps est l'auxiliaire dans : elle avait vu ? » → à l'imparfait. Jamais être ni avoir eux-mêmes (« nous avons
    été » : l'infinitif serait aussi un auxiliaire)."""
    composes = [t for t in ("passe_compose", "plus_que_parfait") if t in temps_de_la_classe(niveau)
                and t in (criteres or {}).get("temps", (t,))]
    ligne = une(rng, [l for t in composes for l in lignes(niveau, criteres, temps=t)
                      if l["infinitif"] not in ("être", "avoir")])
    pronom = _pronom(rng, ligne)
    ecrite = avec_le_pronom(pronom, ligne["forme"])
    auxiliaire, participe = ligne["forme"].split(" ", 1)
    aux = "être" if auxiliaire in AUXILIAIRES_ETRE else "avoir"
    sortes = ["auxiliaire", "participe"] + (["temps de l'auxiliaire"] if niveau == "CM2" else [])
    sorte = rng.choice(sortes)
    if sorte == "auxiliaire":
        enonce, reponse = f"Quel auxiliaire est employé dans : {ecrite} ?", aux
        mauvaises = ["avoir" if aux == "être" else "être", ligne["infinitif"], participe]
    elif sorte == "participe":
        enonce, reponse = f"Quel est le participe passé dans : {ecrite} ?", participe
        autres = [l["forme"] for l in lignes(niveau, infinitif=ligne["infinitif"], personne=ligne["personne"])
                  if " " not in l["forme"]]
        rng.shuffle(autres)
        mauvaises = [auxiliaire, ligne["infinitif"], *autres]
    else:
        temps_aux = "present" if ligne["temps"] == "passe_compose" else "imparfait"
        enonce, reponse = f"À quel temps est l'auxiliaire dans : {ecrite} ?", TEMPS[temps_aux][0]
        mauvaises = [TEMPS[t][0] for t in ("present", "imparfait", "futur", "passe_simple") if t != temps_aux]
    return Squelette(
        genre=f"{NOM}.composition", enonce=enonce, reponse=reponse,
        distracteurs=distracteurs(reponse, mauvaises),
        explication=f"« {ecrite} » est {TEMPS[ligne['temps']][0]}. " + regle(ligne, pronom),
        cle=("composition", sorte, ligne["infinitif"], ligne["temps"], ligne["personne"]),
    )


def marque(rng: random.Random, niveau: str = "CM1", criteres: dict | None = None) -> Squelette:
    """La marque de temps ou de personne (le CM1, le CM2), à l'imparfait et au futur : « Quelle est la marque de temps
    dans : nous chantions ? » → -i- ; « Quelle est la marque de personne dans : ils finiront ? » → -ont. Les mauvaises
    réponses : les autres marques. Une forme où la terminaison n'est pas marque de temps + marque de personne : tirée
    à nouveau (aucune dans les tables, mais jamais supposé)."""
    temps_ = une(rng, [t for t in ("imparfait", "futur") if t in (criteres or {}).get("temps", (t,))])
    ligne = une(rng, lignes(niveau, criteres, temps=temps_))
    m = _table("marques").filtrer(temps=temps_, personne=ligne["personne"])[0]
    de_temps, de_personne = m["marque_de_temps"], m["marque_de_personne"]
    if not ligne["forme"].endswith(de_temps.strip("-") + de_personne.strip("-")):
        raise Retirer("la terminaison ne se coupe pas en marque de temps et marque de personne")
    pronom = _pronom(rng, ligne)
    ecrite = avec_le_pronom(pronom, ligne["forme"])
    toutes = _table("marques").lignes
    if rng.random() < 0.5:
        sorte, reponse = "temps", de_temps
        mauvaises = [x for x in dict.fromkeys(l["marque_de_temps"] for l in toutes) if x != de_temps] + [de_personne]
    else:
        sorte, reponse = "personne", de_personne
        mauvaises = [l["marque_de_personne"] for l in toutes if l["temps"] == temps_ and l["marque_de_personne"] != de_personne]
        rng.shuffle(mauvaises)
        mauvaises = [de_temps, *mauvaises]
    return Squelette(
        genre=f"{NOM}.marque", enonce=f"Quelle est la marque de {sorte} dans : {ecrite} ?", reponse=reponse,
        distracteurs=distracteurs(reponse, mauvaises),
        explication=(f"« {ecrite} » est {TEMPS[temps_][0]} : la terminaison est la marque de temps {de_temps}, puis la "
                     f"marque de personne {de_personne}."),
        cle=("marque", sorte, ligne["infinitif"], temps_, ligne["personne"]),
    )


GENRES = (forme, temps, infinitif, terminaison, composition, marque)
# au CP, seulement conjuguer être et avoir au présent ; la composition et les marques au CM1
CLASSES_DU_GENRE = {"forme": ECOLE, "temps": ECOLE[1:], "infinitif": ECOLE[1:], "terminaison": ECOLE[1:],
                    "composition": ("CM1", "CM2"), "marque": ("CM1", "CM2")}
# les objectifs du programme (francais-cp.yaml…) : conjuguer ; identifier le radical et la terminaison, trouver
# l'infinitif
ATTENDUS = {
    "forme": {"CP": ("francais.cp.orthographe-grammaticale.06",), "CE1": ("francais.ce1.orthographe-grammaticale.04",),
              "CE2": ("francais.ce2.orthographe-grammaticale.03",)},
    "temps": {"CE1": ("francais.ce1.orthographe-grammaticale.04",), "CE2": ("francais.ce2.orthographe-grammaticale.03",)},
    "infinitif": {"CE1": ("francais.ce1.orthographe-grammaticale.03",),
                  "CE2": ("francais.ce2.orthographe-grammaticale.04",)},
    "terminaison": {"CE1": ("francais.ce1.orthographe-grammaticale.03",),
                    "CE2": ("francais.ce2.orthographe-grammaticale.04",)},
}
# le CM1 et le CM2 (francais-cm1.yaml, francais-cm2.yaml) : les conjugaisons à mémoriser, le radical qui change, les
# marques de personne ; la composition des temps composés ; la marque de temps et la marque de personne
_CM = {
    "forme": {"CM1": ("conjugaison.07", "conjugaison.06", "conjugaison.04", "accord-sujet-verbe.04"),
              "CM2": ("accord-sujet-verbe.03", "conjugaison.06")},
    "temps": {"CM1": ("conjugaison.07",), "CM2": ("accord-sujet-verbe.03",)},
    "infinitif": {"CM1": ("conjugaison.01",)},
    "terminaison": {"CM1": ("conjugaison.03", "conjugaison.04"), "CM2": ("conjugaison.05",)},
    "composition": {"CM1": ("conjugaison.01",), "CM2": ("conjugaison.01",)},
    "marque": {"CM1": ("conjugaison.03", "conjugaison.05"), "CM2": ("conjugaison.05",)},
}
for _genre, _classes in _CM.items():
    ATTENDUS.setdefault(_genre, {}).update(
        {c: tuple(f"francais.{c.lower()}.{o}" for o in objectifs) for c, objectifs in _classes.items()})
