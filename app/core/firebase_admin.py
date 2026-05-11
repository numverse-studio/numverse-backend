import os
import firebase_admin
from firebase_admin import credentials
from app.config import settings

# importa firestore y storage
from firebase_admin import firestore, storage

_app = None
_db = None
_bucket = None

def init_firebase():
    """Inicializa Firebase Admin una sola vez (idempotente)."""
    global _app, _db, _bucket
    if _app is not None:
        return _app

    # En Cloud Run: FIREBASE_SERVICE_ACCOUNT_JSON contiene el JSON completo
    # En local: GOOGLE_APPLICATION_CREDENTIALS apunta al archivo
    service_account_json = os.getenv("FIREBASE_SERVICE_ACCOUNT_JSON")
    if service_account_json:
        import json
        cred = credentials.Certificate(json.loads(service_account_json))
    else:
        cred_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "serviceAccount.json")
        cred = credentials.Certificate(cred_path)

    _app = firebase_admin.initialize_app(cred, {
        "storageBucket": settings.STORAGE_BUCKET
    })

    # Inicializa servicios
    _db = firestore.client()
    _bucket = storage.bucket()  # usa el bucket por defecto del app

    print("[firebase] init storageBucket =", settings.STORAGE_BUCKET)
    return _app

def get_firestore():
    """Devuelve el cliente de Firestore (inicializando si hace falta)."""
    global _db
    if _db is None:
        init_firebase()
    return _db

def get_storage_bucket():
    """Devuelve el bucket de Cloud Storage (inicializando si hace falta)."""
    global _bucket
    if _bucket is None:
        init_firebase()
    return _bucket
