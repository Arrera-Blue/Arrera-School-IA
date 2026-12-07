"""La voix des exercices (E5) : fabriquée sur le PC enseignant par Piper, rangée dans la page en MP3.

Le poste de l'élève ne fait que jouer des fichiers son : aucune voix à installer, rien en ligne, la même voix
partout. La page mélange les propositions : on fabrique donc un morceau par texte (énoncé, chaque proposition,
explication) et les quelques phrases fixes (« A : », « Ta réponse : B. »…), que la page enchaîne dans l'ordre
affiché.

Sans Piper ou sans voix (réglage `lecture.voix` vide, fichier absent), la page se rend sans audio et retombe sur
la voix du navigateur (gabarit). La voix ne fait jamais échouer un rendu.

L'anglais (lot 3, étape 3.4) : dans un exercice d'anglais du générateur procédural, ce qui est entre guillemets
(« Que veut dire « Tuesday » ? ») et les propositions entièrement en anglais (`meta.questions[i]
.propositions_en_anglais`) sont lus par une voix anglaise (réglage `lecture.anglais`), le reste par la voix
française ; un morceau colle les deux voix. Sans voix anglaise, une telle page retombe sur la voix du navigateur,
qui prend une voix anglaise de l'ordinateur pour ces morceaux. Les exercices d'anglais du modèle seul ne marquent
rien : ils sont lus comme avant, par la voix française.

À l'écoute (le CP et le CE1 : étape 3.5), l'anglais d'une question (`ecoute`) n'est écrit nulle part : c'est un morceau
de plus, lu par la voix anglaise, après l'énoncé, puis avant l'explication, et autant de fois que l'élève le demande.

Essai à l'oreille :
    python -m generateur.moteur.lecture "Quelle fraction est égale à 3/4 ?" --sortie essai.mp3
    python -m generateur.moteur.lecture "Que veut dire « Tuesday » ?" --anglais --sortie essai.mp3
"""

import argparse
import base64
import hashlib
import io
import os
import re
import sys
import threading
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from generateur.moteur import config

LETTRES = "ABCD"
# compression MP3 de libsndfile (0 à 1, 1 refusé) : 0,8 ≈ 4,5 Ko par seconde de voix, sans perte audible
COMPRESSION = 0.8
# le silence entre la voix française et la voix anglaise, dans un même morceau ; et au début d'un morceau où il y a de
# l'anglais : un mot seul qui commence par une voyelle (« eye ») démarre d'un coup, le début se perdrait au haut-parleur
PAUSE_S = 0.15
# l'anglais d'un exercice d'anglais du générateur : entre guillemets (« Que veut dire « Tuesday » ? »)
GUILLEMETS = re.compile(r"«(\s*)(.+?)(\s*)»")


def phrases_fixes(nb_lettres: int = len(LETTRES)) -> dict[str, str]:
    fixes = {"juste": "Ta réponse est juste.", "explication": "Explication :"}
    for lettre in LETTRES[:nb_lettres]:
        fixes[f"lettre_{lettre}"] = f"{lettre} :"
        fixes[f"choisie_{lettre}"] = f"Ta réponse : {lettre}."
        fixes[f"bonne_{lettre}"] = f"La bonne réponse est {lettre}."
    return fixes


LETTRE = "a-zàâçéèêëîïôûùüœ"
ROMAINS = {"I": 1, "V": 5, "X": 10}
ORDINAUX = ("premier", "deuxième", "troisième", "quatrième", "cinquième", "sixième", "septième", "huitième", "neuvième",
            "dixième", "onzième", "douzième", "treizième", "quatorzième", "quinzième", "seizième", "dix-septième",
            "dix-huitième", "dix-neuvième", "vingtième", "vingt et unième")


def ordinal(romain: str) -> str:
    """« XIV » → « quatorzième » ; « I » → « premier »."""
    valeurs = [ROMAINS[c] for c in romain]
    n = sum(-v if i + 1 < len(valeurs) and v < valeurs[i + 1] else v for i, v in enumerate(valeurs))
    return ORDINAUX[n - 1] if 1 <= n <= len(ORDINAUX) else romain


