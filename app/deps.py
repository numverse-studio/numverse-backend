from app.core.security import verify_bearer_token
from fastapi import Depends, Header


def current_user(authorization: str = Header(None)):
    payload = verify_bearer_token(authorization)
    return payload  # {"sub": uid, "exp": ...}
