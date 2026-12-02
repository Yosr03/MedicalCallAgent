# MedicalCallAgent

### Agent conversationnel intelligent pour la prise de rendez-vous en imagerie m?dicale

![Python](https://img.shields.io/badge/Python-3.11-blue)
![PyTorch](https://img.shields.io/badge/PyTorch-Deep%20Learning-orange)
![NLP](https://img.shields.io/badge/NLP-Multilingual-green)
![SQLite](https://img.shields.io/badge/Database-SQLite-blue)
![Status](https://img.shields.io/badge/Status-In%20development-yellow)

> Projet acad?mique d'ing?nierie ? Deep Learning, NLP et intelligence artificielle conversationnelle.
>
> Version interm?diaire en cours de d?veloppement. Ce prototype n'est pas destin? ? un usage clinique r?el.

---

## 1. Contexte et probl?matique

Les centres d'imagerie m?dicale re?oivent quotidiennement des appels concernant les prises de rendez-vous, les disponibilit?s des examens et les informations administratives.

La diversit? des formulations, des langues et des examens demand?s rend leur traitement automatique complexe.

**Comment concevoir un agent conversationnel multilingue capable de comprendre les demandes des patients, d'identifier les examens d'imagerie m?dicale et de g?rer la logistique des rendez-vous tout en garantissant un comportement s?curis? et une faible latence ?**

MedicalCallAgent propose une architecture combinant traitement automatique du langage, mod?les de Deep Learning, recherche d'information, r?gles m?tier et gestion conversationnelle.

---

## 2. Objectifs

- Comprendre les demandes formul?es en fran?ais, anglais et Arabizi tunisien.
- Identifier les intentions simples et multiples.
- Identifier les examens ? partir d'un catalogue m?dical fictif.
- D?tecter les ambigu?t?s et demander des clarifications.
- R?pondre aux questions administratives ? partir d'une base documentaire.
- Consulter dynamiquement un agenda simul?.
- Collecter les informations n?cessaires ? la prise de rendez-vous.
- Pr?voir un transfert humain lorsque la demande d?passe le p?rim?tre autoris?.
- Construire progressivement un pipeline vocal de bout en bout.
- Entra?ner un mod?le neuronal de d?tection de frustration.

Le syst?me ne r?alise aucun diagnostic et ne prend aucune d?cision clinique.

---

## 3. Architecture g?n?rale

Le diagramme suivant repr?sente l'architecture cible du projet.
Certains composants sont encore en cours d'int?gration.

```mermaid
flowchart TD
    A[Appel patient] --> B[IVR et contr?le qualit? audio]
    B --> C[Speech-to-Text - Whisper]
    C --> D[D?tection de langue - XLM-RoBERTa]
    D --> E[Normalisation et traduction vers anglais]
    E --> F[Qualification et classification des intentions]

    F --> G[Nouveau rendez-vous]
    F --> H[Rendez-vous existant]
    F --> I[Information g?n?rale]
    F --> J[Autre - Transfert humain]

    G --> K[Gazetteer et RapidFuzz]
    K --> L{Examen identifi? ?}
    L -->|Non| M[Clarification ou LLM de secours]
    M --> K
    L -->|Oui| N[Confirmation examen]

    I --> O[RAG s?curis?]
    O --> P[FAQ administrative]
    O --> Q[Disponibilit?s SQLite]

    N --> R[Gestionnaire conversationnel]
    H --> R
    Q --> R

    R --> S[Collecte et s?lection du cr?neau]
    S --> T[Questionnaire de s?curit?]
    T --> U[Confirmation finale]
    U --> V[R?servation SQLite]

    P --> W[G?n?ration de r?ponse]
    V --> W
    W --> X[Retraduction]
    X --> Y[Text-to-Speech - Piper]

    C -.-> Z[Contr?les de s?curit? et frustration]
    F -.-> Z
    R -.-> Z
    T -.-> Z
    Z --> J
```

Le parcours textuel integre Gemini, la frustration, la reservation transactionnelle et les journaux anonymises. La validation audio reste a effectuer.

---

## 4. Technologies utilis?es

| Technologie | R?le |
|---|---|
| Python 3.11 | D?veloppement principal |
| PyTorch | Inf?rence et composants neuronaux |
| XLM-RoBERTa | Repr?sentations multilingues pour la d?tection de langue |
| MarianMT | Traduction automatique fran?ais-anglais et anglais-fran?ais |
| Scikit-learn | Classification multi-intentions et recherche documentaire |
| TF-IDF | Repr?sentation lexicale des documents et requ?tes |
| RapidFuzz | Recherche floue des examens |
| Joblib | Persistance des classificateurs |
| Faster-Whisper | Transcription vocale |
| Piper TTS | Synth?se vocale |
| SQLite | Agenda et rendez-vous simul?s |
| Streamlit | Interface de consultation de l'agenda |
| Pytest | Tests et validation |
| Git / GitHub | Versionnement et collaboration |

---

## 5. Fonctionnalit?s d?velopp?es

### 5.1 Qualification et classification des intentions

Le syst?me combine un classificateur multi-label et des r?gles de coh?rence administrative.

Les intentions internes couvrent notamment :

- Nouvelle r?servation.
- Annulation.
- Modification de rendez-vous.
- Demande d'information.
- Demande de transfert humain.
- Expressions n?cessitant une escalade de s?curit?.

La distinction entre une demande de disponibilit? et une demande de r?servation est conserv?e.

La qualification cible reste organis?e autour des quatre branches du cahier des charges.

### 5.2 Traitement multilingue

Le pipeline textuel prend en charge :

- Fran?ais.
- Anglais.
- Arabizi tunisien dans un vocabulaire m?tier contr?l?.

La traduction automatique est compl?t?e par un m?canisme de v?rification des informations importantes : modalit?, r?gion anatomique, lat?ralit?, n?gation et pr?f?rences temporelles.

Une restauration temporelle contr?l?e a ?t? d?velopp?e pour certaines omissions de traduction non ambigu?s.

L'Arabizi repose actuellement sur une normalisation sp?cialis?e et non sur un traducteur g?n?raliste.

### 5.3 Identification des examens

Le moteur de matching utilise :

- Catalogue d'examens.
- Gazetteer et synonymes.
- Recherche floue.
- Filtrage par modalit?.
- Gestion de la lat?ralit?.
- D?tection des examens confondables.
- Scores de confiance.
- Clarifications conversationnelles.

L'identification d'un examen ne constitue pas une validation m?dicale de sa pertinence.

### 5.4 RAG s?curis?

Le syst?me de recherche documentaire combine :

- Base FAQ administrative fictive.
- Repr?sentation TF-IDF.
- Recherche lexicale hybride.
- Alias multilingues.
- Contr?les de p?rim?tre.

Les r?ponses sont limit?es aux informations administratives disponibles dans la base documentaire.

Les questions m?dicales et les demandes hors p?rim?tre n?cessitent une orientation humaine.

### 5.5 Orchestration conversationnelle

Le routeur V3 permet notamment :

- Gestion du contexte entre plusieurs tours.
- Confirmation explicite de l'examen.
- Clarification de la lat?ralit?.
- Changement d'examen.
- Interruptions par des questions administratives.
- S?paration de demandes multi-intentions.
- Conservation des t?ches en attente.
- Escalade humaine prioritaire.

Le transfert humain est actuellement signal? par le logiciel.
Il ne correspond pas encore ? un transfert t?l?phonique r?el.

### 5.6 Gestion temporelle et disponibilit?s

Le module temporel reconna?t un ensemble contr?l? d'expressions en fran?ais, anglais et Arabizi.

Exemples :

| Expression | Interpr?tation |
|---|---|
| Tomorrow morning | Demain matin |
| Demain apr?s-midi | Demain, de 12h ? 18h |
| Ghodwa sbe7 | Demain matin |
| Ba3d ghodwa | Apr?s-demain |
| Next week | Semaine prochaine |

La recherche SQLite prend en compte :

- L'identifiant de l'examen.
- La date demand?e.
- La p?riode horaire.
- La disponibilit? du cr?neau.
- L'exclusion des cr?neaux pass?s.
- Le tri chronologique.

La recherche est effectu?e en lecture seule.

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
|   |-- appointment/       # Agenda et r?servation
|   |-- exam_matching/     # Identification des examens
|   |-- ivr/               # Qualification et intentions
|   |-- multilingual/      # Langues et traduction
|   |-- orchestration/     # Gestion conversationnelle
|   |-- rag/               # Recherche documentaire
|   |-- safety/            # Contr?les de s?curit?
|   |-- stt/               # Speech-to-Text
|   |-- tts/               # Text-to-Speech
|
|-- data/
|   |-- annotations/       # Corpus annot?s
|   |-- exams/             # Catalogue et ?valuations
|   |-- faq/               # Base documentaire fictive
|
|-- models/                # Classificateurs locaux
|-- dashboard/             # Interface agenda
|-- scripts/               # Entra?nement, tests et diagnostics
|-- tests/                 # Tests fonctionnels
|-- requirements.txt
|-- requirements-lock.txt
|-- .gitignore
|-- README.md
```

Les environnements virtuels, enregistrements audio, sauvegardes, journaux et bases SQLite locales sont exclus du versionnement.

---

## 7. Installation

### Pr?requis

- Python 3.11.
- Git.
- Connexion Internet pour r?cup?rer les mod?les pr?entra?n?s.
- Microphone et p?riph?rique audio pour les futurs tests vocaux.

### Environnement virtuel sous Windows

Depuis la racine du d?p?t :

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip check
```

Le fichier `requirements-lock.txt` contient un instantan? de l'environnement Windows de d?veloppement.

La reproductibilit? dans un environnement vierge reste ? v?rifier.

### Mod?les

Le projet utilise des mod?les pr?entra?n?s t?l?charg?s lors de l'initialisation des composants concern?s.

Les classificateurs actifs sont :

- `models/xlmr_language_classifier.joblib`
- `models/multi_intent_augmented.joblib`

Leur distribution d?pend de la v?rification de la provenance des donn?es d'entra?nement.

Le mod?le vocal Piper doit ?tre obtenu s?par?ment et plac? dans :

```text
models/tts/fr_FR-siwis-medium.onnx
models/tts/fr_FR-siwis-medium.onnx.json
```

Seuls des fichiers Joblib provenant d'une source de confiance doivent ?tre charg?s.

---

## 8. Initialisation de l'agenda simul?

La base SQLite locale n'est pas distribu?e dans le d?p?t.

Pour initialiser le sch?ma :

```powershell
python -c "from src.appointment.database import initialize_database; initialize_database()"
```

Le script de g?n?ration des cr?neaux futurs est :

```powershell
python -m scripts.seed_future_slots
```

Ce script modifie l'agenda local en ajoutant des cr?neaux simul?s.
Il doit ?tre utilis? uniquement dans un environnement de d?veloppement.

### Dashboard

```powershell
python -m streamlit run dashboard/agenda.py
```

Adresse locale :

```text
http://localhost:8501
```

---

## 9. D?monstration textuelle

Depuis un terminal Python ouvert ? la racine du projet :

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

La confirmation de l'examen ne d?clenche pas automatiquement une r?servation.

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

Le test de recherche dynamique est ?galement disponible :

```powershell
python -m scripts.test_dynamic_availability
```

Cette derni?re suite contient des tests sur une base temporaire et des v?rifications d?pendant des cr?neaux de l'agenda local du 2 d?cembre 2026.
Elle n?cessite donc des fixtures compatibles avec cette date de r?f?rence.

### R?sultats interm?diaires

| Composant | Contr?les r?ussis |
|---|---:|
| Checkpoint orchestration V3 | 231/231 |
| Classification administrative cibl?e et multilingue | 24/24 |
| RAG s?curis? | 134/134 |
| Extraction temporelle | 68/68 |
| Recherche dynamique SQLite | 45/45 |
| Restauration temporelle cibl?e | 20/20 |

Ces r?sultats correspondent ? des campagnes de tests effectu?es pendant le d?veloppement.

Certaines suites se recoupent. Ces chiffres ne repr?sentent ni une pr?cision clinique ni une ?valuation ind?pendante sur des patients r?els.

Les tests audio n?cessitent des mod?les et p?riph?riques sp?cifiques et ne doivent pas ?tre ex?cut?s automatiquement avec l'ensemble des scripts historiques.

---

## 11. Avancement des Work Packages

| WP | Contenu | ?tat |
|---|---|---|
| WP1 | Donn?es simul?es et catalogue | Partiellement valid? |
| WP2 | STT, qualit? audio et TTS | Composants d?velopp?s, validation compl?te report?e |
| WP3 | Qualification et filtrage | Fonctionnel sur les sc?narios textuels test?s |
| WP4 | Identification des examens | Matching d?velopp?, validation compl?te ? poursuivre |
| WP5 | Detection neuronale de frustration | Integree, F1 externe sous la cible |
| WP6 | Agent virtuel et agenda | Parcours textuel teste |
| WP7 | Escalade et journalisation | Tests textuels reussis |

---

## 12. S?curit? et confidentialit?

MedicalCallAgent est un prototype acad?mique.

Principes de conception :

- Aucun diagnostic m?dical.
- Aucune ?valuation clinique de la gravit? ou de la pertinence d'un examen.
- Escalade humaine pour les demandes m?dicales ou hors p?rim?tre.
- Blocage des demandes ambigu?s.
- Confirmation explicite avant toute r?servation.
- Consultation des disponibilit?s en lecture seule.
- Exclusion des donn?es personnelles et enregistrements vocaux du d?p?t.
- Utilisation pr?vue de donn?es fictives ou anonymis?es.

Ces m?canismes ne constituent pas une certification de s?curit? m?dicale.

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

## 14. Cadre acad?mique

Projet d'ing?nierie de troisi?me ann?e.

**Domaine :** Deep Learning, NLP, traitement de la parole et agents conversationnels.

**Sujet :** Prise de rendez-vous en imagerie m?dicale, de l'appel ? la confirmation.

**Statut :** En cours de d?veloppement.

Ce d?p?t documente une d?marche progressive de conception, d'impl?mentation et de validation exp?rimentale.