# les maths du cycle 2 (lot 5, étape 5.0) : une fraction se dit par son nom (« 3/4 » : trois quarts) ; les unités, les
# heures et les euros en toutes lettres ; les signes de calcul en mots
FRACTIONS = {"2": ("demi", "demis"), "3": ("tiers", "tiers"), "4": ("quart", "quarts"), "5": ("cinquième", "cinquièmes"),
             "6": ("sixième", "sixièmes"), "7": ("septième", "septièmes"), "8": ("huitième", "huitièmes"),
             "9": ("neuvième", "neuvièmes"), "10": ("dixième", "dixièmes"), "11": ("onzième", "onzièmes"),
             "12": ("douzième", "douzièmes"), "100": ("centième", "centièmes"), "1000": ("millième", "millièmes")}
UNITES = {"km": "kilomètre", "dm": "décimètre", "cm": "centimètre", "mm": "millimètre", "m": "mètre", "kg": "kilogramme",
          "g": "gramme", "t": "tonne", "dL": "décilitre", "cL": "centilitre", "mL": "millilitre", "L": "litre"}


def _singulier(nombre: str) -> bool:
    """« 1 mètre », « 1,5 mètre », « 0,5 litre » ; mais « 21 mètres », « 2 mètres »."""
    return bool(re.fullmatch(r"[01](,\d+)?", nombre))


def _unite(nom: str, nombre: str) -> str:
    return nom if _singulier(nombre) else nom + "s"


def _euros(m: re.Match) -> str:
    euros, centimes = m[1], m[2]
    if centimes is None:
        return f"{euros} {_unite('euro', euros)}"
    if euros == "0":
        return f"{int(centimes)} centimes"
    return f"{euros} {_unite('euro', euros)} {centimes}"


def maths_en_mots(texte: str) -> str:
    """Les écritures des maths du cycle 2, en mots (le gabarit fait de même pour la voix du navigateur). « < » et « > »
    seulement entre deux nombres (une comparaison : « 49 < 53 », « 1/3 > 1/6 »), avant les fractions."""
    texte = re.sub(r"(?<=[+−×÷] )…(?= ?=)", "combien", texte)  # « 5 + … = 13 » : 5 plus combien égale 13
    texte = re.sub(r"(?<=\d)\s*<\s*(?=\d)", " est plus petit que ", texte)
    texte = re.sub(r"(?<=\d)\s*>\s*(?=\d)", " est plus grand que ", texte)
    texte = re.sub(r"(?<![\d/])(\d+)/(2|3|4|5|6|7|8|9|10|11|12|100|1000)(?![\d/])",
                   lambda m: f"{m[1]} {FRACTIONS[m[2]][0 if m[1] == '1' else 1]}", texte)
    texte = re.sub(r"(\d+)\s*h\s*(\d{1,2})\s*min\b", lambda m: f"{m[1]} {_unite('heure', m[1])} {m[2]} {_unite('minute', m[2])}", texte)
    texte = re.sub(r"(\d+)\s*h\s*(\d{2})\b", lambda m: f"{m[1]} {_unite('heure', m[1])} {m[2]}", texte)
    texte = re.sub(r"(\d+)\s*h\b", lambda m: f"{m[1]} {_unite('heure', m[1])}", texte)
    texte = re.sub(r"(\d+)\s*min\b", lambda m: f"{m[1]} {_unite('minute', m[1])}", texte)
    texte = re.sub(r"(\d+)(?:,(\d{2}))?\s*€", _euros, texte)
    texte = re.sub(r"(\d+(?:,\d+)?)\s*(km|dm|cm|mm|m|kg|g|t|dL|cL|mL|L)\b",
                   lambda m: f"{m[1]} {_unite(UNITES[m[2]], m[1])}", texte)
    texte = re.sub(r"(?<=\w)\s*\+\s*(?=[\w?…(])", " plus ", texte)
    texte = re.sub(r"(?<=\w)\s*−\s*(?=[\w?…(])|(?<=\w)\s+-\s+(?=[\w?…(])", " moins ", texte)  # « - » espacé ; le signe moins
    return re.sub(r"\s*=\s*", " égale ", texte)


