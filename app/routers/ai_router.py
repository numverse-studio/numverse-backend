from app.deps import current_user
from app.schemas.ai_schema import AnalyzeOut
from app.services.ai_service import analyze_with_gemini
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

    if mime not in ("image/png", "image/jpeg"):
        raise HTTPException(status_code=415, detail="UNSUPPORTED_MEDIA_TYPE")

    content = await file.read()
    if len(content) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="PAYLOAD_TOO_LARGE")

    # Validar que sea imagen real
    try:
        img = Image.open(io.BytesIO(content))
        img.verify()
    except Exception:
        raise HTTPException(status_code=400, detail="BAD_IMAGE")

    # 1) Subir a Storage (trazabilidad/auditoría)
    request_id = uuid4().hex[:12]
    gs_uri = upload_capture(uid, request_id, content, mime)

    # 2) Llamar a Gemini con los bytes (no por URL)
    exercise_equation, steps = analyze_with_gemini(content, mime)


    # 3) Registrar metadatos mínimos en Firestore
    try:
        log_capture_result(uid, request_id, gs_uri, len(steps))
    except Exception:
        # no romper el flujo si Firestore falla
        pass

    dt_ms = int((perf_counter() - t0) * 1000)
    return AnalyzeOut(
    request_id=request_id,
    steps=steps,
    duration_ms=dt_ms,
    uid=uid,
    source_scene=source_scene,
    exercise_equation=exercise_equation,
    )

    
