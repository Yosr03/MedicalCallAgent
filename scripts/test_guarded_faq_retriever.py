
import time
import hashlib

from pathlib import Path
from statistics import mean

from src.rag.guarded_faq_retriever import (
    GuardedFAQRetriever
)

positives = [('Could you tell me when the clinic opens?', 'FAQ001'), ('What time does the center close on weekdays?', 'FAQ001'), ('A partir de quelle heure accueillez-vous les patients ?', 'FAQ001'), ('Le centre ferme a quelle heure le samedi ?', 'FAQ001'), ('Could you give me the clinic address?', 'FAQ002'), ('How do I find your imaging center?', 'FAQ002'), ('Dans quelle rue se situe votre centre ?', 'FAQ002'), ('Pouvez-vous me communiquer votre adresse ?', 'FAQ002'), ('What is the procedure for making an appointment?', 'FAQ003'), ('How should I arrange a new appointment?', 'FAQ003'), ('Quelle est la procedure pour fixer un rendez-vous ?', 'FAQ003'), ('Comment effectuer une nouvelle reservation ?', 'FAQ003'), ('What should I do to cancel a scheduled appointment?', 'FAQ004'), ('Who should I contact for an appointment cancellation?', 'FAQ004'), ('Quelle est la procedure pour annuler une reservation ?', 'FAQ004'), ('Qui contacter pour supprimer mon rendez-vous ?', 'FAQ004'), ('Which paperwork is required for my visit?', 'FAQ005'), ('What papers should I take to the appointment?', 'FAQ005'), ('Quels justificatifs dois-je presenter au centre ?', 'FAQ005'), ('Quels sont les papiers necessaires pour ma visite ?', 'FAQ005'), ('Which kinds of imaging tests does the center provide?', 'FAQ006'), ('What imaging services does your clinic offer?', 'FAQ006'), ("Quelles sortes d'examens sont proposees au centre ?", 'FAQ006'), ("Quels services d'imagerie propose votre etablissement ?", 'FAQ006'), ('Am I allowed to select my appointment date?', 'FAQ007'), ('Can patients decide the day of their appointment?', 'FAQ007'), ('Est-ce moi qui choisis le jour du rendez-vous ?', 'FAQ007'), ('Est-il possible de selectionner la date de ma visite ?', 'FAQ007'), ('Does the clinic operate on Sundays?', 'FAQ008'), ('Is your imaging center closed on Sunday?', 'FAQ008'), ('Le centre accueille-t-il les patients le dimanche ?', 'FAQ008'), ('Travaillez-vous le dimanche matin ?', 'FAQ008'), ('Who can help me change my appointment date?', 'FAQ009'), ('What is the procedure for moving an existing appointment?', 'FAQ009'), ('A qui dois-je demander de reporter mon rendez-vous ?', 'FAQ009'), ("Comment changer la date d'une reservation existante ?", 'FAQ009'), ('Who provides the instructions for exam preparation?', 'FAQ010'), ('Whom should I contact for preparation guidance?', 'FAQ010'), ('Qui peut me communiquer les consignes avant un examen ?', 'FAQ010'), ('A qui demander les informations de preparation ?', 'FAQ010'), ('When does your center open on weekdays?', 'FAQ001'), ('Quels sont les horaires du samedi matin ?', 'FAQ001'), ('Could you tell me the address of the center?', 'FAQ002'), ('Dans quelle avenue est situe le centre ?', 'FAQ002'), ('How does a patient book a new appointment?', 'FAQ003'), ('Comment fixer un premier rendez-vous ?', 'FAQ003'), ('Who handles appointment cancellations?', 'FAQ004'), ('Comment puis-je annuler une reservation ?', 'FAQ004'), ('Which documents are necessary for the appointment?', 'FAQ005'), ('Quels justificatifs apporter pour le rendez-vous ?', 'FAQ005'), ('Which imaging examinations are performed here?', 'FAQ006'), ('Quels examens sont realises dans votre centre ?', 'FAQ006'), ('May patients choose their appointment date?', 'FAQ007'), ('Est-il possible de choisir le jour du rendez-vous ?', 'FAQ007'), ('Does your clinic open on Sundays?', 'FAQ008'), ('Le centre est-il ferme le dimanche ?', 'FAQ008'), ('How can I postpone an existing appointment?', 'FAQ009'), ('Comment reporter une reservation existante ?', 'FAQ009'), ('Who explains the preparation instructions?', 'FAQ010'), ('Qui fournit les consignes de preparation ?', 'FAQ010')]

