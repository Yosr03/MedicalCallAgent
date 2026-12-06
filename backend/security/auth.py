import os
import secrets
import time
import threading

from dotenv import load_dotenv
from fastapi import Request, HTTPException
from pwdlib import PasswordHash

load_dotenv()

COOKIE_NAME = "imago_session"
SESSION_DURATION = 8 * 60 * 60

password_hasher = PasswordHash.recommended()

sessions = {}
session_lock = threading.Lock()


def verify_credentials(username, password):
    expected_user = os.getenv("SECRETARIAT_USERNAME", "")
    expected_hash = os.getenv("SECRETARIAT_PASSWORD_HASH", "")

    if not expected_user or not expected_hash:
        return False

    try:
        valid_password = password_hasher.verify(
            password, expected_hash
        )
        valid_user = secrets.compare_digest(
            username.encode(), expected_user.encode()
        )
        return valid_user and valid_password
    except Exception:
        return False


def create_session(username):
    token = secrets.token_urlsafe(48)
    now = time.monotonic()

    with session_lock:
        expired = [
            key for key, value in sessions.items()
            if value["expires"] <= now
        ]

        for key in expired:
            sessions.pop(key, None)

        sessions[token] = {
            "username": username,
            "expires": now + SESSION_DURATION
        }

    return token


def revoke_session(token):
    with session_lock:
        sessions.pop(token, None)


def require_staff(request: Request):
    token = request.cookies.get(COOKIE_NAME)

    with session_lock:
        session = sessions.get(token)

        if not session:
            raise HTTPException(401, "Authentication required")

        if session["expires"] <= time.monotonic():
            sessions.pop(token, None)
            raise HTTPException(401, "Session expired")

        return {"username": session["username"]}
