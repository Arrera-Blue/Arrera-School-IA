# Scripts

Des outils lancés à la main pour **fabriquer ou vérifier des données** du dépôt, et quelques essais. L'application ne les
importe jamais (`generateur/` n'en dépend pas) ; pytest ne les parcourt pas (`testpaths = tests`). Certains demandent
des bibliothèques **hors des dépendances du projet**, à installer à part (dans un environnement séparé) : elles ne
servent qu'ici.

## `programmes/` : les programmes officiels (`generateur/programmes/*.yaml`)

| Script | Rôle | Demande |
|---|---|---|
| `extraire_pdf.py` | le texte des PDF du Bulletin officiel, page par page | `pypdf` |
| `extraire_objectifs.py` | les objectifs d'une classe du cycle 3 ou 4 (6e, 5e), avec `entetes-*.json` | — |
| `construire_referentiel.py` | les fichiers `maths-6e.yaml`… (corrections à la main listées dans le script) | `pyyaml` |
| `verifier_mot_pour_mot.py` | chaque libellé retrouvé tel quel dans le texte officiel | — |
| `extraire_objectifs_c2.py` | les objectifs du français du cycle 2 (CP, CE1, CE2 : un tableau à deux colonnes) | — |
| `construire_referentiel_c2.py` | `francais-cp.yaml`, `-ce1.yaml`, `-ce2.yaml` (identifiants, champ « qcm ») | `pyyaml` |
| `verifier_mot_pour_mot_c2.py` | les libellés du cycle 2 (et les titres des thèmes de 2026) retrouvés tels quels dans le texte officiel | `pyyaml` |
| `extraire_objectifs_2026.py` | les programmes de 2026 du cycle 2 : sciences et technologie, histoire-géographie ; chaque morceau de texte rangé dans sa colonne par sa position sur la page | `pypdf` |
| `construire_referentiel_2026.py` | `sciences-et-technologie-cp.yaml`…, `histoire-geo-cp.yaml`… (identifiants, champ « qcm », colonne d'origine) | `pyyaml` |
| `extraire_objectifs_lv.py` | le programme de langues vivantes de 2026 du cycle 2 (lot 3) : les attendus de fin d'année et les objectifs d'apprentissage, rangés par position comme en 2026 ; le niveau du CECRL de chaque libellé lu dans la couleur du texte, confronté aux marques « (A1) » | `pypdf` |
| `extraire_objectifs_maths_c2.py` | le programme de maths du cycle 2 (lot 5) : le PDF lu en mode mise en page, la colonne des objectifs coupée à celle des exemples ; fractions en étage, sous-titres dans un tableau, tableau sans en-tête | `pypdf` |
| `construire_referentiel_maths_c2.py` | `maths-cp.yaml`, `-ce1.yaml`, `-ce2.yaml` (identifiants, champ « qcm », les trois objectifs sans puce du CE2) | `pyyaml` |
| `verifier_mot_pour_mot_maths_c2.py` | chaque libellé des maths du cycle 2 retrouvé dans le texte ordinaire du PDF (une autre lecture) | `pypdf`, `pyyaml` |
| `construire_referentiel_lv.py` | `anglais-cp.yaml`, `-ce1.yaml`, `-ce2.yaml` (identifiants, code de la compétence, champ « qcm », colonne d'origine, niveau du CECRL) | `pyyaml` |
| `extraire_objectifs_emc_c2.py` | le programme d'EMC du CP au CE2 (lot 4 : annexe de l'arrêté du 29 mai 2024, BO n° 24) : les « Contenus d'enseignement » de chaque classe, les puces « » (U+F0B7) terminées par « ; » ou « . », une puce continuée sans nouvelle puce, les notions du thème | `pypdf` |
| `construire_referentiel_emc_c2.py` | `emc-cp.yaml`, `-ce1.yaml`, `-ce2.yaml` (identifiants, notions du thème, champ « qcm » : une connaissance oui, une attitude à développer non) | `pyyaml` |
| `verifier_mot_pour_mot_emc_c2.py` | chaque libellé d'EMC retrouvé dans le texte ordinaire du PDF | `pypdf`, `pyyaml` |
| `extraire_objectifs_arts_c2.py` | les arts plastiques du cycle 2 (lot 6 : annexe 1 de l'arrêté du 17 juillet 2020, BO n° 31, **un programme de cycle**) : les compétences travaillées (avec les domaines du socle), les attendus de fin de cycle, les connaissances de chaque question ; signale un mot coupé par une espace | `pypdf` |
| `construire_referentiel_arts_c2.py` | `arts-plastiques-cp.yaml`, `-ce1.yaml`, `-ce2.yaml` : les mêmes libellés dans les trois classes (identifiants, colonne, socle, champ « qcm ») | `pyyaml` |
| `verifier_mot_pour_mot_arts_c2.py` | chaque libellé des arts plastiques retrouvé dans le texte ordinaire du PDF | `pypdf`, `pyyaml` |
| `extraire_objectifs_musique_c2.py` | l'éducation musicale du cycle 2 (lot 7 : le même PDF que les arts plastiques) : les compétences, les attendus, et les connaissances et compétences associées avec leurs deux sortes de puces, « - » et « » (U+F0A7) | `pypdf` |
| `construire_referentiel_musique_c2.py` | `education-musicale-cp.yaml`, `-ce1.yaml`, `-ce2.yaml` : les mêmes libellés dans les trois classes (identifiants, colonne, socle, la sorte de puce dans `sous_theme`, champ « qcm ») | `pyyaml` |
| `verifier_mot_pour_mot_musique_c2.py` | chaque libellé de l'éducation musicale retrouvé dans le texte ordinaire du PDF | `pypdf`, `pyyaml` |
| `construire_referentiel_francais_c3.py` | le français du CM1 et du CM2 (lot 9) : `francais-cm1.yaml`, `-cm2.yaml`, des brouillons d'`extraire_objectifs.py` (l'annexe de français du cycle 3, la même qu'en 6e) ; les corrections et le champ « qcm » listés dans le script | `pyyaml` |
| `verifier_mot_pour_mot_francais_c3.py` | chaque libellé du français du CM1 et du CM2 retrouvé dans le texte du PDF | `pyyaml` |

Méthode : `docs/etapes/etape-E2-programmes.md` (6e, 5e) ; `docs/Generateur-Procedural/cycle-2-cp-ce1-ce2.md` §11.4
(français du cycle 2) ; `docs/Generateur-Procedural/lot-2-questionner-le-monde.md` §11.1 (sciences et
histoire-géographie du cycle 2) ; `docs/Generateur-Procedural/lot-3-anglais.md` §11.1 (langues vivantes du cycle 2) ;
`lot-5-maths-cycle-2.md` §9.1 (maths du cycle 2) ; `lot-4-emc.md` §6.2 (EMC) ; `lot-6-arts-plastiques.md` §6.3 (arts
plastiques) ; `lot-7-education-musicale.md` §6.2 (éducation musicale). (`docs/` est à côté du dépôt, non versionné.)

Les programmes de 2026, de bout en bout (les PDF téléchargés à part, dans un dossier vide) :

```bash
python -I scripts/programmes/extraire_objectifs_2026.py sciences bo24.pdf 4 15 > sciences.json
python -I scripts/programmes/extraire_objectifs_2026.py histoire-geo annexe-3-hg-c2.pdf 1 8 > histoire-geo.json
python -I scripts/programmes/construire_referentiel_2026.py sciences.json histoire-geo.json generateur/programmes
python -I scripts/programmes/verifier_mot_pour_mot_c2.py <texte officiel.txt> generateur/programmes/histoire-geo-cp.yaml
```

Le programme de langues vivantes (le PDF du BO n° 12 du 19 mars 2026, annexe 1 : pages 14 à 47) :

```bash
python -I scripts/programmes/extraire_objectifs_lv.py bo12.pdf 14 47 > anglais.json
python -I scripts/programmes/construire_referentiel_lv.py anglais.json generateur/programmes
python -I scripts/programmes/verifier_mot_pour_mot_c2.py <texte officiel.txt> generateur/programmes/anglais-cp.yaml
```

L'EMC (le PDF du BO n° 24 du 13 juin 2024, téléchargé à la main : `cache/emc-sources/bo/bo24.pdf`) ; les arts plastiques
et l'éducation musicale (l'annexe 1 du BO n° 31 du 30 juillet 2020 : `cache/arts-sources/bo/`) :

```bash
python -I scripts/programmes/extraire_objectifs_emc_c2.py bo24.pdf > emc.json
python -I scripts/programmes/construire_referentiel_emc_c2.py emc.json generateur/programmes
python -I scripts/programmes/verifier_mot_pour_mot_emc_c2.py bo24.pdf generateur/programmes/emc-c*.yaml
python -I scripts/programmes/extraire_objectifs_arts_c2.py annexe1.pdf > arts.json
python -I scripts/programmes/construire_referentiel_arts_c2.py arts.json generateur/programmes
python -I scripts/programmes/verifier_mot_pour_mot_arts_c2.py annexe1.pdf generateur/programmes/arts-plastiques-c*.yaml
python -I scripts/programmes/extraire_objectifs_musique_c2.py annexe1.pdf > musique.json
python -I scripts/programmes/construire_referentiel_musique_c2.py musique.json generateur/programmes
python -I scripts/programmes/verifier_mot_pour_mot_musique_c2.py annexe1.pdf generateur/programmes/education-musicale-c*.yaml
```

Le français du CM1 et du CM2 (lot 9 : l'annexe de français du cycle 3, `cache/francais-c3-sources/bo/`) :

```bash
python -I scripts/programmes/extraire_pdf.py cache/francais-c3-sources/bo textes/
python -I scripts/programmes/extraire_objectifs.py textes/<annexe>.txt "Cours moyen première année" scripts/programmes/entetes-francais-c3.json > brouillons/francais-cm1.json
python -I scripts/programmes/extraire_objectifs.py textes/<annexe>.txt "Cours moyen deuxième année" scripts/programmes/entetes-francais-c3.json > brouillons/francais-cm2.json
python -I scripts/programmes/construire_referentiel_francais_c3.py brouillons generateur/programmes
python -I scripts/programmes/verifier_mot_pour_mot_francais_c3.py textes/<annexe>.txt generateur/programmes
```

## `conjugaison/` : les tables de conjugaison (`generateur/procedural/donnees/francais/`)

| Script | Rôle | Demande |
|---|---|---|
| `construire_conjugaisons.py` | `conjugaisons.yaml` et `terminaisons.yaml` ; **la source de ces tables** : pour ajouter un verbe, le modifier et le relancer | `pyyaml` |
| `verifier_conjugaisons.py` | le second contrôle : chaque forme comparée à Verbiste (les deux tables : `conjugaisons.yaml`, `conjugaisons_cm.yaml`) | `verbecc` (LGPL, environnement séparé) |
| `page_relecture_conjugaisons.py` | la page de relecture en grilles, pour l'enseignant | `pyyaml` |
| `construire_conjugaisons_cm.py` | le CM1 et le CM2 (lot 9, étape 9.4) : `conjugaisons_cm.yaml`, `terminaisons_cm.yaml`, `marques.yaml`, à part des tables du cycle 2 | `pyyaml` |
| `page_relecture_conjugaisons_cm.py` | leur page de relecture, en grilles | `pyyaml` |

Après une modification, la table n'est plus relue : la faire relire et valider
(`python -m generateur.procedural.tables relire francais/conjugaisons --par "…"`). Méthode :
`docs/Generateur-Procedural/lot-1-francais.md` §11.

## `accords/` : les tables des accords (`generateur/procedural/donnees/francais/`)

| Script | Rôle | Demande |
|---|---|---|
| `construire_accords.py` | `noms.yaml`, `adjectifs.yaml`, `pluriels_irreguliers.yaml`, `feminins.yaml` ; **la source de ces tables** | `pyyaml` |
| `verifier_accords.py` | le second contrôle : genres, pluriels, formes et erreurs typiques comparés à Lexique 3.83 | `Lexique383.tsv` (lexique.org, CC BY-SA 4.0, téléchargé à part) |
| `page_relecture_accords.py` | la page de relecture des quatre tables, pour l'enseignant | `pyyaml` |
| `construire_accords_cm.py` | le CM1 et le CM2 (lot 9, étape 9.5) : `determinants.yaml`, `adjectifs_cm.yaml`, `participes.yaml`, `participes_avoir.yaml`, à part des tables du cycle 2 | `pyyaml` |
| `verifier_accords_cm.py` | leur second contrôle : `lexique` (adjectifs et déterminants comparés à Lexique 3.83), `verbiste` (les participes) | `Lexique383.tsv` ; `verbecc` (environnement séparé) |
| `page_relecture_accords_cm.py` | leur page de relecture | `pyyaml` |

Méthode : `docs/Generateur-Procedural/lot-1-francais.md` §11.2.

## `phrase/` : la table des phrases (`generateur/procedural/donnees/francais/phrases.yaml`)

| Script | Rôle | Demande |
|---|---|---|
| `construire_phrases.py` | `phrases.yaml` : 62 phrases, leur type, leurs formes, la nature de chaque mot ; **la source de la table** | `pyyaml` |
| `verifier_phrases.py` | le second contrôle : la nature de chaque mot parmi les catégories que Lexique 3.83 lui donne | `Lexique383.tsv` (à part) |
| `page_relecture_phrases.py` | la page de relecture de la table, pour l'enseignant | `pyyaml` |
| `construire_phrases_cm.py` | le CM1 et le CM2 (lot 9, étape 9.6) : `phrases_cm.yaml`, `negations.yaml`, `interrogations.yaml`, `pronoms.yaml`, à part de la table du cycle 2 | `pyyaml` |
| `verifier_phrases_cm.py` | leur second contrôle : les natures comparées à Lexique 3.83, les pronoms, les négations | `Lexique383.tsv` (à part) |
| `page_relecture_phrases_cm.py` | leur page de relecture | `pyyaml` |

Méthode : `docs/Generateur-Procedural/lot-1-francais.md` §11.3.

## `fonctions/` : les tables des fonctions du CM1 et du CM2 (`generateur/procedural/donnees/francais/`)

| Script | Rôle | Demande |
|---|---|---|
| `construire_fonctions.py` | `fonctions.yaml` (des phrases découpées en groupes et leur fonction), `groupes_nominaux.yaml`, `phrases_complexes.yaml` (lot 9, étape 9.7) ; **la source de ces tables** | `pyyaml` |
| `verifier_fonctions.py` | leur second contrôle : chaque mot, le verbe, le nom noyau, l'épithète et l'attribut comparés à Lexique 3.83 | `Lexique383.tsv` (à part) |
| `page_relecture_fonctions.py` | leur page de relecture, pour l'enseignant | `pyyaml` |

Méthode : `docs/Generateur-Procedural/lot-9-francais-cm1-cm2.md` §6.5.

## `vocabulaire/` : les tables du vocabulaire (`generateur/procedural/donnees/francais/`)

| Script | Rôle | Demande |
|---|---|---|
| `construire_vocabulaire.py` | `contraires`, `prefixes`, `familles`, `lettres_muettes`, `categories`, `niveaux_de_langue` ; **la source de ces tables** ; Lexique 3.83 y choisit les pièges qui ne sont pas de vrais mots | `pyyaml`, `Lexique383.tsv` (à part) |
| `verifier_vocabulaire.py` | le second contrôle : mots, classes, pièges, un seul rangement par mot, comparés à Lexique 3.83 | `Lexique383.tsv` (à part) |
| `page_relecture_vocabulaire.py` | la page de relecture des six tables, pour l'enseignant | `pyyaml` |
| `construire_vocabulaire_cm.py` | le CM1 et le CM2 (lot 9, étape 9.8) : `synonymes`, `polysemie`, `suffixes`, `mots_frequents`, à part des tables du cycle 2 ; **la source de ces tables** | `pyyaml` |
| `verifier_vocabulaire_cm.py` | leur second contrôle : `telecharger` les pages du Wiktionnaire et du CNRTL dans un dossier à part, puis `verifier` (python -I) : les synonymes confirmés, jamais deux synonymes parmi les propositions, les sens, les suffixes, les mots fréquents dans Lexique 3.83 | `pyyaml`, `Lexique383.tsv` (à part), le réseau |
| `page_relecture_vocabulaire_cm.py` | leur page de relecture | `pyyaml` |

Méthode : `docs/Generateur-Procedural/lot-1-francais.md` §11.4.

## `histoire_geo/` : les tables de l'histoire et de la géographie (`generateur/procedural/donnees/histoire-geo/`)

| Script | Rôle | Demande |
|---|---|---|
| `page_relecture_histoire.py` | la page de relecture des 5 tables (calendrier, durées, périodes, repères, Préhistoire), avec leurs sources et ce qui n'est jamais demandé | `pyyaml` |
| `page_relecture_geographie.py` | la page de relecture des 7 tables de la géographie sans carte (continents et océans, points cardinaux, lieux du monde, mots, climats, France, villes), avec leurs sources et ce qui n'est jamais demandé | `pyyaml` |

Les tables sont écrites à la main (petites, chaque ligne avec sa source : le programme d'abord, sinon Wikipédia ou le
Wiktionnaire) : `docs/Generateur-Procedural/lot-2-questionner-le-monde.md` §11.2 et §11.5.

## `sciences_et_technologie/` : les tables des sciences (`generateur/procedural/donnees/sciences-et-technologie/`)

| Script | Rôle | Demande |
|---|---|---|
| `page_relecture_vivant.py` | la page de relecture des 9 tables du vivant (vivant ou non, animaux, régimes, sens, plante, vie d'une plante, petits, locomotion, chaînes), avec leurs sources et ce qui n'est jamais demandé | `pyyaml` |
| `page_relecture_corps_matiere.py` | la page de relecture des 14 tables du corps humain (aliments, articulations, os, dents, muscles, effort) et de la matière et des objets (eau, changements d'état, masse et place, matériaux, circuit, objets, solides et liquides, ordinateur) | `pyyaml` |

Les tables sont écrites à la main, chaque ligne avec sa source (le programme, sinon la page Wikipédia ou Wiktionnaire
lue) : `docs/Generateur-Procedural/lot-2-questionner-le-monde.md` §11.3 (le vivant), §11.4 (le corps, la matière et
les objets).

## `anglais/` : les tables de l'anglais (`generateur/procedural/donnees/anglais/`)

| Script | Rôle | Demande |
|---|---|---|
| `verifier_nombres_calendrier.py` | le second contrôle des tables `nombres` et `calendrier` : chaque ligne, et chaque nombre de 1 à 99 formé par le générateur, confrontés au wikitexte des pages sources (Wiktionary, Wiktionnaire), téléchargé à part par l'API de Wikimedia | `pyyaml` |
| `page_relecture_nombres.py` | la page de relecture des tables `nombres` et `calendrier`, avec leurs sources, des questions tirées et ce qui n'est jamais demandé | `pyyaml` |
| `verifier_mots.py` | le second contrôle des 9 tables du vocabulaire (`couleurs`, `corps`… `vetements`) : le sens de chaque mot confronté à son entrée du Wiktionnaire (ou du Wiktionary), et chaque citation du programme retrouvée à sa page, dans sa classe | `pyyaml`, `pypdf` ; le wikitexte des entrées et le PDF du BO n° 12, téléchargés à part |
| `page_relecture_mots.py` | la page de relecture des 9 tables du vocabulaire : la règle 13 et ses cas limites, puis chaque table, ses sources, ses mots écartés et des questions tirées | `pyyaml` |
| `verifier_dialogue.py` | le second contrôle des 2 tables du dialogue (`formules`, `questions`) : le sens de chaque formule et chaque question en français confrontés à leur entrée du Wiktionnaire (ou du Wiktionary), et chaque citation du programme retrouvée à sa page, dans sa classe | `pyyaml`, `pypdf` ; le wikitexte des entrées et le PDF du BO n° 12, téléchargés à part |
| `page_relecture_dialogue.py` | la page de relecture des 2 tables du dialogue : les moments des formules, puis chaque table, ses sources, ce qui est écarté et des questions tirées | `pyyaml` |
| `echantillons_voix.py` | les voix anglaises à écouter (étape 3.4) : pour chaque voix britannique de Piper de `modeles/piper/`, le même extrait d'exercice d'anglais lu comme dans la page (le français par la voix française, l'anglais par la voix essayée), un MP3 par voix ; et `mots.html` (étape 3.5), chaque mot que le CP et le CE1 entendent seul, un bouton par voix | `piper-tts`, `soundfile` ; les voix téléchargées à part (lot 3 §11.5) |

Les tables sont écrites à la main (petites, chaque ligne avec sa source : les exemples du programme d'abord, puis le
Wiktionary pour la graphie britannique et le Wiktionnaire pour le sens en français) :
`docs/Generateur-Procedural/lot-3-anglais.md` §11.2 à §11.6.

```bash
python -I scripts/anglais/verifier_mots.py <dossier des wikitextes> bo12.pdf   # fr/<mot>.txt, en/<mot>.txt
python -I scripts/anglais/page_relecture_mots.py ../docs/Generateur-Procedural/relecture/anglais-mots.md
python -I scripts/anglais/verifier_dialogue.py <dossier des wikitextes> bo12.pdf   # fr/<titre>.txt, en/<titre>.txt
python -I scripts/anglais/page_relecture_dialogue.py ../docs/Generateur-Procedural/relecture/anglais-dialogue.md
python -I scripts/anglais/echantillons_voix.py sortie/voix-anglaises   # un MP3 par voix anglaise, et mots.html
```

## `maths/` : les maths du cycle 2 (lot 5)

| Script | Rôle | Demande |
|---|---|---|
| `verifier_nombres_en_lettres.py` | l'écriture des nombres en lettres du générateur (0 à 10 000) comparée à num2words (installé à part : `pip install num2words`), en deux temps : `ecrire` avec le Python du projet, `comparer` avec celui de num2words | `num2words` (à part) |
| `echantillons_voix_maths.py` | une page à écouter : des phrases de maths du cycle 2, ce que la voix reçoit (`lecture.prononcable`), le son de la voix de `config.yaml` : `python -I scripts/maths/echantillons_voix_maths.py sortie/voix-maths` | `piper-tts` (celui du projet) |

Méthode : `docs/Generateur-Procedural/lot-5-maths-cycle-2.md` §9.

## `lexique/` : la liste des mots de Lexique 3.83 (`generateur/moteur/validation/lexique/`)

| Script | Rôle | Demande |
|---|---|---|
| `construire_lexique.py` | `mots.txt.gz` (l'orthographe de chaque mot, compressée : 324 Ko ; le même fichier à chaque construction) et `LISEZMOI.md` (source, licence CC BY-SA 4.0) : N4 du français y reconnaît une forme verbale inventée par le modèle | `Lexique383.tsv` (lexique.org, téléchargé à part) |

Méthode et mesure : `docs/Generateur-Procedural/controle-du-modele.md`.

## `essais/` : des essais ponctuels

| Script | Rôle |
|---|---|
| `banc_prompt.py` (+ `demandes.json`) | le banc du prompt principal (26/10) : `docs/etapes/etape-prompt-principal.md` |
| `contre_verification_essai.py` | l'essai de la contre-vérification (IA1.4) : `docs/etapes/etape-IA0-cadrage.md` |
| `criteres/lot-1-francais.json` | les 20 demandes réelles du critère de fin du lot 1 (et la graine de chaque exercice accepté), pour `python -m generateur.entrainement aveugle chemins --demandes …` : `docs/Generateur-Procedural/lot-1-francais.md` §11.5 |
| `criteres/lot-2-questionner-le-monde.json` | les 20 demandes réelles du critère de fin du lot 2 (10 en sciences, 10 en histoire-géographie), ce que l'enseignant complète dans le formulaire, la graine et l'exercice de chacune, pour la même comparaison : `docs/Generateur-Procedural/lot-2-questionner-le-monde.md` §11.6 |
| `criteres/lot-3-anglais.json` | les 20 demandes réelles du critère de fin du lot 3 (12 au CE2, 4 au CE1, 4 au CP) et la graine de chacune, pour la même comparaison : `docs/Generateur-Procedural/lot-3-anglais.md` §11.7 |
| `criteres/lot-5-maths.json` | les 20 demandes réelles du critère de fin du lot 5 (6 au CP, 7 au CE1, 7 au CE2), la graine et l'exercice de chacune : `docs/Generateur-Procedural/lot-5-maths-cycle-2.md` §9.9 |
| `criteres/lot-4-emc.json` | les 20 demandes réelles du critère de fin du lot 4 (6 au CP, 7 au CE1, 7 au CE2), la graine et l'exercice de chacune : `docs/Generateur-Procedural/lot-4-emc.md` §6.8 |
| `criteres/lot-6-arts-plastiques.json` | les 20 demandes réelles du critère de fin du lot 6 (6 au CP, 7 au CE1, 7 au CE2), la graine et l'exercice de chacune : `docs/Generateur-Procedural/lot-6-arts-plastiques.md` §6.8 |
| `criteres/lot-9-francais-cm1-cm2.json` | les 20 demandes réelles du critère de fin du lot 9 (10 au CM1, 10 au CM2 ; deux par générateur et par classe), la graine et l'exercice de chacune : `docs/Generateur-Procedural/lot-9-francais-cm1-cm2.md` §6.7 |
| `criteres/lot-7-education-musicale.json` | les 20 demandes réelles du critère de fin du lot 7 (6 au CP, 7 au CE1, 7 au CE2 ; le vocabulaire du son, les instruments, les sons fabriqués) et la graine de chacune : `docs/Generateur-Procedural/lot-7-education-musicale.md` §6.7 |
| `demandes-emc-jugement.json` | 7 demandes de jugement en EMC (les émotions, les règles de l'école, la politesse, le harcèlement, le bien commun, la devise), pour le banc du prompt : la consigne de l'EMC, `docs/Generateur-Procedural/lot-4-emc.md` §6.6 |
| `demandes-arts-pratique.json` | 6 demandes d'arts plastiques qui partent au modèle (les œuvres, les peintres, décrire une œuvre, les émotions devant une œuvre, les couleurs complémentaires), pour le banc du prompt : une consigne essayée et non retenue, `docs/Generateur-Procedural/lot-6-arts-plastiques.md` §6.7 |