def prononcable(texte: str) -> str:
    """Les écritures que la synthèse lit mal (le gabarit fait de même pour la voix du navigateur) : les maths ; une
    terminaison s'épelle (« -ent » : « e, n, t » ; lue, elle ferait « an », et Piper n'en tirait aucun son), un préfixe
    se lit sans son tiret (« in- ») ; la flèche d'une règle (« -al → -aux ») se dit « devient » (étape 1.5 du lot 1).
    L'histoire (lot 2) : « av. J.-C. » se dit « avant Jésus-Christ » ; un siècle en chiffres romains, en toutes lettres
    (« XIVe-XVe siècles » : « quatorzième et quinzième siècles ») ; « 10000 / 9000 » (deux années), « 10000 ou 9000 ».
    Les sciences (étape 2.3) : l'espace entre les milliers est retirée (« 3 000 grammes » : « 3000 », trois mille).
    Les maths du cycle 2 (lot 5) : `maths_en_mots`."""
    texte = re.sub(r"(\d)[ \u00a0\u202f](?=\d{3}\b)", r"\1", texte)
    texte = re.sub(r"\b(?:av\.|avant) J\.-C\.", "avant Jésus-Christ", texte)
    texte = re.sub(r"\b(?:apr\.|après) J\.-C\.", "après Jésus-Christ", texte)
    texte = re.sub(r"\b([IVX]+)(?:er|e)\s*[-–]\s*([IVX]+)e\b", lambda m: f"{ordinal(m[1])} et {ordinal(m[2])}", texte)
    texte = re.sub(r"\b([IVX]+)(?:er|e)\b", lambda m: ordinal(m[1]), texte)
    texte = re.sub(r"\b(\d{4,})\s*/\s*(\d{4,})\b", r"\1 ou \2", texte)
    texte = maths_en_mots(texte)
    texte = re.sub(r"(\d)\s*/\s*(\d)", r"\1 sur \2", texte)
    texte = texte.replace("²", " au carré").replace("³", " au cube").replace("×", " fois ").replace("÷", " divisé par ")
    texte = re.sub(rf"(^|[^{LETTRE}-])-([{LETTRE}]+)(?![{LETTRE}])", lambda m: m[1] + ", ".join(m[2]), texte, flags=re.I)
    texte = re.sub(rf"^([{LETTRE}]+)-$", r"\1", texte.strip(), flags=re.I).replace("→", " devient ")
    return re.sub(r"\s+", " ", texte).strip()


@dataclass
class Voix:
    """Une voix chargée. `signature` change avec la voix et ses réglages : elle invalide le cache des morceaux."""
    signature: str
    synthetiser: object  # texte → MP3 (bytes)
    son: object = None   # texte → (le son brut, sa fréquence) : pour coller deux voix dans un même morceau


def parties(texte: str, guillemets: bool = False, tout_en_anglais: bool = False) -> list[tuple[str, str]]:
    """Les morceaux d'un texte et leur langue, « fr » ou « en » : « Que veut dire « Tuesday » ? » → [(fr, « Que veut
    dire »), (en, « Tuesday »)] quand l'anglais est entre guillemets (`guillemets`) ; une proposition entièrement en
    anglais (`tout_en_anglais`) → [(en, …)] ; sinon, tout en français. Une ponctuation seule (« ? », « », c'est »)
    ne fait pas un morceau : elle est retirée du début d'un morceau français."""
    if tout_en_anglais:
        return [("en", texte.strip())]
    if not guillemets or not GUILLEMETS.search(texte):
        return [("fr", texte)]
    resultat = []
    for i, morceau in enumerate(GUILLEMETS.split(texte)):
        if i % 4 == 2:  # le texte entre les guillemets (split rend aussi les espaces autour)
            resultat.append(("en", morceau))
        elif i % 4 == 0:
            morceau = re.sub(r"^[\s.,;:!?]+", "", morceau).strip()
            if re.search(r"\w", morceau):
                resultat.append(("fr", morceau))
    return resultat


def anglais_entre_guillemets(instance: dict) -> bool:
    """Un exercice d'anglais du générateur procédural : l'anglais y est toujours entre guillemets (règle 11 du lot 3).
    Un exercice d'anglais du modèle seul ne le garantit pas : il est lu par la voix française, comme avant."""
    meta = instance.get("meta") or {}
    return instance.get("matiere") == "anglais" and meta.get("origine") == "procedural"


def propositions_en_anglais(instance: dict) -> list[bool]:
    """Pour chaque question : ses propositions sont-elles en anglais ? (le générateur le dit, `meta.questions` ; hors
    d'un exercice d'anglais du générateur, jamais)"""
    if not anglais_entre_guillemets(instance):
        return [False] * len(instance["questions"])
    par_question = (instance.get("meta") or {}).get("questions") or []
    drapeaux = [bool(q.get("propositions_en_anglais")) if isinstance(q, dict) else False for q in par_question]
    return (drapeaux + [False] * len(instance["questions"]))[:len(instance["questions"])]


def _avertir(message: str) -> None:
    print(f"lecture à voix haute : {message} ; la page utilisera la voix du navigateur", file=sys.stderr)


