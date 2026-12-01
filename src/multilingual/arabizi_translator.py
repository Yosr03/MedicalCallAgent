import csv
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class ArabiziTranslator:
    """Baseline de traduction par recherche de phrases similaires."""

    def __init__(
        self,
        dataset_path="data/annotations/arabizi_english_pairs_pilot.csv",
        threshold=0.75
    ):
        with open(
            dataset_path,
            encoding="utf-8-sig",
            newline=""
        ) as file:
            rows = list(csv.DictReader(file))

        self.sources = [row["arabizi"] for row in rows]
        self.targets = [row["english"] for row in rows]
        self.threshold = threshold

        self.vectorizer = TfidfVectorizer(
            analyzer="char",
            ngram_range=(2, 5),
            lowercase=True
        )

        self.matrix = self.vectorizer.fit_transform(
            self.sources
        )

    def translate(self, text):
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Le texte ne doit pas etre vide.")

        vector = self.vectorizer.transform([text])

        similarities = cosine_similarity(
            vector,
            self.matrix
        )[0]

        best_index = similarities.argmax()
        score = float(similarities[best_index])

        if score < self.threshold:
            return {
                "original": text,
                "translated": None,
                "status": "needs_review",
                "similarity": round(score, 4)
            }

        return {
            "original": text,
            "translated": self.targets[best_index],
            "matched_example": self.sources[best_index],
            "status": "candidate_only",
            "similarity": round(score, 4)
        }


if __name__ == "__main__":
    translator = ArabiziTranslator()

    examples = [
        "Nheb naamel IRM lel rokba.",
        "Nheb nekhou rendez-vous lel scanner.",
        "Mazelt ma jetnich confirmation.",
        "3andi wji3a 9wiya fi sadri.",
        "Nheb naamel scanner lel mokh.",
        "Ma nhebch nfassakh el rendez-vous."
    ]

    print("=== TEST TRADUCTION ARABIZI ===")

    for sentence in examples:
        result = translator.translate(sentence)

        print("\nPhrase :", sentence)
        print("Statut :", result["status"])
        print("Traduction candidate :", result["translated"])
        print("Similarite :", result["similarity"])

        if "matched_example" in result:
            print("Exemple retrouve :", result["matched_example"])
