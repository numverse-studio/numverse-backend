from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional, Dict, Any, Tuple

# Usa tu helper centralizado (firebase_admin.initialize_app + firestore.client())
from app.core.firebase_admin import get_firestore

# Para SERVER_TIMESTAMP:
# Si tu helper devuelve el cliente de google-cloud-firestore (v1), usa esta import:
from google.cloud.firestore_v1 import SERVER_TIMESTAMP

from app.schemas.profile_schema import ProfileDTO, ProfileUpsertRequest

COLL = "profiles"

def _doc_ref(db, user_id: str):
    return db.collection(COLL).document(user_id)

def get_profile(user_id: str) -> Optional[ProfileDTO]:
    db = get_firestore()
    snap = _doc_ref(db, user_id).get()
    if not snap.exists:
        return None
    data = snap.to_dict() or {}
    return ProfileDTO(
        user_id=data.get("user_id", user_id),
        avatar=data.get("avatar"),
        grade=data.get("grade"),
        # si no usas topics, quedará vacío (ok)
        topics_enabled=list(data.get("topics_enabled", [])),
    )

def upsert_profile(payload: ProfileUpsertRequest) -> ProfileDTO:
    """
    Upsert idempotente: solo escribe campos presentes (ignora None).
    """
    db = get_firestore()
    ref = _doc_ref(db, payload.user_id)

    patch: Dict[str, Any] = {
        "user_id": payload.user_id,
        # timestamp de servidor para consistencia entre instancias
        "updated_at": SERVER_TIMESTAMP,
    }
    if payload.avatar is not None:
        patch["avatar"] = payload.avatar
    if payload.grade is not None:
        patch["grade"] = payload.grade
    if payload.topics_enabled is not None:
        patch["topics_enabled"] = list(payload.topics_enabled)

    # merge=True para no sobreescribir documentos existentes
    ref.set(patch, merge=True)

    dto = get_profile(payload.user_id)
    assert dto is not None
    return dto

def needs_setup_profile(user_id: str) -> Tuple[bool, list[str]]:
    """
    Devuelve (needs_setup, missing_fields) para tu endpoint /profile/me/needs-setup
    """
    dto = get_profile(user_id)
    missing: list[str] = []
    if dto is None:
        missing = ["avatar", "grade"]
        return True, missing

    if not dto.avatar:
        missing.append("avatar")
    if dto.grade not in (1, 2, 3):
        missing.append("grade")

    return (len(missing) > 0), missing
