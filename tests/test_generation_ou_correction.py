"""Lot A2 : le jeu de mesure (A2.1), fait des questions relues des comparaisons à l'aveugle."""
import json

from generateur.entrainement import aveugle
from generateur.outils import generation_ou_correction as goc


def _q(enonce, juste=0, **autres):
    return {"enonce": enonce, "propositions": ["a", "b", "c"], "index_correct": juste, "explication": "…", **autres}


def _exercice(questions, statut, motif="", motifs=None):
    return {"type": "qcm", "titre": "t", "matiere": "francais", "niveau": "CE1", "notion": "n", "questions": questions,
            "meta": {"decisions": [{"statut": statut, "date": "2026-12-01T10:00:00", "motif": motif, "motifs": motifs}]}}


def _comparaison(racine, nom, exercices):
    """exercices : {ident: (côté, exercice)}"""
    dossier = racine / nom
    (dossier / "banque" / "instances").mkdir(parents=True)
    cle = {}
    for ident, (cote, exercice) in exercices.items():
        cle[ident] = {"modele": cote, "n": 1, "original": f"originaux/{cote}-01.json"}
        (dossier / "banque" / "instances" / f"{ident}.json").write_text(json.dumps(exercice, ensure_ascii=False))
    (dossier / "cle.json").write_text(json.dumps(cle))
    return dossier


def test_la_raison_sans_qui_a_decide():
    assert goc.raison("Décision déléguée : Q3 : « vélo » ; Q4 : faux.") == "Q3 : « vélo » ; Q4 : faux"
    assert goc.raison("Décision déléguée. Bon. Remarque : Q5 maladroit.") == "Bon. Remarque : Q5 maladroit"
    assert goc.raison(f"{aveugle.PAR_CLAUDE} (Opus 5.5) (relecture à l'aveugle déléguée par l'enseignant)") == ""
    assert goc.raison(f"{aveugle.PAR_CLAUDE} (Opus 5.5) : Q8 : « haut » coché") == "Q8 : « haut » coché"
    assert goc.raison(None) == "" and goc.raison("") == ""


def test_le_motif_coupe_en_morceaux_avec_leurs_questions():
    assert goc.morceaux("Q3 : lampe ; Q4, Q5 : fleur. Formes inventées (solesx)") == [
        ([3], "Q3 : lampe"), ([4, 5], "Q4, Q5 : fleur"), ([], "Formes inventées (solesx)")]
    assert goc.morceaux("« jour → nuit » trois fois (Q3, Q4, Q7)") == [([3, 4, 7], "« jour → nuit » trois fois (Q3, Q4, Q7)")]
    assert goc.morceaux("Q3 et Q5 renvoient à un graphique") == [([3, 5], "Q3 et Q5 renvoient à un graphique")]
    # un nombre dans le texte n'est pas une question
    assert goc.morceaux("Q1 : 3,143 est plus petit que 3,15") == [([1], "Q1 : 3,143 est plus petit que 3,15")]


def test_un_exercice_accepte_a_toutes_ses_questions_justes():
    ex = _exercice([_q("un", 1), _q("deux", 2)], "accepte", "Décision déléguée. Juste ; Q1 donne la réponse dans l'énoncé.")
    un, deux = goc.marquer(ex)
    assert un["verdict"] == deux["verdict"] == goc.JUSTE
    assert (un["reponse_verifiee"], deux["reponse_verifiee"]) == (1, 2)
    assert un["pourquoi"] == "Q1 donne la réponse dans l'énoncé" and deux["pourquoi"] is None
    assert un["motifs"] == un["motifs_de_l_exercice"] == []
    assert un["relecture"] == "deleguee"
    assert goc.marquer(_exercice([_q("un")], "accepte", ""))[0]["relecture"] == "enseignant"
    assert goc.marquer(_exercice([_q("un")], "accepte", f"{aveugle.PAR_CLAUDE} (Opus 5.5) : bon"))[0]["relecture"] == "deleguee"


def test_un_rejet_marque_les_questions_qu_il_nomme():
    ex = _exercice([_q("un"), _q("deux"), _q("trois")], "rejete",
                   "Décision déléguée. Q2 : « Aimer » coché, aime et aimons justes ; formes inventées",
                   ["reponse_fausse", "plusieurs_justes"])
    un, deux, trois = goc.marquer(ex)
    assert deux["verdict"] == goc.FAUSSE and deux["portee"] == "question"
    assert deux["pourquoi"] == "Q2 : « Aimer » coché, aime et aimons justes"
    # deux motifs cochés pour l'exercice : on ne sait pas lequel est celui de la question
    assert deux["motifs"] == [] and deux["motifs_de_l_exercice"] == ["reponse_fausse", "plusieurs_justes"]
    assert deux["reponse_verifiee"] is None
    assert un["verdict"] == trois["verdict"] == goc.PAS_NOMMEE
    assert un["remarque_de_l_exercice"] == "formes inventées"


def test_un_seul_motif_coche_est_celui_de_la_question():
    ex = _exercice([_q("un", 2), _q("deux")], "rejete", "Décision déléguée. Q1 : explication fausse", ["explication_fausse"])
    un, _ = goc.marquer(ex)
    assert un["motifs"] == ["explication_fausse"]
    assert un["reponse_verifiee"] == 2  # une explication fausse laisse juste la réponse cochée


