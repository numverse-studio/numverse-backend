import google.generativeai as genai
import os, json
from typing import List

GEN_MODEL = os.getenv("GEN_MODEL", "gemini-2.5-flash-lite")  # o "gemini-1.5-pro"
API_KEY = os.getenv("GOOGLE_API_KEY", "")

if API_KEY:
    genai.configure(api_key=API_KEY)

_SYSTEM_PROMPT = """
Eres un tutor de matemáticas para niños de primaria. 
Recibirás una IMAGEN de un ejercicio escolar y debes devolver SOLO un JSON con pasos pedagógicos claros, breves y numerados.
NO des el resultado final, SOLO los pasos para que el estudiante lo resuelva.

Formato JSON ESTRICTO:
{
  "steps": ["Paso 1 ...", "Paso 2 ...", "Paso 3 ..."]
}
"""

def _parse_steps_from_text(text: str) -> List[str]:
    # intenta extraer JSON si viniera mezclado
    try:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            obj = json.loads(text[start:end+1])
            if isinstance(obj, dict) and "steps" in obj and isinstance(obj["steps"], list):
                return [str(s) for s in obj["steps"]]
    except Exception:
        pass
    # fallback: dividir por líneas si vino sin JSON
    lines = [l.strip(" -•\t") for l in text.splitlines() if l.strip()]
    return lines or ["Observa el ejercicio y separa por columnas.", "Suma/resta las unidades.", "Lleva/Presta si corresponde."]

def analyze_with_gemini(image_bytes: bytes, mime: str) -> List[str]:
    if not API_KEY:
        # modo sin clave: útil en dev
        return [
            "Identifica los números del enunciado.",
            "Alinea por columnas (unidades/decenas/centenas).",
            "Realiza la operación paso a paso.",
            "Comprueba tu respuesta."
        ]

    model = genai.GenerativeModel(GEN_MODEL)

    # Pedimos salida en JSON
    generation_config = genai.GenerationConfig(
        response_mime_type="application/json",
        temperature=0.2,
    )

    result = model.generate_content(
        contents=[
            {"role": "user", "parts": [{"text": _SYSTEM_PROMPT}]},
            {"role": "user", "parts": [
                {"inline_data": {"mime_type": mime, "data": image_bytes}},
                {"text": "Devuélveme solo el JSON solicitado."}
            ]}
        ],
        generation_config=generation_config,
    )

    txt = (result.text or "").strip()
    steps = _parse_steps_from_text(txt)
    return steps
