import uuid
import time
from threading import Lock

from src.orchestration.voice_conversation import VoiceConversation


class CallManager:
    def __init__(self):
        self.sessions = {}
        self.lock = Lock()

    def create(self, language="fr"):
        with self.lock:
            if len(self.sessions) >= 1:
                raise RuntimeError("Call capacity reached")

            call_id = uuid.uuid4().hex

            session = {
                "call_id": call_id,
                "language": language,
                "created_at": time.time(),
                "conversation": VoiceConversation(language=language),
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
