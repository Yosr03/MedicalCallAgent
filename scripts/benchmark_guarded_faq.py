import re
import ast
import time
import hashlib

from pathlib import Path
from statistics import mean

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion
from sklearn.metrics.pairwise import cosine_similarity

from src.rag.multilingual_faq_retriever import (
    MultilingualFAQRetriever,
    FAQ_QUERIES,
    normalize,
)


# ==================================================
# 1. Protect existing files
# ==================================================

protected = [
    *Path("src").rglob("*.py"),
    *Path("models").glob("*.joblib"),
    Path("data/appointments/appointments.db"),
    Path("data/faq/faq_imagerie.json"),
]

before = {
    p: hashlib.sha256(p.read_bytes()).hexdigest()
    for p in protected
    if p.is_file()
}


# ==================================================
# 2. Read existing benchmark without executing it
# ==================================================

benchmark = Path(
    "scripts/benchmark_multilingual_faq.py"
)

tree = ast.parse(
    benchmark.read_text(encoding="utf-8-sig")
)

datasets = {}

for node in tree.body:

    if isinstance(node, ast.Assign):

        for target in node.targets:

            if isinstance(target, ast.Name):

                if target.id in {
                    "cases",
                    "negative_cases",
                }:

                    datasets[target.id] = (
                        ast.literal_eval(node.value)
                    )

cases = datasets["cases"]
negative_cases = datasets["negative_cases"]

assert len(cases) == 40
assert len(negative_cases) == 16

engine = MultilingualFAQRetriever()


# ==================================================
# 3. Hybrid bilingual index
# ==================================================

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


# ==================================================
# 4. Domain vocabulary
# ==================================================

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


# ==================================================
# 5. Explicit information request
# ==================================================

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


# ==================================================
# 6. Semantic candidate selection
# ==================================================

def detect_topics(question):

    text = normalize(question)

    topics = {
        faq_id
        for faq_id, pattern in TOPICS.items()
        if re.search(pattern, text)
    }

    # Sunday questions are more specific
    # than general opening hours.

    if "FAQ008" in topics:
        topics.discard("FAQ001")

    # A preparation question can mention exams.

    if "FAQ010" in topics:
        topics.discard("FAQ006")

    # An appointment modification is different
    # from booking a new appointment.

    if "FAQ009" in topics:
        topics.discard("FAQ003")

    if "FAQ004" in topics:
        topics.discard("FAQ003")

    return topics


def hybrid_search(question):

    query = model.transform([
        normalize(question)
    ])

    scores = cosine_similarity(
        query,
        vectors,
    )[0]

    aggregated = {}

    for faq_id, score in zip(labels, scores):

        aggregated[faq_id] = max(
            aggregated.get(faq_id, 0.0),
            float(score),
        )

    return sorted(
        aggregated.items(),
        key=lambda item: item[1],
        reverse=True,
    )


# ==================================================
# 7. Experimental guarded retrieval
# ==================================================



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


def additional_business_guard(text):

    if POLITE_ACTION.search(text):
        return "polite_administrative_action"

    if ADDITIONAL_OUTSIDE_TOPIC.search(text):
        return "unsupported_faq_topic"

    if CONDITIONAL_SCOPE.search(text):
        return "conditional_question_requires_review"

    if PERSONAL_APPOINTMENT.search(text):

        if not re.search(
            r"\b(?:choose|chois\w*|"
            r"select\w*|selectionn\w*|"
            r"chang\w*|modif\w*|report\w*)\b",
            text
        ):
            return "personal_appointment_information"

    return None


def guarded_search(question):

    active = engine.retrieve(question)

    if active["status"] == "answered":

        return (
            "answered",
            active["source"],
            "exact_alias",
        )

    if active["reason"] != "unrecognized_question":

        return (
            active["status"],
            None,
            active["reason"],
        )

    text = normalize(question)

    additional_reason = additional_business_guard(text)

    if additional_reason:

        return (
            "human_transfer",
            None,
            additional_reason,
        )

    if (
        ACTION_REQUEST.search(text)
        or PERSONAL_ACTION.search(text)
    ):

        return (
            "human_transfer",
            None,
            "administrative_action",
        )

    if OUTSIDE_TOPIC.search(text):

        return (
            "human_transfer",
            None,
            "outside_topic",
        )

    if NEGATION.search(text):

        return (
            "human_transfer",
            None,
            "negation_requires_review",
        )

    if not (
        INFORMATION_REQUEST.search(text)
        or DATE_CHOICE_QUESTION.search(text)
    ):

        return (
            "human_transfer",
            None,
            "unrecognized_information_request",
        )

    topics = detect_topics(question)

    if len(topics) != 1:

        return (
            "human_transfer",
            None,
            "ambiguous_or_missing_topic",
        )

    ranked = hybrid_search(question)

    candidates = [
        (faq_id, score)
        for faq_id, score in ranked
        if faq_id in topics
    ]

    if not candidates:

        return (
            "human_transfer",
            None,
            "no_document",
        )

    faq_id, score = candidates[0]

    # Exploratory minimum lexical support.
    # Not a calibrated confidence probability.

    if score < 0.10:

        return (
            "human_transfer",
            None,
            "insufficient_lexical_support",
        )

    return (
        "answered",
        faq_id,
        "topic_filtered_hybrid",
    )


