"""Le dialogue en anglais (lot 3, étape 3.3 : docs/Generateur-Procedural/lot-3-anglais.md §6). Le programme de
langues vivantes de 2026 : reconnaître de simples salutations et quelques formules de politesse ; saluer, remercier,
clore une conversation ; (A1) répondre à des questions très simples, de manière ritualisée.

Deux tables relues par l'enseignant (donnees/anglais/) : les formules (« Thank you », et la situation où on la dit :
« pour remercier ») ; les questions ritualisées et leur réponse (« How old are you? » → « I'm seven years old »), celles
des exemples du programme. Trois genres :

- les formules, dans les deux sens : « En anglais, que dit-on pour remercier ? » → Thank you ; « Que veut dire « Good
  night » ? » → bonne nuit. Jamais deux formules d'un même moment dans une question (Hello et Good morning en
  arrivant : les deux seraient justes) ;
- la question et sa réponse : « On te demande « How old are you? ». Quelle réponse convient ? » → I'm seven years old ; les
  mauvaises réponses sont les réponses des autres questions, chacune ne répond qu'à la sienne ;
- la réponse et sa question : « On te répond « It's sunny ». Quelle était la question ? » → How's the weather?

La première mauvaise réponse est celle qui ressemble le plus à la bonne (How are you? et How old are you?), comme au
vocabulaire ; l'explication la signale. Jamais une question à laquelle oui et non répondent (règle 15).

Au CP et au CE1, à l'écoute (étape 3.5) : les formules seulement, « Écoute. Que veut dire ce que tu entends ? » → merci.
"""

import random

from generateur.procedural import Precision, Squelette, distracteurs, tables
from generateur.procedural.anglais import A_L_ECOUTE, A_L_ECRIT, CYCLE_2, ecart, respecte, se_confondent, se_recoupent

NOM, TITRE, NOTION, NIVEAU = "dialogue", "Le dialogue en anglais", "le dialogue en anglais", "CE2"
MATIERE, NIVEAUX = "anglais", CYCLE_2  # NIVEAU : la classe par défaut ; NIVEAUX : celles où il s'applique
TABLES = ("formules", "questions")
MOTS_CLES = ("dialogue", "conversation", "saluer", "salutation", "bonjour", "au revoir", "prendre conge", "politesse",
             "merci", "feliciter", "greeting", "hello", "goodbye", "thank you", "questions ritualisees",
             "les questions en anglais", "questions-reponses", "questions et reponses", "repondre a une question",
             "repondre a des questions", "repondre aux questions", "poser des questions", "se presenter", "how are you", "what's your name",
             "how old are you")
# les notions précises (texte sans accents) ; « saluer » ne demande pas comment féliciter (« saluer et remercier » : les
# deux listes réunies)
SALUER = ("en arrivant", "en arrivant ou en partant", "en partant")
PRECISIONS = (
    Precision(r"\bsalu\w*|\bbonjour\b|\bau revoir\b|\bprendre conge\b|\bgreetings?\b|\bhello\b|\bgoodbye\b", "saluer",
              ("formules",), (("quand", SALUER),)),
    Precision(r"\bpolitesse\b|\bremerci\w*|\bmerci\b|\bthank you\b", "les formules de politesse", ("formules",),
              (("quand", (*SALUER, "par politesse")),)),
    Precision(r"\bformules?\b|\bfeliciter\b", "les formules", ("formules",)),
    Precision(r"\bse presenter\b", "se présenter", ("reponses", "questions"), (("sujet", ("soi",)),)),
    Precision(r"\bquestions? ritualisees?\b|\bles questions en anglais\b|\bposer des questions\b|"
              r"\bquestions?[- ](?:et )?reponses?\b|\brepondre\b|\bhow are you\b|\bwhat's your name\b|\bhow old are you\b", "les questions ritualisées",
              ("reponses", "questions")),
)


