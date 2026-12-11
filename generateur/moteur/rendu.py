"""Gabarit + instance JSON → fichier HTML autonome.

Usage direct, sans IA, pour tester un gabarit sur un JSON écrit à la main :
    python -m generateur.moteur.rendu generateur/types/qcm/exemple.json --sortie sortie/exemple.html
"""

import argparse
import base64
import json
from functools import cache
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markupsafe import Markup, escape

from generateur.moteur import config, figures, lecture, registre, sons


@cache
def polices(dossier: Path) -> dict[str, str]:
    """Les polices du type (son dossier polices/), en base64 : rangées dans la page, qui reste un seul fichier hors
    ligne. Clé : le nom du fichier sans extension (andika-400…)."""
    rangement = dossier / "polices"
    if not rangement.is_dir():
        return {}
    return {f.stem: base64.b64encode(f.read_bytes()).decode("ascii") for f in sorted(rangement.glob("*.woff2"))}


def marquer_l_anglais(texte: str, actif: bool) -> Markup | str:
    """Dans un exercice d'anglais du générateur (`actif`), ce qui est entre guillemets dans une balise
    `<span lang="en-GB">` : un lecteur d'écran le lit en anglais, la voix du navigateur aussi (lot 3, étape 3.4).
    Le texte affiché ne change pas ; tout est échappé avant."""
    if not actif:
        return texte
    return Markup(lecture.GUILLEMETS.sub(lambda m: f'«{m[1]}<span lang="en-GB">{m[2]}</span>{m[3]}»',
                                         str(escape(texte))))


def rendre(instance: dict, type_: str, variante: str = "gabarit", voix: bool = True, mode: str = "fichier") -> str:
    """Le fichier HTML de l'exercice. `mode` : « fichier », la page autonome, hors ligne (bonnes réponses dans la page :
    limite assumée, usage formatif) ; « classe », la page servie par le serveur de classe (E8.5) : ni bonnes réponses,
    ni explications, le serveur corrige chaque réponse (⚖4)."""
    if mode not in ("fichier", "classe"):
        raise ValueError(f"mode inconnu : {mode}")
    type_exo = registre.charger(type_)
    if variante not in type_exo.gabarits:
        raise ValueError(f"gabarit « {variante} » absent du type « {type_} » ; disponibles : {', '.join(type_exo.gabarits)}")
    env = Environment(
        loader=FileSystemLoader(type_exo.dossier),
        # autoescape : un texte produit par le modèle ne peut jamais devenir du HTML ou du JavaScript
        autoescape=True,
        undefined=StrictUndefined,
    )
    env.filters["anglais"] = marquer_l_anglais
    env.globals["figure"] = figures.svg  # le dessin d'une figure (lot 5, étape 5.7), fait ici à partir de nombres
    # les champs optionnels absents valent None plutôt que de faire échouer StrictUndefined
    champs = {cle: None for cle in type_exo.schema.get("properties", {})}
    champs.update(instance)
    # la voix fabriquée par Piper (E5), rangée dans la page ; None : la page utilisera la voix du navigateur
    champs["audio"] = lecture.pour_la_page(instance, explications=mode == "fichier") if voix else None
    champs["classe"] = mode == "classe"
    # les sons fabriqués par le programme (lot 7, étape 7.5) : à écouter, avec ou sans la voix ; None : aucun
    champs["sons_ranges"] = sons.pour_la_page(instance)
    # l'anglais d'un exercice d'anglais du générateur : marqué dans la page (lang="en-GB"), lu par une voix anglaise
    champs["anglais"] = lecture.anglais_entre_guillemets(instance)
    champs["propositions_en_anglais"] = lecture.propositions_en_anglais(instance)
    champs["exercice_id"] = (instance.get("meta") or {}).get("id")
    champs["polices"] = polices(type_exo.dossier)
    return env.get_template(f"{variante}.html").render(**champs)


def ecrire(html: str, sortie: Path) -> Path:
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(html, encoding="utf-8")
    return sortie


def main() -> None:
    parser = argparse.ArgumentParser(description="Rendre une instance JSON en exercice HTML.")
    parser.add_argument("instance", type=Path, help="fichier JSON de l'exercice")
    parser.add_argument("--variante", default="gabarit")
    parser.add_argument("--sans-voix", action="store_true", help="sans la voix de Piper : celle du navigateur")
    parser.add_argument("--sortie", type=Path, default=config.chemin("sortie") / "exercice.html")
    args = parser.parse_args()

    instance = json.loads(args.instance.read_text(encoding="utf-8"))
    chemin = ecrire(rendre(instance, instance["type"], args.variante, voix=not args.sans_voix), args.sortie)
    print(f"exercice écrit : {chemin}")


if __name__ == "__main__":
    main()
