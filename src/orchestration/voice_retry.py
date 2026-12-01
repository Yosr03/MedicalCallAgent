
def listen_with_retry(
    stt,
    tts,
    record_function,
    validator,
    filename_prefix,
    retry_message,
    max_attempts=2,
):
    """
    Enregistre et transcrit la réponse du patient.

    Si la transcription n'est pas exploitable,
    autorise une nouvelle tentative.

    validator(text) doit renvoyer True
    uniquement si la réponse est acceptable.

    Ne confirme aucun examen et ne réserve rien.
    """

    for attempt in range(1, max_attempts + 1):
        print(
            f"\n=== TENTATIVE VOCALE "
            f"{attempt}/{max_attempts} ==="
        )

        audio_path = record_function(
            f"{filename_prefix}_{attempt}.wav"
        )

        if audio_path is None:
            print("Enregistrement audio non disponible.")

        else:
            result = stt.transcribe(
                str(audio_path),
                language="fr",
            )

            text = result["text"].strip()

            print("Texte reconnu :", text)
            print(
                "Temps STT :",
                result["transcription_seconds"],
                "s",
            )

            if text and validator(text):
                return text

            print("Réponse non reconnue ou non valide.")

        if attempt < max_attempts:
            print("Nouvelle tentative demandée.")

            tts.speak(
                retry_message,
                f"data/audio/{filename_prefix}_retry.wav",
            )

    print("\nNombre maximal de tentatives atteint.")
    return None
