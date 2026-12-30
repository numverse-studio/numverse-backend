from fastapi import APIRouter, Depends, Response

from app.deps import current_user
from app.schemas.voice_schema import SpeakIn
from app.services import voice_service

router = APIRouter(prefix="/voice", tags=["voice"])

# Son "def" y no "async def" para que esperar un audio no detenga a las demás peticiones.
# Responden 503 si la voz está apagada, falla o llegó al tope del mes: la app sigue sin sonido.

@router.post("/wake", status_code=204)
def api_wake(user=Depends(current_user)):
    voice_service.wake()

@router.post("/speak", response_class=Response, responses={200: {"content": {"audio/wav": {}}}})
def api_speak(body: SpeakIn, user=Depends(current_user)):
    return Response(content=voice_service.speak(body.text), media_type="audio/wav")