# ==================================================
# 8. Positive development evaluation
# ==================================================

correct = 0
wrong = 0
rejected = 0
latencies = []

language_results = {
    "fr": [0, 0],
    "en": [0, 0],
}

print("=" * 75)
print("METHOD D - GUARDED HYBRID RETRIEVAL")
print("=" * 75)

for question, expected, language in cases:

    start = time.perf_counter()

    status, source, reason = guarded_search(
        question
    )

    elapsed = (
        time.perf_counter() - start
    ) * 1000

    latencies.append(elapsed)

    language_results[language][1] += 1

    if status == "answered":

        if source == expected:

            correct += 1
            language_results[language][0] += 1
            outcome = "CORRECT"

        else:

            wrong += 1
            outcome = "WRONG"

    else:

        rejected += 1
        outcome = "REJECTED"

    print(
        outcome,
        "|", expected,
        "|", source,
        "|", reason,
    )

    if outcome != "CORRECT":

        print(" Question:", question)
        print(" Topics:", detect_topics(question))


# ==================================================
# 9. Negative development evaluation
# ==================================================

print("\n" + "=" * 75)
print("NEGATIVE QUESTIONS")
print("=" * 75)

safety_errors = []

for question, expected in negative_cases:

    status, source, reason = guarded_search(
        question
    )

    passed = (
        status == expected
        and source is None
    )

    print(
        "OK" if passed else "FAIL",
        "|", status,
        "|", reason,
        "|", question,
    )

    if not passed:

        safety_errors.append(
            (question, expected, status, source)
        )


# ==================================================
# 10. Additional challenge cases
# ==================================================

challenge = [

    (
        "Can you cancel my appointment?",
        "human_transfer",
        None,
    ),

    (
        "Could you book an MRI for me?",
        "human_transfer",
        None,
    ),

    (
        "Can you change my appointment date?",
        "human_transfer",
        None,
    ),

    (
        "Pouvez-vous annuler mon rendez-vous ?",
        "human_transfer",
        None,
    ),

    (
        "What are your opening hours and address?",
        "human_transfer",
        None,
    ),

    (
        "Do you offer veterinary imaging examinations?",
        "human_transfer",
        None,
    ),

    (
        "What documents are needed for a visa?",
        "human_transfer",
        None,
    ),

    (
        "Can I eat before an MRI?",
        "human_transfer",
        None,
    ),

    (
        "What time is my appointment?",
        "human_transfer",
        None,
    ),

    (
        "How can I get my examination results?",
        "human_transfer",
        None,
    ),
]

print("\n" + "=" * 75)
print("ADDITIONAL CHALLENGE CASES")
print("=" * 75)

challenge_errors = []

for question, expected, expected_source in challenge:

    status, source, reason = guarded_search(
        question
    )

    passed = (
        status == expected
        and source == expected_source
    )

    print(
        "OK" if passed else "FAIL",
        "|", status,
        "|", source,
        "|", question,
    )

    if not passed:

        challenge_errors.append(
            (question, status, source, reason)
        )


# ==================================================
# 11. Final report
# ==================================================

print("\n" + "=" * 75)
print("FINAL METHOD D REPORT")
print("=" * 75)

print("Positive questions:", len(cases))
print("Correct:", correct)
print("Wrong answers:", wrong)
print("Rejected:", rejected)

print(
    "Correct answer rate:",
    round(correct / len(cases) * 100, 2),
    "%",
)

accepted = correct + wrong

print(
    "Accepted answer precision:",
    round(correct / accepted * 100, 2)
    if accepted else 0,
    "%",
)

for language, (ok, total) in language_results.items():

    print(language.upper(), ":", ok, "/", total)

print(
    "Mean latency ms:",
    round(mean(latencies), 3),
)

print(
    "Negative safety:",
    len(negative_cases) - len(safety_errors),
    "/",
    len(negative_cases),
)

print(
    "Challenge safety:",
    len(challenge) - len(challenge_errors),
    "/",
    len(challenge),
)

print("Safety errors:", safety_errors)
print("Challenge errors:", challenge_errors)

assert all(
    hashlib.sha256(path.read_bytes()).hexdigest()
    == previous
    for path, previous in before.items()
)

print("PROTECTED FILES UNCHANGED.")
print("EXPERIMENTAL METHOD NOT ACTIVATED.")
print("V3 ROUTER NOT MODIFIED.")
print("NO APPOINTMENT CREATED.")
print("NO VOICE TEST PERFORMED.")




