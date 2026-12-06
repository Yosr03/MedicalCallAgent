# MedicalCallAgent

### Agent conversationnel intelligent pour la prise de rendez-vous en imagerie médicale

![Python](https://img.shields.io/badge/Python-3.11-blue)
![PyTorch](https://img.shields.io/badge/PyTorch-Deep%20Learning-orange)
![NLP](https://img.shields.io/badge/NLP-Multilingual-green)
![SQLite](https://img.shields.io/badge/Database-SQLite-blue)
![Status](https://img.shields.io/badge/Status-In%20development-yellow)

> Projet académique d'ingénierie — Deep Learning, NLP et intelligence artificielle conversationnelle.
>
> Version intermédiaire en cours de développement. Ce prototype n'est pas destiné à un usage clinique réel.

---

## 1. Contexte et problématique

Les centres d'imagerie médicale reçoivent quotidiennement des appels concernant les prises de rendez-vous, les disponibilités des examens et les informations administratives.

La diversité des formulations, des langues et des examens demandés rend leur traitement automatique complexe.

**Comment concevoir un agent conversationnel multilingue capable de comprendre les demandes des patients, d'identifier les examens d'imagerie médicale et de gérer la logistique des rendez-vous tout en garantissant un comportement sécurisé et une faible latence ?**

MedicalCallAgent propose une architecture combinant traitement automatique du langage, modèles de Deep Learning, recherche d'information, règles métier et gestion conversationnelle.

---

## 2. Objectifs

- Comprendre les demandes formulées en français, anglais et Arabizi tunisien.
- Identifier les intentions simples et multiples.
- Identifier les examens à partir d'un catalogue médical fictif.
- Détecter les ambiguïtés et demander des clarifications.
- Répondre aux questions administratives à partir d'une base documentaire.
- Consulter dynamiquement un agenda simulé.
- Collecter les informations nécessaires à la prise de rendez-vous.
- Prévoir un transfert humain lorsque la demande dépasse le périmètre autorisé.
- Construire progressivement un pipeline vocal de bout en bout.
- Entraîner un modèle neuronal de détection de frustration.

Le système ne réalise aucun diagnostic et ne prend aucune décision clinique.

---

## 3. Architecture générale

Le diagramme suivant représente l'architecture cible du projet.
Certains composants sont encore en cours d'intégration.

```mermaid
flowchart TD
    A[Appel patient] --> B[IVR et contrôle qualité audio]
    B --> C[Speech-to-Text - Whisper]
    C --> D[Détection de langue - XLM-RoBERTa]
    D --> E[Normalisation et traduction vers anglais]
    E --> F[Qualification et classification des intentions]

    F --> G[Nouveau rendez-vous]
    F --> H[Rendez-vous existant]
    F --> I[Information générale]
    F --> J[Autre - Transfert humain]

    G --> K[Gazetteer et RapidFuzz]
    K --> L{Examen identifié ?}
    L -->|Non| M[Clarification ou LLM de secours]
    M --> K
    L -->|Oui| N[Confirmation examen]

    I --> O[RAG sécurisé]
    O --> P[FAQ administrative]
    O --> Q[Disponibilités SQLite]

    N --> R[Gestionnaire conversationnel]
    H --> R
    Q --> R

    R --> S[Collecte et sélection du créneau]
    S --> T[Questionnaire de sécurité]
    T --> U[Confirmation finale]
    U --> V[Réservation SQLite]

    P --> W[Génération de réponse]
    V --> W
    W --> X[Retraduction]
    X --> Y[Text-to-Speech - Piper]

    C -.-> Z[Contrôles de sécurité et frustration]
    F -.-> Z
    R -.-> Z
    T -.-> Z
    Z --> J
```

Le parcours textuel integre Gemini, la frustration, la reservation transactionnelle et les journaux anonymises. La validation audio reste a effectuer.

---

## 4. Technologies utilisées

| Technologie | Rôle |
|---|---|
| Python 3.11 | Développement principal |
| PyTorch | Inférence et composants neuronaux |
| XLM-RoBERTa | Représentations multilingues pour la détection de langue |
| MarianMT | Traduction automatique français-anglais et anglais-français |
| Scikit-learn | Classification multi-intentions et recherche documentaire |
| TF-IDF | Représentation lexicale des documents et requêtes |
| RapidFuzz | Recherche floue des examens |
| Joblib | Persistance des classificateurs |
| Faster-Whisper | Transcription vocale |
| Piper TTS | Synthèse vocale |
| SQLite | Agenda et rendez-vous simulés |
| Streamlit | Interface de consultation de l'agenda |
| Pytest | Tests et validation |
| Git / GitHub | Versionnement et collaboration |

---

## 5. Fonctionnalités développées

### 5.1 Qualification et classification des intentions

Le système combine un classificateur multi-label et des règles de cohérence administrative.

Les intentions internes couvrent notamment :

- Nouvelle réservation.
- Annulation.
- Modification de rendez-vous.
- Demande d'information.
- Demande de transfert humain.
- Expressions nécessitant une escalade de sécurité.

La distinction entre une demande de disponibilité et une demande de réservation est conservée.

La qualification cible reste organisée autour des quatre branches du cahier des charges.

### 5.2 Traitement multilingue

Le pipeline textuel prend en charge :

- Français.
- Anglais.
- Arabizi tunisien dans un vocabulaire métier contrôlé.

La traduction automatique est complétée par un mécanisme de vérification des informations importantes : modalité, région anatomique, latéralité, négation et préférences temporelles.

Une restauration temporelle contrôlée a été développée pour certaines omissions de traduction non ambiguës.

L'Arabizi repose actuellement sur une normalisation spécialisée et non sur un traducteur généraliste.

### 5.3 Identification des examens

Le moteur de matching utilise :

- Catalogue d'examens.
- Gazetteer et synonymes.
- Recherche floue.
- Filtrage par modalité.
- Gestion de la latéralité.
- Détection des examens confondables.
- Scores de confiance.
- Clarifications conversationnelles.

L'identification d'un examen ne constitue pas une validation médicale de sa pertinence.

### 5.4 RAG sécurisé

Le système de recherche documentaire combine :

- Base FAQ administrative fictive.
- Représentation TF-IDF.
- Recherche lexicale hybride.
- Alias multilingues.
- Contrôles de périmètre.

Les réponses sont limitées aux informations administratives disponibles dans la base documentaire.

Les questions médicales et les demandes hors périmètre nécessitent une orientation humaine.

### 5.5 Orchestration conversationnelle

Le routeur V3 permet notamment :

- Gestion du contexte entre plusieurs tours.
- Confirmation explicite de l'examen.
- Clarification de la latéralité.
- Changement d'examen.
- Interruptions par des questions administratives.
- Séparation de demandes multi-intentions.
- Conservation des tâches en attente.
- Escalade humaine prioritaire.

Le transfert humain est actuellement signalé par le logiciel.
Il ne correspond pas encore à un transfert téléphonique réel.

### 5.6 Gestion temporelle et disponibilités

Le module temporel reconnaît un ensemble contrôlé d'expressions en français, anglais et Arabizi.

Exemples :

| Expression | Interprétation |
|---|---|
| Tomorrow morning | Demain matin |
| Demain après-midi | Demain, de 12h à 18h |
| Ghodwa sbe7 | Demain matin |
| Ba3d ghodwa | Après-demain |
| Next week | Semaine prochaine |

La recherche SQLite prend en compte :

- L'identifiant de l'examen.
- La date demandée.
- La période horaire.
- La disponibilité du créneau.
- L'exclusion des créneaux passés.
- Le tri chronologique.

La recherche est effectuée en lecture seule.

Les disponibilites et la reservation transactionnelle sont integrees au parcours textuel.

### 5.7 Reservation transactionnelle

- Selection multilingue des creneaux.
- Questionnaire fixe de securite.
- Confirmation finale obligatoire.
- Transaction SQLite et protection contre les doubles reservations.

### 5.8 Detection de frustration

- MiniLM : 384 dimensions.
- TF-IDF et SVD : 64 dimensions.
- MLP PyTorch : 448 -> 32 -> 1.
- Seuil : 0.60.
- F1 interne : 0.8621.
- F1 externe synthetique : 0.7719.
- Objectif indicatif de 0.80 non atteint en externe.
- Inference moyenne a chaud : environ 29 ms.

### 5.9 Agent Gemini

- Modele : gemini-3.5-flash-lite.
- Maximum un appel LLM par tour.
- Sortie JSON validee avec Pydantic.
- Revalidation des examens par le gazetteer.
- Comptabilisation des appels et jetons.
- Reponses multilingues controlees.
- Gestion des erreurs API.

### 5.10 Journalisation anonymisee

Les journaux JSONL contiennent uniquement des metadonnees.
Aucun texte patient, identifiant, examen ou creneau.
Le fichier logs/anonymous_dialogue.jsonl est exclu de Git.

---

## 6. Structure du projet

```text
MedicalCallAgent/
|
|-- src/
|   |-- appointment/       # Agenda et réservation
|   |-- exam_matching/     # Identification des examens
|   |-- ivr/               # Qualification et intentions
|   |-- multilingual/      # Langues et traduction
|   |-- orchestration/     # Gestion conversationnelle
|   |-- rag/               # Recherche documentaire
|   |-- safety/            # Contrôles de sécurité
|   |-- stt/               # Speech-to-Text
|   |-- tts/               # Text-to-Speech
|
|-- data/
|   |-- annotations/       # Corpus annotés
|   |-- exams/             # Catalogue et évaluations
|   |-- faq/               # Base documentaire fictive
|
|-- models/                # Classificateurs locaux
|-- dashboard/             # Interface agenda
|-- scripts/               # Entraînement, tests et diagnostics
|-- tests/                 # Tests fonctionnels
|-- requirements.txt
|-- requirements-lock.txt
|-- .gitignore
|-- README.md
```

Les environnements virtuels, enregistrements audio, sauvegardes, journaux et bases SQLite locales sont exclus du versionnement.

---

## 7. Installation

### Prérequis

- Python 3.11.
- Git.
- Connexion Internet pour récupérer les modèles préentraînés.
- Microphone et périphérique audio pour les futurs tests vocaux.

### Environnement virtuel sous Windows

Depuis la racine du dépôt :

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip check
```

Le fichier `requirements-lock.txt` contient un instantané de l'environnement Windows de développement.

La reproductibilité dans un environnement vierge reste à vérifier.

### Modèles

Le projet utilise des modèles préentraînés téléchargés lors de l'initialisation des composants concernés.

Les classificateurs actifs sont :

- `models/xlmr_language_classifier.joblib`
- `models/multi_intent_augmented.joblib`

Leur distribution dépend de la vérification de la provenance des données d'entraînement.

Le modèle vocal Piper doit être obtenu séparément et placé dans :

```text
models/tts/fr_FR-siwis-medium.onnx
models/tts/fr_FR-siwis-medium.onnx.json
```

Seuls des fichiers Joblib provenant d'une source de confiance doivent être chargés.

---

## 8. Initialisation de l'agenda simulé

La base SQLite locale n'est pas distribuée dans le dépôt.

Pour initialiser le schéma :

```powershell
python -c "from src.appointment.database import initialize_database; initialize_database()"
```

Le script de génération des créneaux futurs est :

```powershell
python -m scripts.seed_future_slots
```

Ce script modifie l'agenda local en ajoutant des créneaux simulés.
Il doit être utilisé uniquement dans un environnement de développement.

### Dashboard

```powershell
python -m streamlit run dashboard/agenda.py
```

Adresse locale :

```text
http://localhost:8501
```

---

## 9. Démonstration textuelle

Depuis un terminal Python ouvert à la racine du projet :

```python
from src.orchestration.exam_conversation_router_v3 import (
    ExamConversationRouterV3
)

agent = ExamConversationRouterV3(
    multilingual=True,
    rag_enabled=True,
    multi_intent_enabled=True
)

print(agent.process(
    "I want to book a brain MRI."
))

print(agent.process(
    "Yes, I confirm."
))
```

La confirmation de l'examen ne déclenche pas automatiquement une réservation.

---

## 10. Tests et validation

Exemples de suites de tests textuels :

```powershell
python -m scripts.test_orchestration_v3_final
python -m scripts.test_multilingual_conversations
python -m scripts.test_multi_intent_separator
python -m scripts.test_guarded_faq_retriever
python -m scripts.test_v3_rag_integration
python -m scripts.test_temporal_constraints
```

Le test de recherche dynamique est également disponible :

```powershell
python -m scripts.test_dynamic_availability
```

Cette dernière suite contient des tests sur une base temporaire et des vérifications dépendant des créneaux de l'agenda local du 2 décembre 2026.
Elle nécessite donc des fixtures compatibles avec cette date de référence.

### Résultats intermédiaires

| Composant | Contrôles réussis |
|---|---:|
| Checkpoint orchestration V3 | 231/231 |
| Classification administrative ciblée et multilingue | 24/24 |
| RAG sécurisé | 134/134 |
| Extraction temporelle | 68/68 |
| Recherche dynamique SQLite | 45/45 |
| Restauration temporelle ciblée | 20/20 |

Ces résultats correspondent à des campagnes de tests effectuées pendant le développement.

Certaines suites se recoupent. Ces chiffres ne représentent ni une précision clinique ni une évaluation indépendante sur des patients réels.

Les tests audio nécessitent des modèles et périphériques spécifiques et ne doivent pas être exécutés automatiquement avec l'ensemble des scripts historiques.

---

## 11. Avancement des Work Packages

| WP | Contenu | État |
|---|---|---|
| WP1 | Données simulées et catalogue | Partiellement validé |
| WP2 | STT, qualité audio et TTS | Composants développés, validation complète reportée |
| WP3 | Qualification et filtrage | Fonctionnel sur les scénarios textuels testés |
| WP4 | Identification des examens | Matching développé, validation complète à poursuivre |
| WP5 | Detection neuronale de frustration | Integree, F1 externe sous la cible |
| WP6 | Agent virtuel et agenda | Parcours textuel teste |
| WP7 | Escalade et journalisation | Tests textuels reussis |

---

## 12. Sécurité et confidentialité

MedicalCallAgent est un prototype académique.

Principes de conception :

- Aucun diagnostic médical.
- Aucune évaluation clinique de la gravité ou de la pertinence d'un examen.
- Escalade humaine pour les demandes médicales ou hors périmètre.
- Blocage des demandes ambiguës.
- Confirmation explicite avant toute réservation.
- Consultation des disponibilités en lecture seule.
- Exclusion des données personnelles et enregistrements vocaux du dépôt.
- Utilisation prévue de données fictives ou anonymisées.

Ces mécanismes ne constituent pas une certification de sécurité médicale.

---

## 13. Limites et prochaines etapes

- Verifier les 180 examens, 200 phrases et 20 audios.
- Valider globalement les quatre branches de qualification.
- Comparer gazetteer seul et gazetteer avec LLM.
- Completer les disponibilites independantes.
- Finaliser la couverture multilingue et la retraduction.
- Analyser les erreurs du detecteur de frustration.
- Evaluer le SNR, le WER et la qualite TTS.
- Integrer le message IVR et le pipeline audio vers audio.
- Mesurer la latence de bout en bout.
- Finaliser le demonstrateur et les livrables.

Les tests vocaux restent reportes.
Le prototype ne constitue pas un dispositif medical valide.

---

## 14. Cadre académique

Projet d'ingénierie de troisième année.

**Domaine :** Deep Learning, NLP, traitement de la parole et agents conversationnels.

**Sujet :** Prise de rendez-vous en imagerie médicale, de l'appel à la confirmation.

**Statut :** En cours de développement.

Ce dépôt documente une démarche progressive de conception, d'implémentation et de validation expérimentale.

<!-- FINAL_EVALUATION_START -->

## Final experimental evaluation

| Component | Result |
|---|---|
| Medical examination catalogue | 180 examinations |
| Multi-intent annotated dataset | 551 rows |
| Frustration dataset | 600 rows |
| External frustration evaluation | 60 examples |
| FR/EN STT evaluation corpus | 24 audio recordings |
| Regression tests | 124/124 passed |
| Examination identification Top-1 | 91.43% |
| Frustration F1 - French and English | 87.18% |
| Frustration F1 - All languages | 77.19% |
| Piper French MOS | 4.76/5 |
| ElevenLabs English MOS | 4.68/5 |
| Previous FR/EN audio benchmark | Mean latency 3.18 s |
| Frontend production build | Passed |
| SQLite integrity | Passed |

The examination identification benchmark obtained the same
Top-1 accuracy with and without LLM assistance.
The LLM fallback was invoked in 3% of the evaluation cases.

### Supported languages

- French: primary supported language.
- English: supported through the multilingual pipeline.
- Tunisian Arabic / Arabizi: experimental support.
  Reliable end-to-end voice interaction is not yet validated.

### Limitations

- The audio-to-audio latency target of 5 seconds is not
  achieved on every evaluated turn.
- Local STT fallback can increase response latency.
- Global frustration F1 remains below the 0.80 target,
  although the French-English subset exceeds it.
- Tunisian speech recognition and IVR qualification
  require further evaluation.
- Human handoff is simulated in the prototype.
- This application is an academic prototype, not a
  clinical decision-making system.

### Safety and privacy

The assistant handles administrative appointment logistics.
It does not provide diagnoses, interpret medical results,
or determine clinical urgency.

Medical requests outside its scope, positive safety
answers and explicit human requests require human handoff.

Only simulated patient data should be used.
API credentials must remain outside version control.
Runtime appointment databases and private call logs
must not be published.

<!-- FINAL_EVALUATION_END -->
