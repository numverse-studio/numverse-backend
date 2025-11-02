from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.core.firebase_admin import init_firebase
from app.routers import auth as auth_router, users as users_router
from app.routers import ai as ai_router

def create_app() -> FastAPI:
    app = FastAPI(title="Auth API (Firebase + FastAPI)")
    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS or ["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    init_firebase()
    app.include_router(auth_router.router)
    app.include_router(users_router.router)
    app.include_router(ai_router.router)
    return app

app = create_app()