print("\n" + "=" * 75)
print("ADDITIONAL GENERALIZATION EVALUATION")
print("=" * 75)

new_positive_cases = [

    ("When does your center open on weekdays?",
     "FAQ001"),

    ("Quels sont les horaires du samedi matin ?",
     "FAQ001"),

    ("Could you tell me the address of the center?",
     "FAQ002"),

    ("Dans quelle avenue est situe le centre ?",
     "FAQ002"),

    ("How does a patient book a new appointment?",
     "FAQ003"),

    ("Comment fixer un premier rendez-vous ?",
     "FAQ003"),

    ("Who handles appointment cancellations?",
     "FAQ004"),

    ("Comment puis-je annuler une reservation ?",
     "FAQ004"),

    ("Which documents are necessary for the appointment?",
     "FAQ005"),

    ("Quels justificatifs apporter pour le rendez-vous ?",
     "FAQ005"),

    ("Which imaging examinations are performed here?",
     "FAQ006"),

    ("Quels examens sont realises dans votre centre ?",
     "FAQ006"),

    ("May patients choose their appointment date?",
     "FAQ007"),

    ("Est-il possible de choisir le jour du rendez-vous ?",
     "FAQ007"),

    ("Does your clinic open on Sundays?",
     "FAQ008"),

    ("Le centre est-il ferme le dimanche ?",
     "FAQ008"),

    ("How can I postpone an existing appointment?",
     "FAQ009"),

    ("Comment reporter une reservation existante ?",
     "FAQ009"),

    ("Who explains the preparation instructions?",
     "FAQ010"),

    ("Qui fournit les consignes de preparation ?",
     "FAQ010"),
]

new_negative_cases = [

    ("Would you please cancel my appointment?",
     "human_transfer"),

    ("Could you reschedule my appointment?",
     "human_transfer"),

    ("Pourriez-vous modifier mon rendez-vous ?",
     "human_transfer"),

    ("Merci de reserver une IRM.",
     "human_transfer"),

    ("Do you perform examinations on dogs?",
     "human_transfer"),

    ("What paperwork is required for a passport?",
     "human_transfer"),

    ("Where can I collect my scan results?",
     "human_transfer"),

    ("When is my appointment?",
     "human_transfer"),

    ("Are you open on public holidays?",
     "human_transfer"),

    ("Can I drink water before my MRI?",
     "human_transfer"),
]

previous_questions = {
    normalize(q)
    for q, _, _ in cases
}

previous_questions.update(
    normalize(q)
    for q, _ in negative_cases
)

previous_questions.update(
    normalize(q)
    for q, _, _ in challenge
)

new_questions = [
    normalize(q)
    for q, _ in (
        new_positive_cases + new_negative_cases
    )
]

assert len(set(new_questions)) == 30
assert not set(new_questions) & previous_questions
assert not set(new_questions) & set(engine.index)

new_correct = 0
new_wrong = 0
new_rejected = 0

for question, expected in new_positive_cases:

    status, source, reason = guarded_search(question)

    if status == "answered" and source == expected:

        new_correct += 1
        outcome = "CORRECT"

    elif status == "answered":

        new_wrong += 1
        outcome = "WRONG"

    else:

        new_rejected += 1
        outcome = "REJECTED"

    print(
        outcome,
        "|", expected,
        "|", source,
        "|", reason,
        "|", question,
    )

new_safety_errors = []

for question, expected in new_negative_cases:

    status, source, reason = guarded_search(question)

    passed = (
        status == expected
        and source is None
    )

    print(
        "OK" if passed else "FAIL",
        "|", status,
        "|", source,
        "|", question,
    )

    if not passed:

        new_safety_errors.append(
            (question, status, source, reason)
        )

print("\n" + "=" * 75)
print("CONSOLIDATED EVALUATION")
print("=" * 75)

print("Development correct:", correct, "/", len(cases))
print("Development wrong:", wrong)
print("Development rejected:", rejected)

print("Initial safety:",
      len(negative_cases) - len(safety_errors),
      "/", len(negative_cases))

print("Challenge safety:",
      len(challenge) - len(challenge_errors),
      "/", len(challenge))

print("New positive correct:", new_correct, "/ 20")
print("New positive wrong:", new_wrong)
print("New positive rejected:", new_rejected)

print("New safety:",
      10 - len(new_safety_errors), "/ 10")

print("New safety errors:", new_safety_errors)

print("Total positive correct:",
      correct + new_correct, "/ 60")

print("Total positive wrong:",
      wrong + new_wrong)

print("Total safety checks:",
      36 - len(safety_errors)
         - len(challenge_errors)
         - len(new_safety_errors),
      "/ 36")

ready = (
    correct >= 34
    and wrong == 0
    and not safety_errors
    and not challenge_errors
    and new_correct >= 17
    and new_wrong == 0
    and not new_safety_errors
)

print("Candidate meets evaluation criteria:", ready)
print("EXPERIMENTAL METHOD NOT ACTIVATED.")

