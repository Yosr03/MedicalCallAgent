# Projet 3 - Matrice de conformite

Reference: cahier des charges, pages 1, 6 et 7.

| Lot | Realisation | Etat |
|---|---|---|
| WP1 | Catalogue 180 examens, corpus, audios | Implemente |
| WP2 | STT, confiance, TTS FR/EN | Implemente |
| WP3 | IVR quatre branches et RAG | Implemente |
| WP4 | Gazetteer, fuzzy matching, fallback LLM | Implemente |
| WP5 | Lexique et MLP multilingue | Cible F1 partielle |
| WP6 | JSON, agenda, confirmation | Implemente |
| WP7 | Securite et escalade | Implemente |

## Recommandations supplementaires

- XLM-RoBERTa pour la detection de langue.
- Traduction vers anglais et classification.
- FAQ, disponibilites, examens et rendez-vous.
- Retraduction et synthese vocale.
- Transfert humain et priorite a la securite.

## Evaluation

- Top-1: 91.43%, cible 85%.
- F1 FR/EN: 0.8718.
- F1 global: 0.7719, cible 0.80 non atteinte.
- MOS Piper FR: 4.76/5.
- Latence historique moyenne: 3.18 secondes.
- 22/24 tours sous 5 secondes.

Les resultats historiques restent a rapprocher des rapports sources.