def _autres(lignes: list[dict], ligne: dict, colonne: str, colonnes: tuple[str, ...], rng: random.Random,
            exclues=lambda l: False) -> list[dict]:
    """Les autres lignes, la plus proche de `ligne` d'abord (le moins de lettres à changer dans `colonne`, à égalité
    tirée au sort), puis les autres au hasard ; jamais une qui se recoupe avec elle dans l'une des `colonnes` (Welcome
    et You're welcome : N3 le signalerait), ni une `exclues`."""
    autres = [l for l in lignes if l is not ligne and not exclues(l)
              and not any(se_recoupent(ligne[c], l[c]) for c in colonnes)]
    rng.shuffle(autres)
    autres.sort(key=lambda l: ecart(ligne[colonne], l[colonne]))  # un tri stable : à égalité, l'ordre tiré au sort
    piege, reste = autres[0], autres[1:]
    rng.shuffle(reste)
    return [piege] + reste


def _moments(ligne: dict) -> set[str]:
    """« en arrivant ou en partant » → {« en arrivant », « en partant »}."""
    return set(ligne["quand"].split(" ou "))


def _quand(ligne: dict) -> str:
    """« : on le dit pour remercier » ; « : on le dit le matin » (Good morning, « pour dire bonjour le matin ») ; rien
    quand la situation redit le sens (« pour dire au revoir »)."""
    reste = ligne["situation"].removeprefix(f"pour dire {ligne['francais']}").strip()
    return f" : on le dit {reste}" if reste else ""


# --- les genres ------------------------------------------------------------------------------------------------