@cache
def voix() -> Voix | None:
    """La voix du réglage `lecture`, chargée une fois par processus ; None si elle n'est pas utilisable."""
    return _charger(config.charger().get("lecture") or {})


@cache
def voix_anglaise() -> Voix | None:
    """La voix anglaise du réglage `lecture.anglais` (lot 3, étape 3.4) ; None si elle n'est pas utilisable."""
    reglage = (config.charger().get("lecture") or {}).get("anglais") or {}
    if not reglage.get("voix"):
        _avertir("pas de voix anglaise pour un exercice d'anglais (réglage lecture.anglais)")
        return None
    return _charger(reglage)


def _charger(reglage: dict) -> Voix | None:
    if not reglage.get("voix"):
        return None
    fichier = config.RACINE / reglage["voix"]
    if not fichier.exists():
        _avertir(f"voix introuvable ({reglage['voix']})")
        return None
    try:
        import numpy as np
        import soundfile  # noqa: F401  (l'encodage MP3, _mp3) : présent, ou la page passe à la voix du navigateur
        from piper import PiperVoice, SynthesisConfig
    except ImportError as e:
        _avertir(f"Piper n'est pas installé ({e.name})")
        return None

    modele = PiperVoice.load(fichier)
    locuteur = reglage.get("locuteur")
    numero = None
    if locuteur is not None:
        if locuteur not in modele.config.speaker_id_map:
            _avertir(f"locuteur « {locuteur} » absent de la voix ({', '.join(modele.config.speaker_id_map) or 'aucun'})")
            return None
        numero = modele.config.speaker_id_map[locuteur]
    lenteur = reglage.get("lenteur")
    reglages = SynthesisConfig(speaker_id=numero, length_scale=lenteur)
    verrou = threading.Lock()  # une seule synthèse à la fois : l'interface sert plusieurs requêtes en parallèle

    def son(texte: str) -> tuple[object, int]:
        with verrou:
            morceaux = list(modele.synthesize(texte, syn_config=reglages))
        return np.concatenate([m.audio_int16_array for m in morceaux]), morceaux[0].sample_rate

    def synthetiser(texte: str) -> bytes:
        return _mp3(*son(texte))

    return Voix(f"{fichier.name}|{locuteur}|{lenteur}|{COMPRESSION}", synthetiser, son)


def _mp3(audio, frequence: int) -> bytes:
    import soundfile
    sortie = io.BytesIO()
    soundfile.write(sortie, audio, frequence, format="MP3", compression_level=COMPRESSION)
    return sortie.getvalue()


def _coller(sons: list[tuple[object, int]]) -> bytes:
    """Les sons de deux voix, l'un après l'autre, chacun après un court silence, en un seul MP3 (à la fréquence du
    premier ; un autre est rééchantillonné)."""
    import numpy as np
    frequence, pistes = sons[0][1], []
    for audio, f in sons:
        if f != frequence:
            audio = np.interp(np.arange(0, len(audio), f / frequence), np.arange(len(audio)), audio).astype(np.int16)
        pistes += [np.zeros(int(frequence * PAUSE_S), dtype=np.int16), audio]
    return _mp3(np.concatenate(pistes), frequence)


def _morceau(v: Voix, texte: str) -> tuple[str, bytes]:
    """Le MP3 d'un texte, gardé sur disque : un aperçu refait ne refait pas la voix."""
    return _en_cache(v.signature, texte, lambda: v.synthetiser(texte))


def prononcable_en_anglais(texte: str) -> str:
    """Un mot seul (« eye », « egg ») finit par un point : sans lui, la voix en coupe la fin (étape 3.5)."""
    return texte if texte.endswith((".", "?", "!")) else f"{texte}."


def _morceau_bilingue(fr: Voix, en: Voix, morceaux: list[tuple[str, str]]) -> tuple[str, bytes]:
    """Le MP3 d'un texte en deux langues (ou tout en anglais) : chaque morceau lu par sa voix, collés."""
    dits = [(langue, prononcable(texte) if langue == "fr" else prononcable_en_anglais(texte))
            for langue, texte in morceaux]
    return _en_cache(f"{fr.signature}+{en.signature}|{PAUSE_S}", repr(dits),
                     lambda: _coller([(en if langue == "en" else fr).son(texte) for langue, texte in dits]))


