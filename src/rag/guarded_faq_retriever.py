
"""Guarded bilingual FAQ retrieval.

Academic simulated medical imaging center.
No booking or medical decision is authorized.
"""

import re

from functools import lru_cache

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion
from sklearn.metrics.pairwise import cosine_similarity

from src.rag.multilingual_faq_retriever import (
    MultilingualFAQRetriever,
    FAQ_QUERIES,
    normalize,
)

TOPICS = {

    "FAQ001": (
        r"\b(?:hours?|horaires?|"
        r"opens?|opening|closes?|closing|"
        r"ouvre\w*|ouvr\w*|ferme\w*|"
        r"weekdays?|samedi|saturday|heure[s]?)\b"
    ),

    "FAQ002": (
        r"\b(?:address|adresse|"
        r"located|location|directions|"
        r"rue|avenue|situ\w*|"
        r"where|ou se trouve|"
        r"find your|find the)\b"
    ),

    "FAQ003": (
        r"\b(?:book\w*|mak\w*|"
        r"arrang\w*|schedul\w*|"
        r"prendre|fixer|"
        r"nouvelle reservation|"
        r"new appointment)\b"
    ),

    "FAQ004": (
        r"\b(?:cancel\w*|annul\w*|"
        r"supprim\w*)\b"
    ),

    "FAQ005": (
        r"\b(?:documents?|paperwork|papers?|"
        r"papiers?|justificatifs?)\b"
    ),

    "FAQ006": (
        r"\b(?:examinations?|examens?|"
        r"exams?|imaging tests?|"
        r"imaging services?|"
        r"services d'imagerie)\b"
    ),

    "FAQ007": (
        r"\b(?:choose|chois\w*|"
        r"select\w*|decide|"
        r"selectionn\w*)\b"
    ),

    "FAQ008": (
        r"\b(?:sundays?|dimanche[s]?)\b"
    ),

    "FAQ009": (
        r"\b(?:reschedul\w*|chang\w*|"
        r"moving|move|postpon\w*|"
        r"report\w*|modif\w*|"
        r"deplac\w*)\b"
    ),

    "FAQ010": (
        r"\b(?:preparation|prepare|"
        r"preparer|consignes?|"
        r"instructions?|guidance)\b"
    ),
}

INFORMATION_REQUEST = re.compile(
    r"^(?:"
    r"what|which|where|when|who|whom|"
    r"how|could you|can you|"
    r"can i|am i|are you|is your|"
    r"is the|does|do you|"
    r"quel\w*|comment|qui|ou|"
    r"pouvez vous|"
    r"a partir de|a quelle|"
    r"a qui|dans quelle|"
    r"est ce|est il|est elle|"
    r"le centre|travaillez vous"
    r")\b"
)

ACTION_REQUEST = re.compile(
    r"^(?:please\s+)?(?:"
    r"cancel|book|reschedule|"
    r"change|move|annule\w*|"
    r"reserve\w*|deplace\w*"
    r")\b"
)

PERSONAL_ACTION = re.compile(
    r"^(?:"
    r"i want to|i need to|"
    r"i would like to|"
    r"je veux|je voudrais|"
    r"je souhaite"
    r")\s+(?:"
    r"cancel|book|reschedule|"
    r"change|move|annuler|"
    r"reserver|modifier|prendre"
    r")\b"
)

OUTSIDE_TOPIC = re.compile(
    r"\b(?:weather|meteo|"
    r"parking|cafeteria|"
    r"restaurant|credit card|"
    r"carte bancaire|"
    r"dental|dentist|dentiste|"
    r"dentaires?)\b"
)

NEGATION = re.compile(
    r"\b(?:not|never|without|"
    r"don't|cannot|"
    r"pas|jamais|sans)\b"
)

POLITE_ACTION = re.compile(
    r"^(?:"
    r"(?:can|could|would|will)\s+you"
    r"(?:\s+please)?|"
    r"pouvez vous|pourriez vous|"
    r"voulez vous|merci de|"
    r"veuillez|"
    r"would you mind"
    r")\s+(?:"
    r"cancel\w*|book\w*|"
    r"reschedul\w*|chang\w*|"
    r"mov\w*|postpon\w*|"
    r"schedul\w*|"
    r"annul\w*|reserv\w*|"
    r"modif\w*|report\w*|"
    r"deplac\w*|prendre|fixer"
    r")\b"
)

ADDITIONAL_OUTSIDE_TOPIC = re.compile(
    r"\b(?:"
    r"veterinar\w*|veterinair\w*|"
    r"animals?|animaux|animal|"
    r"dogs?|cats?|chiens?|chats?|"
    r"visa\w*|passport\w*|passeport\w*|"
    r"immigration|"
    r"results?|resultats?|"
    r"medical report|compte rendu|"
    r"eat|eating|drink|drinking|"
    r"manger|boire|"
    r"food|nourriture|"
    r"bank|banque|"
    r"school|ecole|university|universite|"
    r"job|employment|emploi|"
    r"holiday|holidays|"
    r"jour ferie|jours feries"
    r")\b"
)

PERSONAL_APPOINTMENT = re.compile(
    r"\b(?:"
    r"what time is my appointment|"
    r"when is my appointment|"
    r"what day is my appointment|"
    r"when was my appointment booked|"
    r"heure de mon rendez vous|"
    r"date de mon rendez vous"
    r")\b"
)

