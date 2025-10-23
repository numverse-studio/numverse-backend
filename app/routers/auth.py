from fastapi import APIRouter
from app.schemas.auth import RegisterIn, LoginIn, RefreshIn, TokenOut
from app.services.auth_service import sign_in_with_password, refresh_id_token, create_user
from app.core.security import make_jwt
import time

router = APIRouter(prefix="/auth", tags=["auth"])

@router.post("/register", response_model=TokenOut)
async def register(body: RegisterIn):
    user = create_user(body.email, body.password)
    data = await sign_in_with_password(body.email, body.password)
    id_token = data["idToken"]; refresh = data["refreshToken"]; uid = data["localId"]
    my_jwt, exp = make_jwt(uid)
    return TokenOut(
        access_token=my_jwt, expires_in=exp - int(time.time()),
        firebase_id_token=id_token, refresh_token=refresh, uid=uid
    )

@router.post("/login", response_model=TokenOut)
async def login(body: LoginIn):
    data = await sign_in_with_password(body.email, body.password)
    id_token = data["idToken"]; refresh = data["refreshToken"]; uid = data["localId"]
    my_jwt, exp = make_jwt(uid)
    return TokenOut(
        access_token=my_jwt, expires_in=exp - int(time.time()),
        firebase_id_token=id_token, refresh_token=refresh, uid=uid
    )

@router.post("/refresh", response_model=TokenOut)
async def refresh(body: RefreshIn):
    data = await refresh_id_token(body.refresh_token)
    id_token = data["id_token"]; refresh = data["refresh_token"]; uid = data["user_id"]
    my_jwt, exp = make_jwt(uid)
    return TokenOut(
        access_token=my_jwt, expires_in=exp - int(time.time()),
        firebase_id_token=id_token, refresh_token=refresh, uid=uid
    )
