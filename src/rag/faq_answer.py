
import re
import unicodedata

from src.rag.faq_retriever import FAQRetriever


def normalize_text(text):
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(
        char for char in text
        if not unicodedata.combining(char)
    )
    return re.sub(r"\s+", " ", text).strip()


class FAQAnswerEngine:
    def __init__(self):
        self.retriever = FAQRetriever()

    def human_transfer(self, reason, score=0.0):
        return {
            "status": "human_transfer",
            "answer": (
                "Je ne dispose pas d'une information "
                "suffisamment fiable pour vous répondre. "
                "Je vais vous orienter vers le secrétariat."
            ),
            "source": None,
            "score": score,
            "reason": reason
        }

    def answer(self, question):
        text = normalize_text(question)

        if not text:
            return self.human_transfer("empty_question")

        # 1. Questions médicales personnalisées :
        # transfert obligatoire vers le personnel.
        medical_patterns = [
            r"\bpacemaker\b",
            r"\binjection\w*\b",
            r"\binject\w*\b",
            r"\bproduit de contraste\b",
            r"\bstimulateur cardiaque\b",
            r"\benceinte\b",
            r"\bgrossesse\b",
            r"\ballergi\w*\b",
            r"\bcontre.indication\b",
            r"\bdangereu\w*\b",
            r"\brisque\w*\b",
            r"\bje peux faire\b",
            r"\bje dois faire\b",
        ]

        if any(re.search(p, text) for p in medical_patterns):
            return self.human_transfer("medical_question")

        # 2. Informations administratives absentes
        unsupported_patterns = [
            r"\bprix\b",
            r"\btarif\w*\b",
            r"\bcout\w*\b",
            r"\bcombien ca coute\b",
            r"\bcombien dois.je payer\b",
            r"\brembours\w*\b",
            r"\bprise en charge\b",
        ]

        if any(re.search(p, text) for p in unsupported_patterns):
            return self.human_transfer("unsupported_information")

        # 3. Questions sur les horaires :
        # retrouver la FAQ correspondante sans dépendre
        # uniquement de la similarité TF-IDF.
        sunday_patterns = [
            r"\bdimanche\b",
        ]

        if any(re.search(p, text) for p in sunday_patterns):
            return self.answer_from_faq(
                "FAQ008",
                "horaires_rule"
            )

        hours_patterns = [
            r"\bhoraire\w*\b",
            r"\bouvr\w*\b",
            r"\bouvert\w*\b",
            r"\bferm\w*\b",
            r"\bheure\w*\b",
            r"\bsamedi\b",
            r"\boreilles du centre\b",
        ]

        if any(re.search(p, text) for p in hours_patterns):
            return self.answer_from_faq(
                "FAQ001",
                "horaires_rule"
            )

        # 4. Recherche FAQ par TF-IDF
        results = self.retriever.search(question, top_k=2)

        if not results:
            return self.human_transfer("no_document")

        best = results[0]
        second_score = (
            results[1]["score"]
            if len(results) > 1
            else 0.0
        )

        # Seuils provisoires à calibrer
        if best["score"] < 0.12:
            return self.human_transfer(
                "low_similarity",
                best["score"]
            )

        if (
            best["score"] < 0.20
            and best["score"] - second_score < 0.05
        ):
            return self.human_transfer(
                "ambiguous_retrieval",
                best["score"]
            )

        return {
            "status": "answered",
            "answer": best["answer"],
            "source": best["id"],
            "score": best["score"],
            "reason": "faq_match"
        }

    def answer_from_faq(self, faq_id, reason):
        """
        Récupère une réponse depuis les données FAQ.
        Ne crée pas de réponse médicale ou administrative.
        """
        for document in self.retriever.documents:
            if document["id"] == faq_id:
                return {
                    "status": "answered",
                    "answer": document["answer"],
                    "source": document["id"],
                    "score": 1.0,
                    "reason": reason
                }

        return self.human_transfer("faq_not_found")