def test_un_rejet_de_tout_l_exercice():
    ex = _exercice([_q("un"), _q("deux")], "rejete", "Décision déléguée. L'anglais est écrit, au CP : hors programme. "
                   "Les réponses sont justes.", ["hors_programme"])
    marques = goc.marquer(ex)
    assert [m["verdict"] for m in marques] == [goc.FAUSSE, goc.FAUSSE]
    assert {m["portee"] for m in marques} == {"exercice"} and marques[0]["motifs"] == ["hors_programme"]
    assert [m["reponse_verifiee"] for m in marques] == [0, 0]
    ambigu = _exercice([_q("un")], "rejete", "Décision déléguée : Chaque énoncé écrit déjà la phrase juste",
                       ["distracteurs_faciles", "enonce_ambigu"])
    assert goc.marquer(ambigu)[0]["reponse_verifiee"] is None  # un énoncé ambigu : la réponse n'est plus sûre


def test_un_rejet_sans_motif_et_un_exercice_pas_relu():
    assert [m["verdict"] for m in goc.marquer(_exercice([_q("un")], "rejete"))] == [goc.SANS_MOTIF]
    assert goc.marquer(_exercice([_q("un")], "genere")) == []


def test_le_jeu_compte_chaque_question_une_fois_avec_le_meilleur_verdict(tmp_path):
    meme = _q("la même question")
    _comparaison(tmp_path, "20261106-2028", {
        "aveugle-01": ("base", _exercice([meme, _q("autre")], "rejete")),
        "aveugle-02": ("entraine", _exercice([_q("entraînée")], "accepte")),
    })
    _comparaison(tmp_path, "20261115-1457", {
        "aveugle-01": ("modele", _exercice([meme], "rejete", "Décision déléguée. Q1 : faux ; Q4 : ?", ["reponse_fausse"])),
        "aveugle-02": ("procedural", _exercice([_q("tirée", figure={"type": "horloge"})], "accepte", "Décision déléguée. Bon.")),
    })
    jeu = goc.construire(tmp_path)
    par_enonce = {q["enonce"]: q for q in jeu["questions"]}
    assert len(jeu["questions"]) == 4
    q = par_enonce["la même question"]
    assert q["verdict"] == goc.FAUSSE and q["cle"] == "20261115-1457/aveugle-01/1"
    assert q["aussi_dans"] == ["20261106-2028/aveugle-01/1"] and q["auteur"] == "modele"
    assert par_enonce["autre"]["verdict"] == goc.SANS_MOTIF
    assert par_enonce["entraînée"]["auteur"] == "modele_entraine"
    assert par_enonce["tirée"]["auteur"] == "generateur" and par_enonce["tirée"]["media"] == ["figure"]
    assert jeu["anomalies"] == ["20261115-1457/aveugle-01 : question(s) [4] nommée(s), 1 question(s)"]
    assert [s["comparaison"] for s in jeu["sources"]] == ["20261106-2028", "20261115-1457"]
    c = goc.compter(jeu)
    assert c["questions"] == 4 and c["mesurables"] == 3 and c["mesurables_avec_media"] == 1
    assert c["mesurables_par_relecture"] == {"deleguee": 2, "enseignant": 1}
    assert c["par_auteur"]["modele"] == {goc.FAUSSE: 1, goc.SANS_MOTIF: 1}
    assert c["par_auteur"]["generateur"] == {goc.JUSTE: 1, "reponse_verifiee": 1}
    assert c["fautes_par_motif_sur"] == {"reponse_fausse": 1}


def test_deux_verdicts_contraires_sont_signales(tmp_path):
    meme = _q("la même question")
    _comparaison(tmp_path, "20261115-1457", {"aveugle-01": ("modele", _exercice([meme], "accepte"))})
    _comparaison(tmp_path, "20261120-0949", {"aveugle-01": ("modele", _exercice([meme], "rejete", "Q1 : faux",
                                                                                  ["reponse_fausse"]))})
    jeu = goc.construire(tmp_path)
    assert len(jeu["questions"]) == 1 and jeu["questions"][0]["verdict"] == goc.FAUSSE  # le plus récent
    assert jeu["anomalies"] == ["20261120-0949/aveugle-01/1 : « fausse », « juste » dans 20261115-1457/aveugle-01/1"]


def test_la_commande_ecrit_le_jeu(tmp_path, monkeypatch, capsys):
    _comparaison(tmp_path / "aveugle", "20261115-1457", {"aveugle-01": ("procedural", _exercice([_q("un")], "accepte"))})
    monkeypatch.setattr(aveugle, "racine", lambda: tmp_path / "aveugle")
    sortie = tmp_path / "correction" / "jeu.json"
    assert goc.main(["jeu", "--sortie", str(sortie)]) == 0
    jeu = json.loads(sortie.read_text(encoding="utf-8"))
    assert [q["verdict"] for q in jeu["questions"]] == [goc.JUSTE]
    assert '"mesurables": 1' in capsys.readouterr().out
