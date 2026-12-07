"""Les maths du cycle 2 à écouter (lot 5, étape 5.0) : une page, ecoute.html, avec des phrases d'exercice comme les
générateurs les écriront, ce que la voix reçoit (lecture.prononcable) et un bouton pour l'entendre, avec la voix française
de config.yaml (`lecture.voix`). L'utilisateur vérifie à l'oreille : « 3/4 » doit s'entendre « trois quarts », « 8 h 30 »
« huit heures trente »…

Usage (depuis Arrera-School-IA) : python -I scripts/maths/echantillons_voix_maths.py <dossier de sortie>"""
import base64
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # le dépôt : -I n'y met pas le dossier courant
from generateur.moteur import lecture  # noqa: E402

PHRASES = [
    # les nombres et le calcul
    "Calcule 47 + 8.", "Calcule 63 - 9.", "Calcule 7 × 6.", "Quel est le double de 35 ?", "8 + ? = 12",
    "Quel nombre est le plus grand : 2 391 ou 2 319 ?", "Vrai ou faux : 49 < 53.", "Range du plus petit au plus grand.",
    "Dans 347, que vaut le chiffre 4 ?", "7 045", "trente-et-un", "Quel est le septième nombre de la suite 1, 3, 5, 7… ?",
    # les fractions
    "Quelle fraction est égale à 3/4 ?", "1/2 + 1/4", "Compare 1/3 et 1/6 : 1/3 > 1/6.", "3/8 = 1/8 + 1/8 + 1/8",
    "Combien font 2/5 + 1/5 ?", "7/10",
    # les grandeurs
    "Il est 8 h 30. Quelle heure sera-t-il dans 15 min ?", "Le film dure 1 h 45 min.", "Il est 14 h.",
    "1 m = 100 cm", "1 kg = 1 000 g", "1 L = 10 dL = 100 cL", "Un crayon mesure environ 15 cm.", "Une pomme pèse 150 g.",
    "Tu paies avec un billet de 10 €. L'objet coûte 3,50 €. Combien te rend-on ?", "0,50 €", "1 €",
    # les problèmes
    "Léa a 12 billes. Elle en gagne 5. Combien en a-t-elle maintenant ?",
]

PAGE = """<!doctype html><html lang="fr"><meta charset="utf-8"><title>La voix des maths (lot 5)</title>
<style>body{{font:16px system-ui;max-width:60rem;margin:2rem auto;padding:0 1rem}}td{{padding:.35rem .6rem;border-bottom:1px solid #ddd}}
button{{font-size:1.1rem}}</style><h1>La voix des maths du cycle 2</h1>
<p>Voix : {voix}. Pour chaque phrase : ce qui est écrit, ce que la voix reçoit, et le bouton pour l'entendre. À vérifier :
les fractions par leur nom, les heures, les euros, les unités, les signes.</p>
<table><tr><th>Écrit</th><th>Dit</th><th></th></tr>{lignes}</table>
<script>document.addEventListener("click", function (e) {{ var s = e.target.dataset && e.target.dataset.son;
if (s) {{ new Audio("data:audio/mpeg;base64," + s).play(); }} }});</script></html>"""

voix = lecture.voix()
if voix is None:
    raise SystemExit("aucune voix Piper utilisable (config.yaml, lecture.voix)")
lignes = []
for phrase in PHRASES:
    dit = lecture.prononcable(phrase)
    mp3 = lecture._coller([voix.son(dit)])
    lignes.append(f"<tr><td>{escape(phrase)}</td><td>{escape(dit)}</td><td><button data-son="
                  f"\"{base64.b64encode(mp3).decode()}\" aria-label=\"Écouter : {escape(phrase)}\">▶</button></td></tr>")
sortie = Path(sys.argv[1])
sortie.mkdir(parents=True, exist_ok=True)
nom_voix = Path(lecture.config.charger()["lecture"]["voix"]).stem if hasattr(lecture, "config") else "voix française"
(sortie / "ecoute.html").write_text(PAGE.format(voix=escape(nom_voix), lignes="".join(lignes)), encoding="utf-8")
print(f"{sortie / 'ecoute.html'} : {len(PHRASES)} phrases")
