from app.deps import current_user
from app.schemas.ai_schema import AnalyzeOut
from app.services.ai_service import analyze_with_gemini
from app.services.ai_test_mode import analyze_test, is_test_user
from app.services.profile_service import get_grade
from app.services.progress_service import log_capture_result
from app.services.storage_service import upload_capture
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from typing import Optional
from uuid import uuid4
from time import perf_counter
from PIL import Image
import io

router = APIRouter(prefix="/ai", tags=["ai"])

MAX_BYTES = 7 * 1024 * 1024  # 7MB

@router.post("/analyze", response_model=AnalyzeOut)
async def analyze_image(
    file: UploadFile = File(..., description="PNG o JPEG"),
    source_scene: Optional[str] = Form(None),
    user=Depends(current_user),
):
    t0 = perf_counter()
    uid = user["sub"]
    mime = file.content_type

    # --------------- Validar MIME -----------------
    if mime not in ("image/png", "image/jpeg"):
        raise HTTPException(status_code=415, detail="UNSUPPORTED_MEDIA_TYPE")

    # --------------- Leer bytes -------------------
    content = await file.read()
    if len(content) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="PAYLOAD_TOO_LARGE")

    # ----------- Validar que sea imagen ----------
    try:
        img = Image.open(io.BytesIO(content))
        img.verify()
    except Exception:
        raise HTTPException(status_code=400, detail="BAD_IMAGE")

    # 1) Subir a Storage
    request_id = uuid4().hex[:12]
    gs_uri = upload_capture(uid, request_id, content, mime)

    # 2) Llamar a Gemini → devuelve 5 valores (las cuentas de prueba reciben un ejemplo fijo)
    result = analyze_test() if is_test_user(uid) else analyze_with_gemini(content, mime, get_grade(uid))
    exercise_equation, steps, choices, choices_text, correct_index = result

    # 3) Registrar la operación (opcional)
    try:
        log_capture_result(uid, request_id, gs_uri, len(steps))
    except Exception:
        pass

    dt_ms = int((perf_counter() - t0) * 1000)

    # 4) Respuesta final a Unity
    return AnalyzeOut(
        request_id=request_id,
        steps=steps,
        choices=choices,
        choices_text=choices_text,
        correct_index=correct_index,
        duration_ms=dt_ms,
        uid=uid,
        source_scene=source_scene,
        exercise_equation=exercise_equation,
    )
 