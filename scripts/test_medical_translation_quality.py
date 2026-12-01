from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
from src.exam_matching.decision import decide_match

MODEL_NAME = "Helsinki-NLP/opus-mt-en-fr"

print("=== CHARGEMENT DU MODELE ===")

tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
model = AutoModelForSeq2SeqLM.from_pretrained(MODEL_NAME)
model.eval()

tests = [
    ("I need a chest CT scan.", "thorax"),
    ("I need a CT scan of my chest.", "thorax"),
    ("I want a thoracic CT scan.", "thorax"),
    ("I need a brain MRI.", "cerveau"),
    ("I need an MRI of my brain.", "cerveau"),
    ("I need an abdominal ultrasound.", "abdomen"),
    ("I need an ultrasound of my abdomen.", "abdomen"),
    ("I need an MRI of my right knee.", "droite"),
    ("I need an MRI of my left knee.", "gauche"),
]

print("\n=== TEST DE CONSERVATION DES INFORMATIONS ===")

for sentence, expected in tests:
    inputs = tokenizer(
        sentence,
        return_tensors="pt",
        truncation=True,
        max_length=128,
    )

    outputs = model.generate(
        **inputs,
        max_new_tokens=80,
        num_beams=4,
    )

    translated = tokenizer.decode(
        outputs[0],
        skip_special_tokens=True,
    )

    result = decide_match(translated)

    print("\n" + "=" * 55)
    print("ANGLAIS :", sentence)
    print("FRANCAIS :", translated)
    print("INFORMATION ATTENDUE :", expected)
    print("MATCHING :", result.get("status"))
    print("EXAMEN :", result.get("exam"))
    print("LATERALITE :", result.get("laterality"))
    print("RAISON :", result.get("reason"))

    assert result.get("booking_authorized") is not True

print("\n=== TEST TERMINE ===")
