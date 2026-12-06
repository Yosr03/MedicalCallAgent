import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import streamlit as st

from src.orchestration.voice_conversation import VoiceConversation

st.set_page_config(
    page_title="MedicalCallAgent",
    page_icon="M",
    layout="wide"
)

st.markdown("""
<style>
.block-container {
    max-width: 1250px;
    padding-top: 2rem;
}
[data-testid="stMetric"] {
    border: 1px solid #dce4e8;
    border-radius: 10px;
    padding: 15px;
}
</style>
""", unsafe_allow_html=True)

st.title("MedicalCallAgent")
st.caption(
    "Centre d'imagerie medicale | "
    "Assistant conversationnel intelligent"
)

st.info(
    "Prototype academique : utiliser uniquement "
    "des donnees et des patients fictifs."
)

if "voice_agent" not in st.session_state:
    st.session_state.voice_agent = None
    st.session_state.history = []
    st.session_state.last_result = {}
    st.session_state.active = False
    st.session_state.turn = 0
    st.session_state.call_language = "fr"

with st.sidebar:

    st.header("Configuration")

    language = st.selectbox(
        "Langue d'accueil",
        ["fr", "en", "arabizi"],
        format_func=lambda x: {
            "fr": "Francais",
            "en": "English",
            "arabizi": "Tunisien - Arabizi"
        }[x],
        disabled=st.session_state.active
    )

    mode = st.radio(
        "Mode de communication",
        ["Microphone", "Fichier audio", "Texte"]
    )

    st.divider()

    if st.button(
        "Demarrer un nouvel appel",
        type="primary",
        use_container_width=True
    ):
        with st.spinner("Initialisation de l'agent..."):

            agent = VoiceConversation(
                language=language
            )

            if mode == "Texte":
                result = agent.conversation.start()
            else:
                result = agent.start()

            st.session_state.voice_agent = agent
            st.session_state.history = [
                {
                    "role": "assistant",
                    "text": result.get("response", ""),
                    "audio": result.get("audio_path")
                }
            ]

            st.session_state.last_result = result
            st.session_state.active = True
            st.session_state.call_language = language
            st.session_state.turn += 1

    if st.button(
        "Terminer l'appel",
        use_container_width=True
    ):
        st.session_state.active = False
        st.session_state.voice_agent = None

    st.divider()
    st.caption("Whisper | XLM-RoBERTa | RAG")
    st.caption("Gemini | SQLite | Piper TTS")


def save_result(result, patient_message):

    st.session_state.history.append({
        "role": "user",
        "text": patient_message
    })

    st.session_state.history.append({
        "role": "assistant",
        "text": result.get(
            "response",
            "Reponse indisponible."
        ),
        "audio": result.get("audio_path")
    })

    st.session_state.last_result = result
    st.session_state.turn += 1

    if (
        result.get("status") == "human_handoff_requested"
        or result.get("booking_completed")
    ):
        st.session_state.active = False


conversation_col, metrics_col = st.columns(
    [2, 1],
    gap="large"
)

with conversation_col:

    st.subheader("Conversation")

    for message in st.session_state.history:

        with st.chat_message(message["role"]):

            st.write(message["text"])

            audio = message.get("audio")

            if audio and Path(audio).is_file():
                st.audio(audio, format="audio/wav")

    if st.session_state.active:

        agent = st.session_state.voice_agent
        turn = st.session_state.turn

        if mode == "Texte":

            text = st.chat_input(
                "Saisir votre demande..."
            )

            if text:
                with st.spinner("Traitement..."):
                    result = agent.conversation.process(text)

                save_result(result, text)
                st.rerun()

        else:

            if mode == "Microphone":

                audio_input = st.audio_input(
                    "Enregistrer votre demande",
                    key=f"microphone_{turn}"
                )

            else:

                audio_input = st.file_uploader(
                    "Importer un fichier WAV",
                    type=["wav"],
                    key=f"upload_{turn}"
                )

            if audio_input is not None:

                if st.button(
                    "Envoyer la demande",
                    type="primary",
                    key=f"send_{turn}"
                ):

                    with tempfile.TemporaryDirectory() as tmp:

                        path = Path(tmp) / "input.wav"
                        path.write_bytes(
                            audio_input.getvalue()
                        )

                        with st.spinner(
                            "Analyse de la demande..."
                        ):
                            result = agent.process_audio(
                                path
                            )

                    save_result(
                        result,
                        "Demande vocale envoyee"
                    )

                    st.rerun()

    else:
        st.caption(
            "Demarrez un nouvel appel depuis "
            "le panneau de configuration."
        )

with metrics_col:

    st.subheader("Suivi de l'appel")

    result = st.session_state.last_result

    status = result.get("status", "idle")

    st.metric(
        "Etat",
        "Actif" if st.session_state.active
        else "Inactif"
    )

    latency = result.get("total_latency_ms")

    st.metric(
        "Latence du pipeline vocal",
        f"{latency / 1000:.2f} s"
        if latency is not None else "-"
    )

    confidence = result.get("stt_confidence")

    st.metric(
        "Confiance STT",
        f"{confidence * 100:.1f} %"
        if confidence is not None else "-"
    )

    st.metric(
        "Appels LLM - dernier tour",
        result.get("llm_calls_this_turn", 0)
    )

    quality = result.get("audio_quality") or {}

    snr = quality.get("estimated_snr_db")

    st.metric(
        "SNR estime",
        f"{snr:.1f} dB"
        if snr is not None else "-"
    )

    st.divider()

    st.caption("Statut technique")
    st.code(status, language=None)

    if result.get("tts_status") == "unsupported_language":
        st.warning(
            "Synthese vocale disponible "
            "uniquement en francais."
        )

    elif result.get("tts_status") == "synthesis_failed":
        st.warning("Synthese vocale indisponible.")

    if status == "human_handoff_requested":

        st.warning(
            "Transfert humain demande - simulation."
        )

    if (
        result.get("booking_completed") is True
        and result.get("appointment_id")
    ):

        st.success("Rendez-vous confirme")

        st.write(
            "Reference :",
            result["appointment_id"]
        )

        slot = result.get("selected_slot") or {}

        st.write(
            "Date :",
            slot.get("start_time", "-")
        )

    slots = result.get("available_slots") or []

    if slots:
        st.subheader("Creneaux disponibles")

        for i, slot in enumerate(slots, 1):
            st.write(
                f"{i}. {slot.get('start_time', '-')}"
            )
