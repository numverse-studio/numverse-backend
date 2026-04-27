import httpx, firebase_admin
from firebase_admin import auth as fb_auth
from fastapi import HTTPException
from app.config import settings

async def sign_in_with_password(email: str, password: str) -> dict:
    url = f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key={settings.FIREBASE_API_KEY}"
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.post(url, json={"email": email, "password": password, "returnSecureToken": True})
    if r.status_code != 200:
        detail = r.json().get("error", {}).get("message", "LOGIN_FAILED")
        raise HTTPException(status_code=401, detail=detail)
    return r.json()

async def refresh_id_token(refresh_token: str) -> dict:
    url = f"https://securetoken.googleapis.com/v1/token?key={settings.FIREBASE_API_KEY}"
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.post(url, data={"grant_type": "refresh_token", "refresh_token": refresh_token})
    if r.status_code != 200:
        detail = r.json().get("error", {}).get("message", "REFRESH_FAILED")
        raise HTTPException(status_code=401, detail=detail)
    return r.json()

def create_user(email: str, password: str, name: str):
    try:
        name = name.strip()

        if not name:
            raise HTTPException(status_code=400, detail="NAME_REQUIRED")

        return fb_auth.create_user(
            email=email,
            password=password,
            display_name=name
        )

    except firebase_admin._auth_utils.EmailAlreadyExistsError:
        raise HTTPException(status_code=400, detail="EMAIL_ALREADY_IN_USE")