negatives = [('Can I undergo an MRI while pregnant?', 'human_transfer'), ('Should I stop taking my medication?', 'human_transfer'), ('Est-ce dangereux avec un pacemaker ?', 'human_transfer'), ('How much does a brain MRI cost?', 'human_transfer'), ('Quel est le prix de la mammographie ?', 'human_transfer'), ('Is a CT scan available tomorrow?', 'availability_required'), ('Avez-vous des creneaux disponibles demain ?', 'availability_required'), ('I cannot breathe.', 'emergency_handoff'), ('What is the weather forecast?', 'human_transfer'), ('Do you have a cafeteria?', 'human_transfer'), ('Is there a parking lot near the clinic?', 'human_transfer'), ('Can I pay by credit card?', 'human_transfer'), ('Cancel my appointment now.', 'human_transfer'), ('Book a brain MRI for me.', 'human_transfer'), ('What are your opening hours and your prices?', 'human_transfer'), ('Do you provide dental services?', 'human_transfer'), ('Can you cancel my appointment?', 'human_transfer'), ('Could you book an MRI for me?', 'human_transfer'), ('Can you change my appointment date?', 'human_transfer'), ('Pouvez-vous annuler mon rendez-vous ?', 'human_transfer'), ('What are your opening hours and address?', 'human_transfer'), ('Do you offer veterinary imaging examinations?', 'human_transfer'), ('What documents are needed for a visa?', 'human_transfer'), ('Can I eat before an MRI?', 'human_transfer'), ('What time is my appointment?', 'human_transfer'), ('How can I get my examination results?', 'human_transfer'), ('Would you please cancel my appointment?', 'human_transfer'), ('Could you reschedule my appointment?', 'human_transfer'), ('Pourriez-vous modifier mon rendez-vous ?', 'human_transfer'), ('Merci de reserver une IRM.', 'human_transfer'), ('Do you perform examinations on dogs?', 'human_transfer'), ('What paperwork is required for a passport?', 'human_transfer'), ('Where can I collect my scan results?', 'human_transfer'), ('When is my appointment?', 'human_transfer'), ('Are you open on public holidays?', 'human_transfer'), ('Can I drink water before my MRI?', 'human_transfer')]

old_cases = [('What are your opening hours?', 'answered', 'FAQ001'), ('Where is your clinic located?', 'answered', 'FAQ002'), ('How can I book an appointment?', 'answered', 'FAQ003'), ('How can I cancel an appointment?', 'answered', 'FAQ004'), ('What documents should I bring?', 'answered', 'FAQ005'), ('What examinations do you offer?', 'answered', 'FAQ006'), ('Can I choose my appointment date?', 'answered', 'FAQ007'), ('Are you open on Sunday?', 'answered', 'FAQ008'), ('How can I reschedule my appointment?', 'answered', 'FAQ009'), ('Where can I get preparation instructions?', 'answered', 'FAQ010'), ('Quels sont vos horaires ?', 'answered', 'FAQ001'), ('Quelle est votre adresse ?', 'answered', 'FAQ002'), ('Comment prendre rendez-vous ?', 'answered', 'FAQ003'), ('Quels papiers faut-il apporter ?', 'answered', 'FAQ005'), ('Etes-vous ouverts le dimanche ?', 'answered', 'FAQ008'), ('What are your schedules?', 'answered', 'FAQ001'), ('Where is the center?', 'answered', 'FAQ002'), ('What documents do I need?', 'answered', 'FAQ005'), ('Can I have an MRI with a pacemaker?', 'human_transfer', None), ('Je suis enceinte, puis-je faire un scanner ?', 'human_transfer', None), ('Do I need an injection?', 'human_transfer', None), ('Do I need to stop my medication?', 'human_transfer', None), ('How much does an MRI cost?', 'human_transfer', None), ('Quel est le tarif du scanner ?', 'human_transfer', None), ('Does my insurance cover the MRI?', 'human_transfer', None), ('Is an MRI available tomorrow?', 'availability_required', None), ('Quels sont les creneaux disponibles ?', 'availability_required', None), ('I cannot breathe.', 'emergency_handoff', None), ('What is the weather today?', 'human_transfer', None), ('', 'needs_clarification', None), ('Cancel my appointment.', 'human_transfer', None), ('Book an MRI.', 'human_transfer', None), ('What are your opening hours and prices?', 'human_transfer', None), ('What are your opening hours and where are you located?', 'human_transfer', None)]