def formules(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« En anglais, que dit-on pour remercier ? » → Thank you ; « Que veut dire « Good night » ? » → bonne nuit. Les
    mauvaises réponses : des formules d'un autre moment (jamais Good morning pour dire au revoir). Au CP et au CE1, la
    formule s'entend : « Écoute. Que veut dire ce que tu entends ? » → merci. `criteres` : seulement saluer."""
    lignes = list(tables.charger(MATIERE, "formules").lignes)
    ligne = rng.choice([l for l in lignes if respecte(l, criteres)])
    en, moments = ligne["anglais"], _moments(ligne)
    candidats = _autres(lignes, ligne, "anglais", ("anglais", "francais"), rng,
                        exclues=lambda l: bool(_moments(l) & moments))
    if niveau in A_L_ECOUTE:
        return Squelette(genre=f"{NOM}.formules", enonce="Écoute. Que veut dire ce que tu entends ?", ecoute=en,
                         reponse=ligne["francais"],
                         distracteurs=distracteurs(ligne["francais"], [l["francais"] for l in candidats]),
                         explication=f"Ce que tu as entendu veut dire {ligne['francais']}{_quand(ligne)}.",
                         cle=("formules", "entendre", en), sujet=("formules", en))
    if rng.random() < 0.5:
        enonce, reponse = f"En anglais, que dit-on {ligne['situation']} ?", en
        faux, sens = distracteurs(en, [l["anglais"] for l in candidats]), "dire"
    else:
        enonce, reponse = f"Que veut dire « {en} » ?", ligne["francais"]
        faux, sens = distracteurs(reponse, [l["francais"] for l in candidats]), "comprendre"
    piege = candidats[0]
    explication = f"« {en} » veut dire {ligne['francais']}{_quand(ligne)}."
    if se_confondent(en, piege["anglais"]):
        explication += f" Attention : « {piege['anglais']} » veut dire {piege['francais']}."
    return Squelette(genre=f"{NOM}.formules", enonce=enonce, reponse=reponse, distracteurs=faux,
                     explication=explication, cle=("formules", sens, en), sujet=("formules", en),
                     propositions_en_anglais=sens == "dire")


def reponses(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« On te demande « How old are you? ». Quelle réponse convient ? » → I'm seven years old ; les mauvaises réponses :
    les réponses des autres questions, la plus ressemblante d'abord. Pas « Que réponds-tu ? » : l'élève n'habite pas à
    Boston. `criteres` : se présenter (le nom, l'âge, où l'on habite, comment on va)."""
    lignes = list(tables.charger(MATIERE, "questions").lignes)
    ligne = rng.choice([l for l in lignes if respecte(l, criteres)])
    candidats = _autres(lignes, ligne, "reponse", ("question", "reponse"), rng)
    piege = candidats[0]
    explication = (f"« {ligne['question']} » veut dire : {ligne['francais']} On répond « {ligne['reponse']} ». "
                   f"Attention : « {piege['reponse']} » répond à « {piege['question']} ».")
    faux = distracteurs(ligne["reponse"], [l["reponse"] for l in candidats])
    return Squelette(genre=f"{NOM}.reponses", enonce=f"On te demande « {ligne['question']} ». Quelle réponse convient ?",
                     reponse=ligne["reponse"], distracteurs=faux, explication=explication,
                     cle=("reponses", ligne["question"]), sujet=("questions", ligne["question"]),
                     propositions_en_anglais=True)


def questions(rng: random.Random, niveau: str = NIVEAU, criteres: dict | None = None) -> Squelette:
    """« On te répond « It's sunny ». Quelle était la question ? » → How's the weather? ; les mauvaises réponses : les
    autres questions, la plus ressemblante d'abord (How are you? et How old are you?)."""
    lignes = list(tables.charger(MATIERE, "questions").lignes)
    ligne = rng.choice([l for l in lignes if respecte(l, criteres)])
    candidats = _autres(lignes, ligne, "question", ("question", "reponse"), rng)
    piege = candidats[0]
    explication = (f"« {ligne['reponse']} » répond à « {ligne['question']} », qui veut dire : {ligne['francais']} "
                   f"Attention : « {piege['question']} » veut dire : {piege['francais']}")
    faux = distracteurs(ligne["question"], [l["question"] for l in candidats])
    enonce = f"On te répond « {ligne['reponse']} ». Quelle était la question ?"
    return Squelette(genre=f"{NOM}.questions", enonce=enonce, reponse=ligne["question"], distracteurs=faux,
                     explication=explication, cle=("questions", ligne["question"]), sujet=("questions", ligne["question"]),
                     propositions_en_anglais=True)


GENRES = (formules, reponses, questions)
CLASSES_DU_GENRE = {"formules": CYCLE_2, "reponses": A_L_ECRIT, "questions": A_L_ECRIT}
# au CE2 : reconnaître de simples salutations et quelques formules de politesse, saluer, remercier, clore une
# conversation ; les formules d'encouragement et de félicitations (Well done) ; (A1) répondre à des questions très
# simples, de manière ritualisée ; demander de ses nouvelles et en donner ; les pronoms interrogatifs
DES_FORMULES = ("anglais.ce2.conversation.01", "anglais.ce2.conversation.04", "anglais.ce2.conversation.05",
                "anglais.ce2.conversation.06", "anglais.ce2.conversation.09", "anglais.ce2.mots-familiers.03",
                "anglais.ce2.mots-familiers.04", "anglais.ce2.echanger-informations.02")
DES_QUESTIONS = ("anglais.ce2.echanger-informations.05", "anglais.ce2.conversation.02", "anglais.ce2.mots-familiers.05",
                 "anglais.ce2.echanger-informations.02")
# au CP et au CE1, à l'écoute : les mêmes formules, reconnues à l'oreille
A_L_ORAL = {"CP": ("anglais.cp.conversation.01", "anglais.cp.conversation.02", "anglais.cp.conversation.03",
                   "anglais.cp.conversation.04", "anglais.cp.conversation.06", "anglais.cp.mots-familiers.03",
                   "anglais.cp.echanger-informations.02"),
            "CE1": ("anglais.ce1.conversation.01", "anglais.ce1.conversation.02", "anglais.ce1.conversation.04",
                    "anglais.ce1.conversation.05", "anglais.ce1.conversation.06", "anglais.ce1.conversation.09",
                    "anglais.ce1.mots-familiers.03", "anglais.ce1.mots-familiers.04",
                    "anglais.ce1.echanger-informations.02")}
ATTENDUS = {"formules": {**A_L_ORAL, "CE2": DES_FORMULES}, "reponses": {"CE2": DES_QUESTIONS},
            "questions": {"CE2": DES_QUESTIONS}}
