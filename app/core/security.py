import time, jwt
from fastapi import HTTPException, Header
from typing import Optional
from app.config import settings

def make_jwt(uid: str) -> tuple[str, int]:
    exp = int(time.time()) + settings.JWT_EXPIRE_MIN * 60
    payload = {"sub": uid, "exp": exp}
    token = jwt.encode(payload, settings.JWT_SECRET, algorithm="HS256")
    return token, exp

def verify_bearer_token(authorization: Optional[str]) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="MISSING_BEARER")
    token = authorization.split(" ", 1)[1]
    try:
        return jwt.decode(token, settings.JWT_SECRET, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="TOKEN_EXPIRED")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="INVALID_TOKEN")
