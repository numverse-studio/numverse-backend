import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    FIREBASE_API_KEY: str = os.getenv("FIREBASE_API_KEY", "")
    JWT_SECRET: str = os.getenv("JWT_SECRET", "CHANGE_ME")
    JWT_EXPIRE_MIN: int = int(os.getenv("JWT_EXPIRE_MIN", "15"))
    CORS_ORIGINS: list[str] = [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]
    STORAGE_BUCKET: str = os.getenv("STORAGE_BUCKET", "")

settings = Settings()
