"""Les sons fabriqués par le programme (lot 7, étape 7.5 : docs/Generateur-Procedural/lot-7-education-musicale.md).

Une question d'éducation musicale peut porter trois sons à écouter puis comparer (`sons` dans le schéma du QCM) :
jamais un enregistrement, seulement des nombres, bornés par le schéma — une hauteur (en hertz), un volume (de 0 à 1),
une durée (en secondes), un nombre de battements et l'écart entre eux (pour un tempo). Ce module en fait le son, au
rendu : une onde simple (la fondamentale et deux harmoniques douces, pour qu'un petit haut-parleur la rende bien), des
attaques et des fins adoucies (aucun claquement), un court silence avant chaque son (deux sons joués à la suite restent
deux sons). En MP3 comme la voix (moteur/lecture.py), ou en WAV si l'encodage MP3 manque : le son ne fait jamais
défaut, la question n'aurait plus de sens sans lui.

Seul le générateur procédural écrit des sons ; le modèle ne voit jamais ce champ (generation.schema_de_sortie), et N4
les relit pour refaire la réponse (validation/n4_sons.py).
"""

import base64
import io
import wave

import numpy as np

ECHANTILLONNAGE = 22050
SILENCE_AVANT_S = 0.4
ADOUCIR_S = 0.02
HARMONIQUES = ((1, 1.0), (2, 0.3), (3, 0.12))
COMPRESSION = 0.8  # comme la voix (moteur/lecture.py)


def onde(son: dict) -> np.ndarray:
    """Les échantillons d'un son (entiers sur 16 bits) : le silence d'avant, puis chaque battement et son écart."""
    frequence, volume = float(son["frequence"]), float(son["volume"])
    duree, battements, ecart = float(son["duree"]), int(son["battements"]), float(son["ecart"])
    t = np.arange(int(ECHANTILLONNAGE * duree)) / ECHANTILLONNAGE
    note = sum(poids * np.sin(2 * np.pi * frequence * rang * t) for rang, poids in HARMONIQUES)
    note = note / sum(poids for _, poids in HARMONIQUES)
    bord = min(int(ECHANTILLONNAGE * ADOUCIR_S), len(t) // 2)
    enveloppe = np.ones(len(t))
    enveloppe[:bord] = np.linspace(0, 1, bord)
    enveloppe[len(t) - bord:] = np.linspace(1, 0, bord)
    note = note * enveloppe * volume
    pause = np.zeros(int(ECHANTILLONNAGE * ecart))
    morceaux = [np.zeros(int(ECHANTILLONNAGE * SILENCE_AVANT_S))]
    for i in range(battements):
        morceaux += [note] + ([pause] if i < battements - 1 else [])
    return (np.concatenate(morceaux) * 32000).astype(np.int16)


def _wav(echantillons: np.ndarray) -> bytes:
    sortie = io.BytesIO()
    with wave.open(sortie, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(ECHANTILLONNAGE)
        w.writeframes(echantillons.tobytes())
    return sortie.getvalue()


def encoder(son: dict) -> tuple[str, bytes]:
    """(type, octets) : du MP3 si l'encodage est là (comme la voix), sinon du WAV."""
    echantillons = onde(son)
    try:
        import soundfile
        sortie = io.BytesIO()
        soundfile.write(sortie, echantillons, ECHANTILLONNAGE, format="MP3", compression_level=COMPRESSION)
        return "audio/mpeg", sortie.getvalue()
    except Exception:  # noqa: BLE001 — sans encodage MP3 : le WAV, plus lourd, mais toujours là
        return "audio/wav", _wav(echantillons)


def data_uri(son: dict) -> str:
    type_, octets = encoder(son)
    return f"data:{type_};base64," + base64.b64encode(octets).decode("ascii")


def pour_la_page(instance: dict) -> list[list[str] | None] | None:
    """Les sons de chaque question, dans l'ordre (des URI de données, à jouer tels quels) ; None pour une question sans
    son ; None si aucune question n'en a."""
    questions = instance.get("questions") or []
    if not any(q.get("sons") for q in questions):
        return None
    return [[data_uri(s) for s in q["sons"]] if q.get("sons") else None for q in questions]
