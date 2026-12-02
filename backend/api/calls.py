import base64
import tempfile
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException, UploadFile, File
from pydantic import BaseModel

from backend.services.call_manager import call_manager


router = APIRouter(prefix="/api/calls", tags=["Calls"])


class StartCallRequest(BaseModel):
    language: Literal["fr", "en", "arabizi"] = "fr"


def public_result(result):
    audio_path = result.get("audio_path")
    audio_base64 = None

    if audio_path:
        path = Path(audio_path)

        try:
            audio_base64 = base64.b64encode(
                path.read_bytes()
            ).decode("ascii")
        finally:
            path.unlink(missing_ok=True)

    return {
        "status": result.get("status"),
        "response": result.get("response"),
        "response_language": result.get("response_language"),
        "audio_base64": audio_base64,
        "audio_format": "audio/wav",
        "tts_status": result.get("tts_status"),
        "latency_ms": result.get("total_latency_ms"),
        "booking_completed": result.get("booking_completed", False),
    }


@router.post("/start")
def start_call(request: StartCallRequest):
    try:
        session = call_manager.create(request.language)
    except RuntimeError:
        raise HTTPException(409, "Call capacity reached")

    call_id = session["call_id"]

    try:
        with session["lock"]:
            result = session["conversation"].start()
            response = public_result(result)

        return {"call_id": call_id, **response}

    except Exception:
        call_manager.close(call_id)
        raise HTTPException(503, "Voice service unavailable")


@router.post("/{call_id}/audio")
def process_audio(call_id: str, audio: UploadFile = File(...)):
    session = call_manager.get(call_id)

    if session is None:
        raise HTTPException(404, "Call not found")

    if not session["lock"].acquire(blocking=False):
        raise HTTPException(409, "Call is processing")

    try:
        if call_manager.get(call_id) is not session:
            raise HTTPException(404, "Call not found")

        content = audio.file.read(10 * 1024 * 1024 + 1)

        if len(content) > 10 * 1024 * 1024:
            raise HTTPException(413, "Audio file too large")

        if len(content) < 12 or content[:4] != b"RIFF" or content[8:12] != b"WAVE":
            raise HTTPException(415, "WAV audio required")

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "patient.wav"
            path.write_bytes(content)

            try:
                result = session["conversation"].process_audio(str(path))
                return public_result(result)
            except Exception:
                session["conversation"].conversation._handoff(
                    "voice_processing_error"
                )
                raise HTTPException(503, "Voice processing unavailable")

    finally:
        session["lock"].release()
        audio.file.close()


@router.delete("/{call_id}")
def end_call(call_id: str):
    try:
        closed = call_manager.close(call_id)
    except RuntimeError:
        raise HTTPException(409, "Call is processing")

    if not closed:
        raise HTTPException(404, "Call not found")

    return {
        "call_id": call_id,
        "status": "call_ended"
    }
