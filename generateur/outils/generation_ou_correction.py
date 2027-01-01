"""Lot A2 : le modèle (Gemma 4 E4B) est-il plus sûr pour écrire un exercice ou pour le corriger ?
(docs/Lots-A/lot-A2-generation-ou-correction.md)

    python -m generateur.outils.generation_ou_correction jeu [--sortie <fichier.json>]

- jeu (A2.1) : le jeu de mesure, fait des questions déjà relues des comparaisons à l'aveugle
  (donnees/entrainement/aveugle/*/banque/instances, cle.json), sans rien régénérer (décision 4 : A). Chaque question
  est marquée d'après la décision de son exercice :
    - exercice accepté : « juste » (une remarque du relecteur, « Q1 donne la réponse dans l'énoncé », est gardée) ;
    - exercice rejeté, la question nommée dans le motif (« Q3 : « Aimer » coché, aime et aimons justes ») : « fausse »,
      le morceau du motif qui la nomme pour « pourquoi » ;
    - exercice rejeté sans numéro de question, pour une raison de tout l'exercice (« l'anglais est écrit, au CP : hors
      programme ») : toutes ses questions « fausse » ;
    - exercice rejeté, la question pas nommée, ou sans motif du tout : « pas_nommee » / « sans_motif » : on ne sait
      pas ; hors des mesures.
  Les motifs sont cochés pour l'exercice, pas pour chaque question (`motifs_de_l_exercice`) ; `motifs` : ceux de la
  question quand ils sont sûrs (un seul motif coché, ou une raison de tout l'exercice), sinon vide : le morceau du
  motif est souvent trop court pour le dire (« Q2 : 1066 »). `reponse_verifiee` : l'indice de la bonne réponse, quand la
  relecture le garantit : celui qui est coché, si la question est juste, ou si aucun motif coché pour l'exercice ne
  touche à la réponse (une explication fausse, hors programme, des mauvaises réponses trop faciles) ; sinon null.
  `relecture` : « deleguee » (la décision commence par « Décision déléguée » ou l'ancien préfixe, comme le compte le
  bilan des comparaisons) ou « enseignant ».
  Une même question relue deux fois (refaite avec la même graine d'une comparaison à l'autre) ne compte qu'une fois,
  avec le verdict le mieux établi (un verdict plutôt que « pas_nommee », plutôt que « sans_motif » ; le plus récent).
"""

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime
from pathlib import Path

from generateur import entrainement
from generateur.entrainement import aveugle
from generateur.moteur import banque

# qui a écrit l'exercice : les côtés d'une comparaison (cle.json), sous trois noms
AUTEURS = {"procedural": "generateur", "modele": "modele", "base": "modele", "entraine": "modele_entraine"}
JUSTE, FAUSSE, PAS_NOMMEE, SANS_MOTIF = "juste", "fausse", "pas_nommee", "sans_motif"
# les défauts qui laissent juste la réponse cochée
SANS_EFFET_SUR_LA_REPONSE = {"explication_fausse", "hors_programme", "distracteurs_faciles"}
# le mieux établi des verdicts d'une question relue deux fois
RANG = {SANS_MOTIF: 0, PAS_NOMMEE: 1, JUSTE: 2, FAUSSE: 2}
# le début d'une décision déléguée (« Décision déléguée : », « Décision … (relecture à l'aveugle déléguée…) : »)
_PREFIXE = re.compile(rf"^(?:{re.escape(aveugle.PAR_CLAUDE)}|{re.escape(aveugle.DELEGUEE)})(?: \([^)]*\))*\s*[:.]?\s*")
_MORCEAUX = re.compile(r"\s*;\s*|\.\s+(?=[A-ZÀ-Ý«Q])")
_NUMERO = re.compile(r"\bQ(\d+)\b")


def sortie_par_defaut() -> Path:
    return entrainement.dossier() / "correction" / "jeu.json"


def raison(motif: str | None) -> str:
    """Le texte de la décision, sans qui l'a prise (« Décision déléguée : ») : ce que le relecteur dit de l'exercice."""
    texte = _PREFIXE.sub("", (motif or "").strip(), count=1)
    return texte.strip().rstrip(".").strip()


