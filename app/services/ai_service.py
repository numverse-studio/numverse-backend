import google.generativeai as genai
import os, json
from typing import List

GEN_MODEL = os.getenv("GEN_MODEL", "gemini-2.5-flash-lite")  # o "gemini-1.5-pro"
API_KEY = os.getenv("GOOGLE_API_KEY", "")

if API_KEY:
    genai.configure(api_key=API_KEY)

_SYSTEM_PROMPT = """
Eres un tutor de matemáticas para niños de primaria.
Recibirás una IMAGEN de un ejercicio escolar.

Debes devolver SOLO un JSON con:
- "exercise_equation": una cadena con la expresión principal del ejercicio tal como aparece en la hoja (por ejemplo: "7 + 5", "8x + 5 = 20").
  - NO des el resultado final.
  - No agregues explicaciones, solo la expresión.
- "steps": una lista de pasos pedagógicos claros, breves y numerados para que el niño de primaria (de primer grado de primaria a tercer grado de primaria) pueda resolver el ejercicio por sí mismo.
  - NO des el resultado final, solo los pasos.

Formato JSON ESTRICTO (ejemplo):
{
  "exercise_equation": "7 + 5",
  "steps": [
    "Paso 1: Identifica los números 7 y 5.",
    "Paso 2: Recuerda que sumar es juntar cantidades.",
    "Paso 3: Suma 7 más 5 usando tus dedos o una recta numérica."
  ]
}
"""


def _parse_ai_json(text: str):
    """
    Devuelve (exercise_equation: Optional[str], steps: List[str])
    a partir del JSON de Gemini, con fallbacks.
    """
    eq = None
    steps: List[str] = []

    try:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            obj = json.loads(text[start:end+1])

            if isinstance(obj, dict):
                # Puede llamarse exercise_equation o equation, por si acaso
                eq = obj.get("exercise_equation") or obj.get("equation")

                raw_steps = obj.get("steps", [])
                if isinstance(raw_steps, list):
                    steps = [str(s) for s in raw_steps if str(s).strip()]
    except Exception:
        pass

    # Fallback si por alguna razón vino sin JSON bien formado
    if not steps:
        lines = [l.strip(" -•\t") for l in text.splitlines() if l.strip()]
        steps = lines or [
            "Observa el ejercicio con atención.",
            "Identifica los números y la operación.",
            "Resuelve la operación paso a paso."
        ]

    return eq, steps


from typing import Tuple, Optional

def analyze_with_gemini(image_bytes: bytes, mime: str) -> Tuple[Optional[str], List[str]]:
    if not API_KEY:
        # modo sin clave
        return None, [
            "Identifica los números del enunciado.",
            "Alinea por columnas (unidades/decenas/centenas).",
            "Realiza la operación paso a paso.",
            "Comprueba tu respuesta."
        ]

    model = genai.GenerativeModel(GEN_MODEL)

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
    exercise_equation, steps = _parse_ai_json(txt)
    return exercise_equation, steps

