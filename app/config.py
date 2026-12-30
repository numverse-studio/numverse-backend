import os
import re
from dotenv import load_dotenv

load_dotenv()

class Settings:
    FIREBASE_API_KEY: str = os.getenv("FIREBASE_API_KEY", "").strip()
    JWT_SECRET: str = os.getenv("JWT_SECRET", "CHANGE_ME").strip()
    JWT_EXPIRE_MIN: int = int(os.getenv("JWT_EXPIRE_MIN", "15").strip())
    CORS_ORIGINS: list[str] = [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]
    STORAGE_BUCKET: str = os.getenv("STORAGE_BUCKET", "").strip()
    # Cuentas que reciben respuestas de ejemplo en lugar de llamar a Gemini (ver ai_test_mode.py)
    AI_TEST_UIDS: list[str] = [u for u in re.split(r"[;,\s]+", os.getenv("AI_TEST_UIDS", "")) if u]
    # Dirección de numverse-voz. Vacía = voz apagada (ver voice_service.py)
    VOICE_URL: str = os.getenv("VOICE_URL", "").strip().rstrip("/")
    # Segundos de voz al mes. Lo gratis de Cloud Run son unos 28,800 con 12 GB; se deja un 20 % de reserva
    VOICE_MONTHLY_SECONDS: int = int(os.getenv("VOICE_MONTHLY_SECONDS", "").strip() or 23000)

settings = Settings()
