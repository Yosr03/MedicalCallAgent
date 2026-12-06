import uuid
import time
from threading import Lock

from src.orchestration.voice_conversation import VoiceConversation


class CallManager:
    def __init__(self):
        self.sessions = {}
        self.lock = Lock()
        self.stt = None
        self.tts = None

    def create(self, language="fr"):
        with self.lock:
            if len(self.sessions) >= 1:
                raise RuntimeError("Call capacity reached")

            if self.stt is None:
                from src.stt.hybrid_engine import HybridSTTEngine
                self.stt = HybridSTTEngine()

            if self.tts is None:
                from src.tts.elevenlabs_engine import HybridTTSEngine
                self.tts = HybridTTSEngine()

            call_id = uuid.uuid4().hex

            session = {
                "call_id": call_id,
                "language": language,
                "created_at": time.time(),
                "conversation": VoiceConversation(
                    language=language,
                    stt=self.stt,
                    tts=self.tts
                ),
                "lock": Lock(),
            }

            self.sessions[call_id] = session

        return session

    def get(self, call_id):
        with self.lock:
            return self.sessions.get(call_id)

    def close(self, call_id):
        with self.lock:
            session = self.sessions.get(call_id)

            if session is None:
                return False

            if not session["lock"].acquire(blocking=False):
                raise RuntimeError("Call is processing")

            try:
                self.sessions.pop(call_id)
                return True
            finally:
                session["lock"].release()


call_manager = CallManager()
