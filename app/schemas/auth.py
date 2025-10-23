from pydantic import BaseModel, EmailStr
from typing import Optional

# Requests
class RegisterIn(BaseModel):
    email: EmailStr
    password: str

class LoginIn(BaseModel):
    email: EmailStr
    password: str

class RefreshIn(BaseModel):
    refresh_token: str

# Responses
class TokenOut(BaseModel):
    access_token: str
    token_type: str = "Bearer"
    expires_in: int
    firebase_id_token: Optional[str] = None
    refresh_token: Optional[str] = None
    uid: Optional[str] = None
    user_text: Optional[str] = None
