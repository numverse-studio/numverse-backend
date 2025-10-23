import firebase_admin
from firebase_admin import credentials
from app.config import settings

def init_firebase():
    if not firebase_admin._apps:
        cred = credentials.Certificate("serviceAccount.json")
        firebase_admin.initialize_app(cred, {
            "storageBucket": settings.STORAGE_BUCKET
        })
        print("[firebase] init storageBucket =", settings.STORAGE_BUCKET)
