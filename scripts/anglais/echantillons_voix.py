"""Les voix anglaises à écouter (lot 3, étape 3.4) : pour chaque voix britannique de Piper téléchargée dans
modeles/piper/ (en_GB-*.onnx), un MP3 du même extrait d'exercice d'anglais, lu comme dans la page : le français par
la voix française du réglage `lecture`, ce qui est en anglais par la voix essayée. L'utilisateur choisit à l'oreille
(décision 3 du lot 3), puis l'inscrit dans config.yaml (`lecture.anglais.voix`).

Et une page, mots.html (étape 3.5) : **chaque mot que le CP et le CE1 entendent seul**, avec un bouton par voix. Pour la
voix de config.yaml, c'est le son même que la page de l'élève jouera (le cache des morceaux, cache/lecture/).

Usage (depuis Arrera-School-IA) : python -I scripts/anglais/echantillons_voix.py <dossier de sortie>"""
import base64
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # le dépôt : -I n'y met pas le dossier courant
from generateur.moteur import config, lecture  # noqa: E402
from generateur.procedural import tables  # noqa: E402
from generateur.procedural.anglais import A_L_ECOUTE, mots, nombres  # noqa: E402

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
    ("Question 6 sur 6. On te demande « How old are you? ». Quelle réponse convient ?", False), ("A :", False),
    ("I'm seven years old", True), ("B :", False), ("I live in Boston", True),
    ("« mouth », « strawberry », « the third of December », « Wednesday », « February ».", False),
]
SILENCE_S = 0.6  # entre deux phrases de l'extrait


def a_ecouter() -> dict[str, list[tuple[str, str]]]:
    """Tout ce que le CP et le CE1 entendent seul, par thème : (l'anglais, le français)."""
    lignes = lambda nom: tables.charger("anglais", nom).lignes  # noqa: E731
    themes = {"nombres": [(nombres.en_lettres(n), str(n)) for n in range(1, nombres.MAXIMUM["CE1"] + 1) if not nombres.transparent(n)],
              "jours": [(l["anglais"], l["francais"]) for l in lignes("calendrier") if l["suite"] == "jour"]}
    for theme in mots.TABLES:
        if set(mots.CLASSES_DU_GENRE[theme]) & set(A_L_ECOUTE):
            themes[theme] = [(l["anglais"], l["francais"]) for l in lignes(theme)]
    return themes | {"formules": [(l["anglais"], l["francais"]) for l in lignes("formules")]}


PAGE = """<!doctype html><html lang="fr"><meta charset="utf-8"><title>Les mots à écouter</title>
<style>body{{font:17px/1.4 system-ui;margin:2rem auto;max-width:60rem;padding:0 1rem}} table{{border-collapse:collapse;width:100%}}
td,th{{padding:.3rem .6rem;border-bottom:1px solid #ccc;text-align:left}} button{{font:inherit;padding:.2rem .8rem;cursor:pointer}}</style>
<h1>Les mots à écouter (CP et CE1)</h1>
<p>Un bouton par voix. La voix de config.yaml (<b>{choisie}</b>) : le son même que l'élève entendra.</p>{corps}
<script>var son = new Audio(); document.addEventListener("click", function (e) {{ var s = e.target.getAttribute("data-son");
if (s) {{ son.src = "data:audio/mpeg;base64," + s; son.play(); }} }});</script></html>"""

sortie = Path(sys.argv[1])
sortie.mkdir(parents=True, exist_ok=True)
francaise = lecture.voix()
if francaise is None:
    sys.exit("pas de voix française : voir la section `lecture` de config.yaml")
reglage = (config.charger().get("lecture") or {}).get("anglais") or {}
import numpy as np  # noqa: E402  (Piper et ses dépendances sont là : la voix française est chargée)

voix_essayees: dict[str, lecture.Voix] = {}
for fichier in sorted((config.RACINE / "modeles/piper").glob("en_GB-*.onnx")):
    anglaise = lecture._charger({"voix": str(fichier.relative_to(config.RACINE)), "lenteur": reglage.get("lenteur")})
    voix_essayees[fichier.stem] = anglaise
    sons = []
    for texte, tout_en_anglais in EXTRAIT:
        for langue, morceau in lecture.parties(texte, guillemets=True, tout_en_anglais=tout_en_anglais):
            sons.append((anglaise if langue == "en" else francaise).son(
                lecture.prononcable_en_anglais(morceau) if langue == "en" else lecture.prononcable(morceau)))
        sons.append((np.zeros(int(sons[-1][1] * SILENCE_S), dtype=np.int16), sons[-1][1]))
    mp3 = sortie / f"{fichier.stem}.mp3"
    mp3.write_bytes(lecture._coller(sons))
    print(f"{mp3} : {len(mp3.read_bytes()) // 1024} Ko")

choisie = Path(reglage.get("voix") or "").stem


def bouton(nom: str, anglais: str) -> str:
    if nom == choisie:
        mp3 = lecture._lu(anglais, tout_en_anglais=True)[1]
    else:
        mp3 = lecture._coller([voix_essayees[nom].son(lecture.prononcable_en_anglais(anglais))])
    return f'<td><button data-son="{base64.b64encode(mp3).decode()}" aria-label="{escape(anglais)}, {nom}">▶</button></td>'


corps = ""
for theme, paires in a_ecouter().items():
    corps += f"<h2>{theme} ({len(paires)})</h2><table><tr><th>Anglais<th>Français" + "".join(
        f"<th>{nom.removeprefix('en_GB-')}" for nom in voix_essayees) + "</tr>"
    for en, fr in paires:
        corps += f"<tr><td lang='en-GB'>{escape(en)}<td>{escape(fr)}{''.join(bouton(nom, en) for nom in voix_essayees)}</tr>"
    corps += "</table>"
page = sortie / "mots.html"
page.write_text(PAGE.format(corps=corps, choisie=choisie), encoding="utf-8")
print(f"{page} : {sum(map(len, a_ecouter().values()))} mots, {len(voix_essayees)} voix, {page.stat().st_size // 1024} Ko")