def _lu(texte: str, guillemets: bool = False, tout_en_anglais: bool = False) -> tuple[str, bytes]:
    """Le morceau d'un texte, par la voix française, ou par les deux voix s'il contient de l'anglais."""
    morceaux = parties(texte, guillemets, tout_en_anglais)
    if all(langue == "fr" for langue, _ in morceaux):
        return _morceau(voix(), prononcable(texte))
    return _morceau_bilingue(voix(), voix_anglaise(), morceaux)


def _en_cache(signature: str, texte: str, fabriquer) -> tuple[str, bytes]:
    cle = hashlib.sha256(f"{signature}\n{texte}".encode()).hexdigest()[:24]
    fichier = config.chemin("lecture") / f"{cle}.mp3"
    if fichier.exists():
        return cle, fichier.read_bytes()
    son = fabriquer()
    fichier.parent.mkdir(parents=True, exist_ok=True)
    temporaire = fichier.with_name(f".{cle}.{os.getpid()}.{threading.get_ident()}.tmp")
    temporaire.write_bytes(son)
    os.replace(temporaire, fichier)
    return cle, son


def pour_la_page(instance: dict, explications: bool = True) -> dict | None:
    """Les morceaux de voix d'un exercice QCM, à ranger dans la page ; None sans voix utilisable.

    {"questions": [{"titre", "enonce", "ecoute", "propositions": [...], "explication"}], "fixes": {nom: clé},
     "clips": {clé: MP3 en base64}} : les questions et les phrases fixes désignent les morceaux par leur clé, un
    texte répété n'est rangé qu'une fois. Sans `explications` (page du serveur de classe), les explications restent
    au serveur : elles diraient la bonne réponse (`morceau_base64`, après la vérification)."""
    if voix() is None:
        return None
    guillemets = anglais_entre_guillemets(instance)
    if (guillemets or any(q.get("ecoute") for q in instance["questions"])) and voix_anglaise() is None:
        return None  # la voix du navigateur lira l'anglais avec une voix anglaise de l'ordinateur
    en_anglais = propositions_en_anglais(instance)
    clips: dict[str, str] = {}

    def morceau(texte: str, tout_en_anglais: bool = False) -> str:
        cle, son = _lu(texte, guillemets, tout_en_anglais)
        clips.setdefault(cle, base64.b64encode(son).decode("ascii"))
        return cle

    try:
        n = len(instance["questions"])
        questions = [{"titre": morceau(f"Question {i} sur {n}."), "enonce": morceau(q["enonce"]),
                      **({"ecoute": morceau(q["ecoute"], True)} if q.get("ecoute") else {}),
                      "propositions": [morceau(p, en_anglais[i - 1]) for p in q["propositions"]],
                      **({"explication": morceau(q["explication"])} if explications else {})}
                     for i, q in enumerate(instance["questions"], start=1)]
        nb_lettres = max(len(q["propositions"]) for q in instance["questions"])
        fixes = {nom: morceau(texte) for nom, texte in phrases_fixes(nb_lettres).items()}
    except Exception as e:  # la voix ne fait jamais échouer un rendu
        _avertir(f"synthèse impossible ({type(e).__name__} : {e})")
        return None
    return {"questions": questions, "fixes": fixes, "clips": clips}


def morceau_base64(texte: str, guillemets: bool = False) -> str | None:
    """Le MP3 d'un seul texte, en base64 (l'explication envoyée par le serveur de classe après la vérification) ;
    `guillemets` : un exercice d'anglais du générateur, l'anglais entre guillemets lu par la voix anglaise."""
    if voix() is None or (guillemets and voix_anglaise() is None):
        return None
    try:
        return base64.b64encode(_lu(texte, guillemets)[1]).decode("ascii")
    except Exception as e:  # la voix ne fait jamais échouer une réponse
        _avertir(f"synthèse impossible ({type(e).__name__} : {e})")
        return None


def main() -> None:
    parser = argparse.ArgumentParser(description="Lire un texte avec la voix du réglage `lecture` (essai à l'oreille).")
    parser.add_argument("texte")
    parser.add_argument("--anglais", action="store_true",
                        help="comme dans un exercice d'anglais : ce qui est entre guillemets, par la voix anglaise")
    parser.add_argument("--sortie", type=Path, default=Path("essai-voix.mp3"))
    args = parser.parse_args()
    if voix() is None or (args.anglais and voix_anglaise() is None):
        sys.exit("aucune voix utilisable : voir la section `lecture` de config.yaml")
    args.sortie.write_bytes(_lu(args.texte, guillemets=args.anglais)[1])
    print(f"voix écrite : {args.sortie}")


if __name__ == "__main__":
    main()
