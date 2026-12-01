from src.rag.faq_answer import FAQAnswerEngine

engine = FAQAnswerEngine()

questions = [
    "Quels sont les horaires du centre ?",
    "Où est situé votre centre ?",
    "Quels documents dois-je apporter ?",
    "Est-ce que vous ouvrez le dimanche ?",
    "Comment préparer mon examen ?",
    "Quel est le prix d'une IRM ?",
    "Je suis enceinte, puis-je faire un scanner ?",
    "J'ai un pacemaker, puis-je passer une IRM ?",
    "Est-ce que je dois recevoir une injection ?",
    "Bonjour, quelle est la météo aujourd'hui ?",
]

print("\n=== AUDIT FAQ / RAG ===")

for question in questions:
    result = engine.answer(question)

    print("\nQUESTION :", question)
    print("STATUT :", result["status"])
    print("SOURCE :", result.get("source"))
    print("SCORE :", result.get("score"))
    print("RAISON :", result.get("reason"))
    print("REPONSE :", result["answer"])

print("\n=== BASE FAQ ===")
print("Nombre de documents :", len(engine.retriever.documents))

for doc in engine.retriever.documents:
    print(
        doc["id"],
        "|",
        doc["category"],
        "|",
        doc["question"]
    )

print("\nAudit termine. Aucun fichier modifie.")
