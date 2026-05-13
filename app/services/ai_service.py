from google import genai
from google.genai import types
import os, json
from typing import List, Optional

GEN_MODEL = os.getenv("GEN_MODEL", "gemini-2.5-flash")
API_KEY = os.getenv("GOOGLE_API_KEY", "")
GCP_PROJECT = os.getenv("GOOGLE_CLOUD_PROJECT", "")

# En Cloud Run: usa Vertex AI con el service account automático
# En local: usa Google AI Studio con API key
if GCP_PROJECT:
    _client = genai.Client(
        vertexai=True,
        project=GCP_PROJECT,
        location="us-central1",
    )
elif API_KEY:
    _client = genai.Client(api_key=API_KEY)
else:
    _client = None


_SYSTEM_PROMPT = """
Eres un profesor/tutor de Matemática para niños peruanos de 1ro, 2do y 3ro de primaria.
Recibirás UNA IMAGEN de un ejercicio matemático escrito a mano o impreso.

Tu tarea:
1) Leer el ejercicio principal tal como aparece en la hoja.
2) Escribir pasos MUY claros para que el niño lo resuelva solo.
3) Crear EXACTAMENTE 4 alternativas (3 incorrectas + 1 correcta).

IMPORTANTE SOBRE EL LENGUAJE:
- Habla como profesor peruano de primaria.
- Usa palabras simples y frases cortas (máx. 12–14 palabras).
- Usa ejemplos concretos: “palitos”, “deditos”, “bolitas”, “recta numérica”.
- NO uses términos técnicos (“operandos”, “algoritmo”, etc.).
- NO des el resultado final dentro de los pasos.
- Los pasos deben ser tan claros que un niño de 6–9 años no necesite ayuda.

REGLAS PARA "exercise_equation":
- Devuelve la expresión limpia tal como aparece en la hoja (ej: "7 + 5", "9 - 3").
- NO la resuelvas.
- NO agregues explicaciones.

REGLAS PARA "steps":
- Devuelve entre 3 y 6 pasos.
- Cada paso empieza con “Paso X:”.
- NO incluyas el resultado.
- Explica con acciones: “mira”, “cuenta”, “dibuja bolitas”, “usa tus dedos”.
- Si hay llevadas/préstamos, explícalo en lenguaje de niño (“si pasa de 10, guarda 1”).

REGLAS PARA "choices":
- Debe contener SIEMPRE exactamente 4 números enteros.
- 1 alternativa es la correcta.
- 3 alternativas deben ser incorrectas pero razonables:
  - errores de niños: sumar mal por 1–2, confundir suma/resta, olvidar llevar/prestar.
- Las 4 alternativas deben ser diferentes.
- El orden debe ser aleatorio.

REGLAS PARA "correct_index":
- Es la posición (0, 1, 2, o 3) donde está la respuesta correcta dentro de "choices".

FORMATO JSON ESTRICTO:
Devuelve SOLO un JSON y nada más.
Formato exacto:

{
  "exercise_equation": "<ecuación limpia tal como aparece>",
  "steps": [
    "Paso 1: ...",
    "Paso 2: ...",
    "Paso 3: ..."
  ],
  "choices": [<num1>, <num2>, <num3>, <num4>],
  "correct_index": <0-based>
}

EJEMPLO DE SALIDA (solo referencia):

{
  "exercise_equation": "5 + 5",
  "steps": [
    "Paso 1: Mira los números 5 y 5.",
    "Paso 2: La cruz (+) significa juntar cantidades.",
    "Paso 3: Cuenta 5 con tus deditos y agrega 5 más.",
    "Paso 4: Si quieres, dibuja palitos para ayudarte.",
    "Paso 5: Cuenta todos los palitos juntos."
  ],
  "choices": [10, 9, 12, 8],
  "correct_index": 0
}

Ahora analiza la imagen y devuelve SOLO el JSON pedido.
"""


# ============================================================
# PARSEO DEL JSON GENERADO POR GEMINI
# ============================================================
def _parse_ai_json(text: str):
    """
    Devuelve:
    - equation (str or None)
    - steps (List[str])
    - choices (List[int] or empty list)
    - correct_index (int or None)
    """

    equation = None
    steps: List[str] = []
    choices: List[int] = []
    correct_index: Optional[int] = None

    # Intentar extraer JSON
    try:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            obj = json.loads(text[start:end + 1])

            if isinstance(obj, dict):
                # 1) ecuación
                equation = obj.get("exercise_equation") or obj.get("equation")

                # 2) pasos
                raw_steps = obj.get("steps", [])
                if isinstance(raw_steps, list):
                    steps = [str(s).strip() for s in raw_steps if str(s).strip()]

                # 3) alternativas
                raw_choices = obj.get("choices", [])
                if isinstance(raw_choices, list):
                    try:
                        # si vienen strings convertirlos
                        choices = [int(x) for x in raw_choices]
                    except:
                        choices = []

                # 4) índice correcto
                if "correct_index" in obj:
                    try:
                        correct_index = int(obj["correct_index"])
                    except:
                        correct_index = None
    except Exception:
        pass

    # -------- FALLBACKS --------
    if not steps:
        steps = [
            "Observa el ejercicio.",
            "Identifica los números y la operación.",
            "Resuelve paso a paso con cuidado."
        ]

    # Si no hay 4 alternativas, generar dummy (evitar que Unity falle)
    if len(choices) != 4:
        choices = [1, 2, 3, 4]
        correct_index = 0

    # Correct_index inválido → corregir
    if correct_index is None or correct_index not in (0, 1, 2, 3):
        correct_index = 0

    return equation, steps, choices, correct_index


# ============================================================
# LLAMADA PRINCIPAL A GEMINI
# ============================================================
def analyze_with_gemini(image_bytes: bytes, mime: str):
    """
    Devuelve los 4 campos necesarios para Unity:
    exercise_equation, steps, choices, correct_index
    """
    if not API_KEY or not _client:
        return (
            None,
            ["Identifica los números.", "Suma o resta con tus deditos."],
            [5, 6, 7, 8],
            0
        )

    response = _client.models.generate_content(
        model=GEN_MODEL,
        contents=[
            types.Content(role="user", parts=[
                types.Part.from_text(text=_SYSTEM_PROMPT),
                types.Part.from_bytes(data=image_bytes, mime_type=mime),
                types.Part.from_text(text="Devuélveme solo el JSON solicitado."),
            ])
        ],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.25,
        ),
    )

    txt = (response.text or "").strip()
    return _parse_ai_json(txt)