def morceaux(texte: str) -> list[tuple[list[int], str]]:
    """Le motif coupé en morceaux (« ; », une phrase), chacun avec les questions qu'il nomme (« Q3, Q4 : … »)."""
    return [([int(n) for n in _NUMERO.findall(m)], m.strip()) for m in _MORCEAUX.split(texte) if m.strip()]


def _cle_de_question(q: dict) -> str:
    contenu = json.dumps([q["enonce"], q["propositions"], q["index_correct"]], ensure_ascii=False)
    return hashlib.sha256(contenu.encode("utf-8")).hexdigest()[:16]


def _reponse_verifiee(verdict: str, coches: list[str], q: dict) -> int | None:
    if verdict == JUSTE or (verdict == FAUSSE and coches and set(coches) <= SANS_EFFET_SUR_LA_REPONSE):
        return q["index_correct"]
    return None


def marquer(instance: dict) -> list[dict]:
    """Chaque question d'un exercice relu : son verdict, ses motifs, pourquoi (voir l'en-tête)."""
    decision = (instance.get("meta") or {}).get("decisions") or [{}]
    decision = decision[-1]
    statut, coches = decision.get("statut"), [m for m in (decision.get("motifs") or []) if m in banque.MOTIFS_DE_REJET]
    texte = raison(decision.get("motif"))
    relecture = "deleguee" if (decision.get("motif") or "").startswith((aveugle.PAR_CLAUDE, aveugle.DELEGUEE)) else "enseignant"
    parts = morceaux(texte)
    nommees: dict[int, list[str]] = {}
    for numeros, m in parts:
        for n in numeros:
            nommees.setdefault(n, []).append(m)
    general = [m for numeros, m in parts if not numeros]
    resultat = []
    for n, q in enumerate(instance["questions"], 1):
        pourquoi, motifs, portee = None, [], None
        if statut == banque.ACCEPTE:
            verdict, pourquoi = JUSTE, "; ".join(nommees.get(n, [])) or None
        elif statut != banque.REJETE:
            continue  # pas encore relu
        elif n in nommees:
            verdict, portee, pourquoi = FAUSSE, "question", "; ".join(nommees[n])
            motifs = list(coches) if len(coches) == 1 else []
        elif not nommees and texte:
            verdict, portee, pourquoi, motifs = FAUSSE, "exercice", "; ".join(general), list(coches)
        else:
            verdict = PAS_NOMMEE if texte else SANS_MOTIF
        resultat.append({"n": n, "verdict": verdict, "relecture": relecture, "portee": portee, "motifs": motifs,
                         "motifs_de_l_exercice": list(coches) if statut == banque.REJETE else [], "pourquoi": pourquoi,
                         "remarque_de_l_exercice": "; ".join(general) or None,
                         "reponse_verifiee": _reponse_verifiee(verdict, coches, q)})
    return resultat


def _numeros_inconnus(instance: dict) -> list[int]:
    decision = ((instance.get("meta") or {}).get("decisions") or [{}])[-1]
    nombre = len(instance["questions"])
    return sorted({n for numeros, _ in morceaux(raison(decision.get("motif"))) for n in numeros if not 1 <= n <= nombre})


