from fastapi import APIRouter, HTTPException, Depends, status
from typing import Dict, List

from app.deps import current_user  # valida tu JWT propio (HS256)
from app.schemas.profile_schema import (
    ProfileDTO, ProfileUpsertRequest, ProfileGetResponse
)
from app.services.profile_service import get_profile, upsert_profile

router = APIRouter(prefix="/profile", tags=["profile"])

def _missing_fields(dto: ProfileDTO) -> List[str]:
    missing: List[str] = []
    if dto.avatar is None:
        missing.append("avatar")
    if dto.grade is None:
        missing.append("grade")
    return missing

@router.get("/{user_id}", response_model=ProfileGetResponse)
def api_get_profile(user_id: str, user=Depends(current_user)):
    if user_id != user["sub"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="FORBIDDEN")
    dto = get_profile(user_id)
    if not dto:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="PROFILE_NOT_FOUND")
    return dto

@router.put("", response_model=ProfileGetResponse)
def api_upsert_profile(body: ProfileUpsertRequest, user=Depends(current_user)):
    if body.user_id != user["sub"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="FORBIDDEN")
    dto = upsert_profile(body)
    return dto

# Guard para decidir si mostrar onboarding (SCN_ProfileSetup)
@router.get("/me/needs-setup")
def api_needs_setup(user=Depends(current_user)) -> Dict[str, object]:
    uid = user["sub"]
    dto = get_profile(uid)
    if not dto:
        # No existe documento => necesita setup completo
        return {"needs_setup": True, "missing": ["avatar", "grade"]}
    missing = _missing_fields(dto)
    return {"needs_setup": len(missing) > 0, "missing": missing}
