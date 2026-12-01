"""Les voix anglaises à écouter (lot 3, étape 3.4) : pour chaque voix britannique de Piper téléchargée dans
modeles/piper/ (en_GB-*.onnx), un MP3 du même extrait d'exercice d'anglais, lu comme dans la page : le français par
la voix française du réglage `lecture`, ce qui est en anglais par la voix essayée. L'utilisateur choisit à l'oreille
(décision 3 du lot 3), puis l'inscrit dans config.yaml (`lecture.anglais.voix`).

Usage (depuis Arrera-School-IA) : python -I scripts/anglais/echantillons_voix.py <dossier de sortie>"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # le dépôt : -I n'y met pas le dossier courant
from generateur.moteur import config, lecture  # noqa: E402

# des énoncés, des propositions et des explications des trois générateurs ; une proposition en anglais : (texte, True)
EXTRAIT = [
    ("Question 1 sur 6. Que veut dire « Tuesday » ?", False), ("A : mardi. B : jeudi.", False),
    ("« Tuesday » veut dire mardi. Attention : « Thursday », c'est jeudi.", False),
    ("Question 2 sur 6. Comment écrit-on 40 en anglais ?", False), ("A :", False), ("forty", True), ("B :", False),
    ("fourteen", True),
    ("« shirt » veut dire chemise. Attention : « skirt », c'est jupe.", False),
    ("Question 4 sur 6. Que veut dire « It's eight o'clock » ?", False),
    ("Question 5 sur 6. En anglais, que dit-on pour remercier ?", False), ("A :", False), ("Thank you", True),
    ("B :", False), ("See you tomorrow", True),
    ("Question 6 sur 6. On te demande « How old are you? ». Que réponds-tu ?", False), ("A :", False),
    ("I'm seven years old", True), ("B :", False), ("I live in Boston", True),
    ("« mouth », « strawberry », « the third of December », « Wednesday », « February ».", False),
]
SILENCE_S = 0.6  # entre deux phrases de l'extrait

sortie = Path(sys.argv[1])
sortie.mkdir(parents=True, exist_ok=True)
francaise = lecture.voix()
if francaise is None:
    sys.exit("pas de voix française : voir la section `lecture` de config.yaml")
reglage = (config.charger().get("lecture") or {}).get("anglais") or {}
import numpy as np  # noqa: E402  (Piper et ses dépendances sont là : la voix française est chargée)

for fichier in sorted((config.RACINE / "modeles/piper").glob("en_GB-*.onnx")):
    anglaise = lecture._charger({"voix": str(fichier.relative_to(config.RACINE)), "lenteur": reglage.get("lenteur")})
    sons = []
    for texte, tout_en_anglais in EXTRAIT:
        for langue, morceau in lecture.parties(texte, guillemets=True, tout_en_anglais=tout_en_anglais):
            sons.append((anglaise if langue == "en" else francaise).son(
                morceau if langue == "en" else lecture.prononcable(morceau)))
        sons.append((np.zeros(int(sons[-1][1] * SILENCE_S), dtype=np.int16), sons[-1][1]))
    mp3 = sortie / f"{fichier.stem}.mp3"
    mp3.write_bytes(lecture._coller(sons))
    print(f"{mp3} : {len(mp3.read_bytes()) // 1024} Ko")