def construire(racine: Path | None = None) -> dict:
    """Le jeu de mesure : toutes les questions relues des comparaisons de `racine`, une fois chacune."""
    racine = racine or aveugle.racine()
    questions, vues, sources, anomalies = [], {}, [], []
    for dossier in sorted(d for d in racine.iterdir() if (d / "cle.json").is_file()):
        cle = json.loads((dossier / "cle.json").read_text(encoding="utf-8"))
        sources.append({"comparaison": dossier.name, "cle_sha256": aveugle.empreinte(dossier / "cle.json")})
        for fichier in sorted(aveugle.chemins(dossier)["banque"].glob("*.json")):
            ident = fichier.stem
            if ident not in cle:
                continue
            instance = json.loads(fichier.read_text(encoding="utf-8"))
            if _numeros_inconnus(instance):
                anomalies.append(f"{dossier.name}/{ident} : question(s) {_numeros_inconnus(instance)} nommée(s), "
                                 f"{len(instance['questions'])} question(s)")
            for marque in marquer(instance):
                q = instance["questions"][marque["n"] - 1]
                empreinte = _cle_de_question(q)
                origine = f"{dossier.name}/{ident}/{marque['n']}"
                if empreinte in vues:  # déjà relue : une seule fois, avec le verdict le mieux établi (le plus récent)
                    deja = vues[empreinte]
                    deja["aussi_dans"].append(origine)
                    if {deja["verdict"], marque["verdict"]} == {JUSTE, FAUSSE}:
                        anomalies.append(f"{origine} : « {marque['verdict']} », « {deja['verdict']} » dans {deja['cle']}")
                    if RANG[marque["verdict"]] >= RANG[deja["verdict"]]:
                        deja["aussi_dans"].append(deja["cle"])
                        deja["aussi_dans"].remove(origine)
                        deja.update({k: v for k, v in marque.items() if k != "n"}, cle=origine,
                                    comparaison=dossier.name, exercice=ident)
                    continue
                entree = {"cle": origine, "comparaison": dossier.name, "exercice": ident,
                          "auteur": AUTEURS[cle[ident]["modele"]], "matiere": instance.get("matiere"),
                          "niveau": instance.get("niveau"), "notion": instance.get("notion"),
                          "enonce": q["enonce"], "propositions": q["propositions"], "index_correct": q["index_correct"],
                          "explication": q.get("explication"), "difficulte": q.get("difficulte"),
                          # une figure, des sons à écouter : le modèle ne les lit pas comme l'élève
                          "media": sorted(k for k in ("figure", "sons", "ecoute") if q.get(k)),
                          **{k: v for k, v in marque.items() if k != "n"}, "aussi_dans": []}
                vues[empreinte] = entree
                questions.append(entree)
    return {"cree": datetime.now().isoformat(timespec="seconds"), "sources": sources, "anomalies": anomalies,
            "questions": questions}


def compter(jeu: dict) -> dict:
    """Combien de questions, par auteur et par verdict ; combien de fautes connues, par motif."""
    par_auteur: dict[str, dict[str, int]] = {}
    par_motif: dict[str, int] = {}
    sans_motif_sur = 0
    for q in jeu["questions"]:
        c = par_auteur.setdefault(q["auteur"], {})
        c[q["verdict"]] = c.get(q["verdict"], 0) + 1
        if q["reponse_verifiee"] is not None:
            c["reponse_verifiee"] = c.get("reponse_verifiee", 0) + 1
        if q["verdict"] == FAUSSE:
            for m in q["motifs"]:
                par_motif[m] = par_motif.get(m, 0) + 1
            sans_motif_sur += not q["motifs"]
    mesurables = [q for q in jeu["questions"] if q["verdict"] in (JUSTE, FAUSSE)]
    relues: dict[str, int] = {}
    for q in mesurables:
        relues[q["relecture"]] = relues.get(q["relecture"], 0) + 1
    return {"questions": len(jeu["questions"]), "mesurables": len(mesurables), "mesurables_par_relecture": relues,
            "mesurables_avec_media": sum(bool(q["media"]) for q in mesurables), "par_auteur": par_auteur,
            "fautes_par_motif_sur": par_motif, "fautes_a_plusieurs_motifs_possibles": sans_motif_sur,
            "anomalies": len(jeu["anomalies"])}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Lot A2 : le modèle, en génération ou en correction.")
    p.add_argument("etape", choices=["jeu"])
    p.add_argument("--sortie", type=Path, default=None, help="défaut : donnees/entrainement/correction/jeu.json")
    args = p.parse_args(argv)
    sortie = args.sortie or sortie_par_defaut()
    jeu = construire()
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(json.dumps(jeu, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(compter(jeu), ensure_ascii=False, indent=2))
    for a in jeu["anomalies"]:
        print(f"à voir : {a}")
    print(f"→ {sortie}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
