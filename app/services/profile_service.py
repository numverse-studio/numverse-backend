from typing import Optional, Dict
from app.schemas.profile_schema import ProfileIn, ProfileOut

# Usa el helper que acabamos de exponer
try:
    from app.core.firebase_admin import get_firestore
    _db = get_firestore()
except Exception:
    _db = None

# Fallback en memoria para dev/local
_INMEM: Dict[str, ProfileOut] = {}

def get_profile(user_id: str) -> Optional[ProfileOut]:
    if _db:
        doc_ref = _db.collection("profiles").document(user_id)
        snap = doc_ref.get()
        if not snap.exists:
            return None
        data = snap.to_dict() or {}
        return ProfileOut(
            user_id=user_id,
            display_name=data.get("display_name"),
            grade=int(data.get("grade", 0)),
            topics_enabled=data.get("topics_enabled", ["addition", "subtraction"])
        )
    return _INMEM.get(user_id)

def upsert_profile(p: ProfileIn) -> ProfileOut:
    out = ProfileOut(**p.dict())
    if _db:
        _db.collection("profiles").document(p.user_id).set({
            "display_name": p.display_name,
            "grade": p.grade,
            "topics_enabled": p.topics_enabled,
        }, merge=True)
        return out
    _INMEM[p.user_id] = out
    return out
