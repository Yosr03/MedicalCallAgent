import os

from fastapi import (
    APIRouter, HTTPException, Response,
    Request, Depends
)
from pydantic import BaseModel, Field

from backend.security.auth import (
    verify_credentials,
    create_session,
    revoke_session,
    require_staff,
    COOKIE_NAME,
    SESSION_DURATION
)

router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=256)


@router.post("/login")
def login(data: LoginRequest, request: Request, response: Response):
    if not verify_credentials(data.username, data.password):
        raise HTTPException(401, "Invalid credentials")

    revoke_session(request.cookies.get(COOKIE_NAME))
    token = create_session(data.username)

    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        secure=os.getenv("COOKIE_SECURE", "false").lower() == "true",
        samesite="strict",
        max_age=SESSION_DURATION,
        path="/api"
    )

    return {
        "authenticated": True,
        "username": data.username
    }


@router.get("/me")
def me(user=Depends(require_staff)):
    return {
        "authenticated": True,
        **user
    }


@router.post("/logout")
def logout(request: Request, response: Response):
    revoke_session(request.cookies.get(COOKIE_NAME))
    response.delete_cookie(COOKIE_NAME, path="/api")

    return {"authenticated": False}