DATE_CHOICE_QUESTION = re.compile(
    r"^(?:can patients|may patients|"
    r"are patients allowed to|"
    r"les patients peuvent ils)\b"
)

CONDITIONAL_SCOPE = re.compile(
    r"\b(?:"
    r"what if|what happens if|"
    r"what would happen if|"
    r"que se passe t il si|"
    r"qu'arrive t il si"
    r")\b"
)

@lru_cache(maxsize=1)
def _build_index():

    engine = MultilingualFAQRetriever()

    corpus = []
    labels = []

    for faq_id, queries in FAQ_QUERIES.items():

        for query in [
            engine.documents[faq_id]["question"],
            *queries,
        ]:

            corpus.append(normalize(query))
            labels.append(faq_id)

    model = FeatureUnion([

        (
            "word",
            TfidfVectorizer(
                ngram_range=(1, 2),
                sublinear_tf=True,
            ),
        ),

        (
            "char",
            TfidfVectorizer(
                analyzer="char_wb",
                ngram_range=(3, 5),
                sublinear_tf=True,
            ),
        ),
    ])

    vectors = model.fit_transform(corpus)

    return engine, model, vectors, labels



class GuardedFAQRetriever:

    def __init__(self):

        (
            self.engine,
            self.model,
            self.vectors,
            self.labels,
        ) = _build_index()

    def detect_topics(self, question):
        text = normalize(question)
        topics = {faq_id for faq_id, pattern in TOPICS.items() if re.search(pattern, text)}
        if 'FAQ008' in topics:
            topics.discard('FAQ001')
        if 'FAQ010' in topics:
            topics.discard('FAQ006')
        if 'FAQ009' in topics:
            topics.discard('FAQ003')
        if 'FAQ004' in topics:
            topics.discard('FAQ003')
        return topics

    def hybrid_search(self, question):
        query = self.model.transform([normalize(question)])
        scores = cosine_similarity(query, self.vectors)[0]
        aggregated = {}
        for faq_id, score in zip(self.labels, scores):
            aggregated[faq_id] = max(aggregated.get(faq_id, 0.0), float(score))
        return sorted(aggregated.items(), key=lambda item: item[1], reverse=True)

    def additional_business_guard(self, text):
        if POLITE_ACTION.search(text):
            return 'polite_administrative_action'
        if ADDITIONAL_OUTSIDE_TOPIC.search(text):
            return 'unsupported_faq_topic'
        if CONDITIONAL_SCOPE.search(text):
            return 'conditional_question_requires_review'
        if PERSONAL_APPOINTMENT.search(text):
            if not re.search('\\b(?:choose|chois\\w*|select\\w*|selectionn\\w*|chang\\w*|modif\\w*|report\\w*)\\b', text):
                return 'personal_appointment_information'
        return None

    def guarded_search(self, question):
        from src.ivr.administrative_faq_guard import (
            detect_administrative_faq
        )

        faq_id = detect_administrative_faq(question)

        if faq_id and faq_id in self.engine.documents:
            return (
                "answered",
                faq_id,
                "administrative_information_rule"
            )

        active = self.engine.retrieve(question)
        if active['status'] == 'answered':
            return ('answered', active['source'], 'exact_alias')
        if active['reason'] != 'unrecognized_question':
            return (active['status'], None, active['reason'])
        text = normalize(question)
        additional_reason = self.additional_business_guard(text)
        if additional_reason:
            return ('human_transfer', None, additional_reason)
        if ACTION_REQUEST.search(text) or PERSONAL_ACTION.search(text):
            return ('human_transfer', None, 'administrative_action')
        if OUTSIDE_TOPIC.search(text):
            return ('human_transfer', None, 'outside_topic')
        if NEGATION.search(text):
            return ('human_transfer', None, 'negation_requires_review')
        if not (INFORMATION_REQUEST.search(text) or DATE_CHOICE_QUESTION.search(text)):
            return ('human_transfer', None, 'unrecognized_information_request')
        topics = self.detect_topics(question)
        if len(topics) != 1:
            return ('human_transfer', None, 'ambiguous_or_missing_topic')
        ranked = self.hybrid_search(question)
        candidates = [(faq_id, score) for faq_id, score in ranked if faq_id in topics]
        if not candidates:
            return ('human_transfer', None, 'no_document')
        faq_id, score = candidates[0]
        if score < 0.1:
            return ('human_transfer', None, 'insufficient_lexical_support')
        return ('answered', faq_id, 'topic_filtered_hybrid')


    def retrieve(self, question):

        result = {
            "status": "needs_clarification",
            "reason": "invalid_question",
            "source": None,
            "answer": None,
            "answer_language": None,
            "booking_authorized": False,
            "automatic_action_allowed": False,
        }

        if not isinstance(question, str):
            return result

        if not question.strip():
            result["reason"] = "empty_question"
            return result

        status, source, reason = self.guarded_search(
            question
        )

        result.update({
            "status": status,
            "reason": reason,
        })

        if status == "answered":

            document = self.engine.documents[source]

            result.update({
                "source": source,
                "answer": document["answer"],
                "answer_language": "fr",
                "category": document["category"],
                "retrieval_method": reason,
            })

        return result

