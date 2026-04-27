from fastapi import APIRouter, Depends
from app.deps import current_user

router = APIRouter(prefix="", tags=["users"])

@router.get("/me")
async def me(user=Depends(current_user)):
    return {"uid": user["sub"]}
