from fastapi import Depends, Header
from app.core.security import verify_bearer_token

def current_user(authorization: str = Header(None)):
    payload = verify_bearer_token(authorization)
    return payload  # {"sub": uid, "exp": ...}
