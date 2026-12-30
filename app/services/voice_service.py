"""
Lee los pasos en voz alta con numverse-voz, un servicio privado de Cloud Run (ver voice_service/).

Google no corta al terminar lo gratuito: empieza a cobrar. Por eso aquí se cuentan los segundos
de cada llamada y la voz se apaga hasta el mes siguiente al llegar a VOICE_MONTHLY_SECONDS.
"""
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from time import perf_counter
import json, logging

from fastapi import HTTPException
from google.cloud.firestore_v1 import Increment
import httpx

from app.config import settings
from app.core.firebase_admin import get_firestore
from app.services.speech_text import step_to_speech

logger = logging.getLogger(__name__)

COLL = "voice_usage"               # un documento por mes: voice_usage/2026-12
USAGE_TIMEOUT_S = 5
VOICE_TIMEOUT_S = 180              # el mismo límite que tiene numverse-voz en Cloud Run
WAKE_ESTIMATE_S = 30
MAX_SPOKEN = 400                   # con más letras el motor llega a su límite y corta el audio sin avisar
PACIFIC = timezone(timedelta(hours=-8))  # Google factura con la hora del Pacífico
TOKEN_URL = "http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/identity"


def wake() -> None:
    """Enciende la voz si estaba dormida y espera a que esté lista (unos 30 s)."""
    with _metered("wake", WAKE_ESTIMATE_S):
        _call("GET", "/v1/health")


def speak(step: str) -> bytes:
    """Devuelve el audio WAV de un paso."""
    text = step_to_speech(step)
    if not text or len(text) > MAX_SPOKEN:
        raise HTTPException(status_code=422, detail="TEXT_NOT_SPEAKABLE")
    # Medido en Google: entre 0.35 y 0.5 s por letra
    with _metered("speak", 10 + 0.4 * len(text)):
        audio = _call("POST", "/v1/tts", {"text": text, "language": "Spanish", "seed": 42})
        if not audio.startswith(b"RIFF") or len(audio) <= 44:   # 44 = un WAV sin sonido
            logger.warning("La voz no devolvió un audio válido (%s bytes)", len(audio))
            raise HTTPException(status_code=503, detail="VOICE_FAILED")
    return audio


@contextmanager
def _metered(kind: str, estimate: float):
    """
    Aparta del tope del mes lo que se calcula que durará la llamada y al final lo corrige con lo real.
    Se aparta antes porque Cloud Run puede detener esta copia si la app se desconecta a mitad del audio.
    Si la cuenta no se puede leer o escribir no se llama a la voz: ante la duda, no se gasta.
    """
    if not settings.VOICE_URL:
        raise HTTPException(status_code=503, detail="VOICE_OFF")
    try:
        month = get_firestore().collection(COLL).document(datetime.now(PACIFIC).strftime("%Y-%m"))
        used = (month.get(["seconds"], retry=None, timeout=USAGE_TIMEOUT_S).to_dict() or {}).get("seconds", 0)
        allowed = used + estimate <= settings.VOICE_MONTHLY_SECONDS
        if allowed:
            _add_seconds(month, estimate)
    except Exception as e:
        logger.warning("No se pudo leer la cuenta de la voz (%s); se deja apagada", type(e).__name__)
        raise HTTPException(status_code=503, detail="VOICE_FAILED")
    if not allowed:
        logger.warning("La voz llegó al tope del mes: %.0f de %s s", used, settings.VOICE_MONTHLY_SECONDS)
        raise HTTPException(status_code=503, detail="VOICE_LIMIT_REACHED")

    start = perf_counter()
    try:
        yield
    finally:
        # Si la copia estuvo detenida, el reloj siguió corriendo: Google no cobra más que el límite de la llamada
        seconds = min(perf_counter() - start, VOICE_TIMEOUT_S)
        try:
            _add_seconds(month, seconds - estimate)
        except Exception as e:
            logger.warning("No se pudo corregir la cuenta de la voz (%s); queda lo calculado", type(e).__name__)
        # Una línea para Cloud Logging, solo con números: nunca el usuario ni el texto del paso
        print(json.dumps({
            "severity": "INFO", "message": "voice_usage", "kind": kind,
            "seconds": round(seconds, 1), "month_seconds": round(used + seconds),
        }), flush=True)


def _add_seconds(month, seconds: float) -> None:
    month.set({"seconds": Increment(seconds)}, merge=True, retry=None, timeout=USAGE_TIMEOUT_S)


def _call(method: str, path: str, body: dict | None = None) -> bytes:
    try:
        r = httpx.request(method, settings.VOICE_URL + path, json=body, headers=_auth_header(),
                          timeout=httpx.Timeout(VOICE_TIMEOUT_S, connect=10))
        r.raise_for_status()
        return r.content
    except httpx.HTTPError as e:
        code = e.response.status_code if isinstance(e, httpx.HTTPStatusError) else ""
        logger.warning("La voz no respondió: %s %s", type(e).__name__, code)
        raise HTTPException(status_code=503, detail="VOICE_FAILED")


def _auth_header() -> dict:
    """numverse-voz solo acepta al backend: Cloud Run le da a este servicio un permiso firmado, sin claves."""
    if not settings.VOICE_URL.startswith("https://"):
        return {}   # un motor en la propia computadora no lo pide
    r = httpx.get(TOKEN_URL, params={"audience": settings.VOICE_URL}, headers={"Metadata-Flavor": "Google"}, timeout=5)
    r.raise_for_status()
    return {"Authorization": f"Bearer {r.text}"}
