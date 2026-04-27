from pydantic import BaseModel, EmailStr, Field
from typing import Optional

# Requests
class RegisterIn(BaseModel):
    name: str = Field(..., min_length=2, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=6)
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
    name: Optional[str] = None