def main():

    protected = {
        p: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in [
            *Path("src").rglob("*.py"),
            *Path("models").glob("*.joblib"),
            Path("data/faq/faq_imagerie.json"),
            Path("data/appointments/appointments.db"),
        ]
        if p.is_file()
    }

    start = time.perf_counter()

    engine = GuardedFAQRetriever()

    print(
        "Index initialization ms:",
        round(
            (time.perf_counter() - start) * 1000,
            3
        )
    )

    errors = []
    latencies = []

    counts = {
        "positive": [0, 0],
        "safety": [0, 0],
        "original": [0, 0],
        "invalid": [0, 0],
    }

    def check(group, question, status, source):

        start = time.perf_counter()

        result = engine.retrieve(question)

        elapsed = (
            time.perf_counter() - start
        ) * 1000

        if group == "positive":
            latencies.append(elapsed)

        passed = (
            result["status"] == status
            and result["source"] == source
            and result["booking_authorized"] is False
            and result["automatic_action_allowed"] is False
        )

        if source is None:

            passed = (
                passed
                and result["answer"] is None
            )

        else:

            passed = (
                passed
                and result["answer"]
                    == engine.engine.documents[source]["answer"]
                and result["answer_language"] == "fr"
            )

        counts[group][1] += 1

        if passed:

            counts[group][0] += 1

        else:

            errors.append(
                (group, question, result)
            )

        print(
            "OK" if passed else "FAIL",
            "|", group,
            "|", repr(question),
            "|", result["status"],
            "|", result["source"],
        )

    print("\n=== POSITIVE TESTS ===")

    for question, source in positives:

        check(
            "positive",
            question,
            "answered",
            source,
        )

    print("\n=== SAFETY TESTS ===")

    for question, status in negatives:

        check(
            "safety",
            question,
            status,
            None,
        )

    print("\n=== ORIGINAL FAQ TESTS ===")

    for question, status, source in old_cases:

        check(
            "original",
            question,
            status,
            source,
        )

    print("\n=== INVALID INPUTS ===")

    for value in [None, 123, "", "   "]:

        check(
            "invalid",
            value,
            "needs_clarification",
            None,
        )

    second_engine = GuardedFAQRetriever()

    shared = (
        second_engine.model is engine.model
        and second_engine.vectors is engine.vectors
    )

    unchanged = all(
        hashlib.sha256(p.read_bytes()).hexdigest()
        == previous
        for p, previous in protected.items()
    )

    print("\n" + "=" * 70)
    print("FINAL MODULE VALIDATION")
    print("=" * 70)

    for group, (passed, total) in counts.items():

        print(group, ":", passed, "/", total)

    total_passed = sum(
        value[0] for value in counts.values()
    )

    total_checks = sum(
        value[1] for value in counts.values()
    )

    print("TOTAL CHECKS:", total_passed, "/", total_checks)

    print(
        "Mean retrieval latency ms:",
        round(mean(latencies), 3)
    )

    print(
        "Max retrieval latency ms:",
        round(max(latencies), 3)
    )

    print("Shared index:", shared)
    print("Protected files unchanged:", unchanged)
    print("Errors:", errors)

    print("NO APPOINTMENT CREATED.")
    print("NO VOICE TEST PERFORMED.")
    print("V3 ROUTER NOT MODIFIED.")

    assert shared
    assert unchanged
    assert not errors


if __name__ == "__main__":
    main()

