"""Le second contrôle de l'écriture des nombres en lettres (lot 5, étape 5.1 ; décision 3 : l'orthographe du programme,
rectifiée en 1990, des traits d'union partout) : chaque nombre de 0 à 10 000 écrit par le générateur
(`procedural/maths/numeration.en_lettres`) comparé à num2words (installé à part, jamais dans le projet), dont
l'écriture traditionnelle (« trente et un », « deux cent un ») donne l'écriture rectifiée quand on remplace ses espaces
par des traits d'union (« trente-et-un », « deux-cent-un ») ; les accords de « vingt » et de « cent » ne changent pas.

En deux temps, deux Python :
    .venv/bin/python -I scripts/maths/verifier_nombres_en_lettres.py ecrire <fichier.json>       (le projet)
    <python où num2words est installé> -I scripts/maths/verifier_nombres_en_lettres.py comparer <fichier.json>"""
import json
import sys
from pathlib import Path

commande, fichier = sys.argv[1], Path(sys.argv[2])
if commande == "ecrire":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # le dépôt : -I n'y met pas le dossier courant
    from generateur.procedural.maths.numeration import en_lettres
    fichier.write_text(json.dumps({n: en_lettres(n) for n in range(10001)}, ensure_ascii=False), encoding="utf-8")
    print(f"{fichier} : 10 001 nombres")
elif commande == "comparer":
    from num2words import num2words
    ecrits = json.loads(fichier.read_text(encoding="utf-8"))
    ecarts = [(n, mots, num2words(int(n), lang="fr").replace(" ", "-")) for n, mots in ecrits.items()
              if mots != num2words(int(n), lang="fr").replace(" ", "-")]
    print(f"{len(ecrits) - len(ecarts)} nombres sur {len(ecrits)} identiques à num2words (espaces → traits d'union)")
    for n, mots, reference in ecarts[:30]:
        print(f"  ✗ {n} : {mots} | num2words : {reference}")
    sys.exit(1 if ecarts else 0)
