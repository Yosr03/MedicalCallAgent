
import json
import unicodedata
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


PROJECT_ROOT = Path(__file__).resolve().parents[2]
FAQ_PATH = PROJECT_ROOT / "data" / "faq" / "faq_imagerie.json"


def normalize_text(text):
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(
        char for char in text
        if not unicodedata.combining(char)
    )


class FAQRetriever:
    def __init__(self, faq_path=FAQ_PATH):
        with open(faq_path, "r", encoding="utf-8") as file:
            self.documents = json.load(file)

        if not self.documents:
            raise ValueError("La FAQ est vide.")

        self.vectorizer = TfidfVectorizer(
            preprocessor=normalize_text,
            ngram_range=(1, 2),
            sublinear_tf=True
        )

        self.corpus = [
            doc["question"] + " " + doc["answer"]
            for doc in self.documents
        ]

        self.document_vectors = self.vectorizer.fit_transform(
            self.corpus
        )

    def search(self, question, top_k=3):
        if not question.strip():
            return []

        question_vector = self.vectorizer.transform(
            [question]
        )

        similarities = cosine_similarity(
            question_vector,
            self.document_vectors
        )[0]

        ranked_indices = similarities.argsort()[::-1]

        results = []

        for index in ranked_indices[:top_k]:
            score = float(similarities[index])

            if score <= 0:
                continue

            doc = self.documents[index]

            results.append({
                "id": doc["id"],
                "question": doc["question"],
                "answer": doc["answer"],
                "category": doc["category"],
                "score": round(score, 4)
            })

        return results
