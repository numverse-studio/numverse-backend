import secrets, time
from firebase_admin import storage
from app.config import settings

FILENAME = "welcome.txt"

def _user_blob(uid: str):
    bucket = storage.bucket(settings.STORAGE_BUCKET)
    return bucket.blob(f"users/{uid}/{FILENAME}")

def get_or_create_user_text(uid: str) -> str:
    blob = _user_blob(uid)
    if blob.exists():
        return blob.download_as_text(encoding="utf-8")
    text = f"TOKEN-{secrets.token_urlsafe(16)}"
    blob.upload_from_string(text, content_type="text/plain; charset=utf-8")
    return text

# ===== NUEVO: guardar captura =====
def upload_capture(uid: str, request_id: str, content: bytes, content_type: str) -> str:
    """
    Sube la imagen a gs://<bucket>/users/{uid}/captures/{request_id}.png
    Devuelve la ruta gs://...
    """
    bucket = storage.bucket(settings.STORAGE_BUCKET)
    ext = ".png" if content_type == "image/png" else ".jpg"
    path = f"users/{uid}/captures/{request_id}{ext}"
    blob = bucket.blob(path)
    blob.metadata = {"created_at": str(int(time.time()))}
    blob.upload_from_string(content, content_type=content_type)
    return f"gs://{settings.STORAGE_BUCKET}/{path}"
