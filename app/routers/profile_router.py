from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import List, Optional
from app.deps import current_user  # si quieres asegurar que esté logueado

router = APIRouter(prefix="/profile", tags=["profile"])

class Profile(BaseModel):
    user_id: str
    display_name: Optional[str] = None
    grade: int = Field(ge=1, le=3)
    topics_enabled: List[str] = ["addition","subtraction"]

# MVP: en memoria (reemplaza por BD/Firestore)
_DB: dict[str, Profile] = {}

@router.get("/{user_id}", response_model=Profile)
async def get_profile(user_id: str, user=Depends(current_user)):
    if user_id != user["sub"]:
        raise HTTPException(status_code=403, detail="FORBIDDEN")
    if user_id not in _DB:
        raise HTTPException(status_code=404, detail="PROFILE_NOT_FOUND")
    return _DB[user_id]

@router.post("/", response_model=Profile)
async def upsert_profile(p: Profile, user=Depends(current_user)):
    if p.user_id != user["sub"]:
        raise HTTPException(status_code=403, detail="FORBIDDEN")
    _DB[p.user_id] = p
    return p
