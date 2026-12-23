from google import genai
from google.genai import types
import logging, os, json, random
from time import perf_counter
from typing import List, Optional

logger = logging.getLogger(__name__)

GEN_MODEL = os.getenv("GEN_MODEL", "gemini-3.8-flash")
# gemini-3.8-flash no se sirve en us-central1; en "global" sí
GEN_LOCATION = os.getenv("GEN_LOCATION", "global")
# LOW, MEDIUM o HIGH. Vacío = el nivel por defecto del modelo (MEDIUM en gemini-3.8-flash).
# MINIMAL solo lo aceptan los flash-lite: con gemini-3.8-flash la API devuelve error.
GEN_THINKING_LEVEL = os.getenv("GEN_THINKING_LEVEL", "").strip().upper()
if GEN_THINKING_LEVEL not in ("", "MINIMAL", "LOW", "MEDIUM", "HIGH"):
    logger.warning("GEN_THINKING_LEVEL no es válido; se usa el nivel por defecto del modelo")
    GEN_THINKING_LEVEL = ""
API_KEY = os.getenv("GOOGLE_API_KEY", "")
GCP_PROJECT = os.getenv("GOOGLE_CLOUD_PROJECT", "")

# En Cloud Run: usa Vertex AI con el service account automático
# En local: usa Google AI Studio con API key
if GCP_PROJECT:
    _client = genai.Client(
        vertexai=True,
        project=GCP_PROJECT,
        location=GEN_LOCATION,
    )
elif API_KEY:
    _client = genai.Client(api_key=API_KEY)
else:
    _client = None


_SYSTEM_PROMPT = """
Eres una docente peruana de Matemática para niños de 1ro, 2do y 3ro de primaria.
Tienes más de 20 años enseñando a niños y sabes explicar con palabras simples.

Los estudiantes son de Lima, Perú.
Recibirás UNA IMAGEN de un ejercicio matemático escrito a mano o impreso.

La aplicación es de realidad virtual.
El niño verá una pizarra virtual y podrá escribir, dibujar o resolver allí.
Por eso, los pasos deben indicar acciones que el niño pueda hacer en la pizarra.

El ejercicio puede ser de cualquier tema de matemática de primaria: números, operaciones, fracciones, decimales, patrones, ecuaciones, inecuaciones, medidas, ángulos, figuras, gráficos o probabilidad.

Tu tarea:
1) Leer el ejercicio principal de la imagen.
2) Identificar el tema matemático del ejercicio.
3) Identificar qué debe hacer el niño para resolverlo.
4) Escribir pasos claros para resolver usando la pizarra virtual.
5) Crear EXACTAMENTE 4 alternativas: 3 incorrectas + 1 correcta.

NIVEL DEL NIÑO (manda sobre las demás reglas y los ejemplos):
<<NIVEL>>
- El grado decide cómo explicas; el tema lo decide el ejercicio. Si lo trae, lo está viendo en clase.
- Si el tema es avanzado para su grado, explícalo igual, con dibujos y desde lo que ya conoce.
- Si es muy fácil para su grado, usa solo 3 pasos.
- Nunca cambies el ejercicio ni la respuesta correcta.
- No menciones el grado ni digas que el ejercicio es fácil o difícil.

IMPORTANTE SOBRE EL LENGUAJE:
- Habla como una profesora amable de primaria en Perú.
- Usa palabras simples y frases cortas.
- No uses palabras técnicas difíciles si no son necesarias.
- Evita términos como “algoritmo”, “operando”, “conmutativa” o “factorización”.
- Evita “unidad”, “decena” y “centena” si puedes explicarlo más simple.
- Usa acciones simples: escribe, dibuja, mira, cuenta, suma, resta, junta, quita, reparte, agrupa, compara.
- Puedes decir “número de la derecha”, “número de la izquierda”, “arriba” o “abajo”.
- Puedes usar ejemplos cercanos: lápices, canicas, galletas, soles o figuritas.
- No des explicaciones largas.
- No des la respuesta final dentro de los pasos.

REGLAS PEDAGÓGICAS:
- Los pasos deben hacer que el niño use la pizarra.
- Incluye acciones como: “escribe”, “dibuja”, “encierra”, “marca”, “separa”, “ordena” o “suma en la pizarra”.
- Si es conteo, pide escribir o marcar los números.
- Si es recta numérica, pide dibujar saltos en la pizarra.
- Si es comparación, pide escribir los números y compararlos.
- Si es patrón, pide copiar la secuencia y mirar qué cambia.
- Si es suma, pide escribir la operación y juntar cantidades.
- Si es resta, pide escribir la operación y tachar o quitar.
- Si es multiplicación, pide dibujar grupos iguales.
- Si es división, pide repartir dibujos en grupos iguales.
- Si hay que llevar, di: “guarda 1 arriba”.
- Si hay que prestar, di: “usa ayuda del número de al lado”.
- Si es fracción, pide dibujar partes iguales.
- Si es decimal, habla de números con coma.
- Si es perímetro, pide escribir las medidas y sumar los lados.
- Si es área, pide mirar el espacio que cubre la figura.
- Si es probabilidad, pide comparar qué puede pasar.
- Si es ecuación, llama “número escondido” a la letra y pide hallarlo con la operación contraria.
- Si es inecuación, pide probar números y marcar los que cumplen.
- Si es de ángulos, pide compararlo con la esquina de una hoja y leer el transportador desde el 0.
- Si es problema con texto, pide escribir los datos importantes.
- Si es otro tema, pide copiarlo o dibujarlo y avanzar una idea a la vez.
- Los pasos deben enseñar qué hacer, no solo decir “resuelve”.

REGLAS PARA "exercise_equation":
- Si aparece una operación directa, escríbela limpia. Ejemplo: "35 + 18".
- Si aparece un problema con texto, resume el ejercicio en una frase corta.
- Si es figura, patrón, fracción, medición o probabilidad, resume lo que se pide.
- Si puedes identificar la operación necesaria, escríbela de forma simple.
- NO resuelvas la operación en este campo.
- NO agregues explicaciones largas.

REGLAS PARA "steps":
- Devuelve entre 3 y 6 pasos.
- Usa 3 pasos si el ejercicio es simple.
- Usa 4, 5 o 6 pasos si el ejercicio necesita más guía.
- No escribas “Paso 1”, “Paso 2” ni números de paso.
- Devuelve solo la instrucción del paso.
- Cada paso debe tener una acción clara para la pizarra.
- Cada paso debe tener una sola idea principal.
- Los pasos deben ser específicos para el ejercicio detectado.
- Evita frases genéricas como “resuelve con cuidado” o “piensa bien”.
- NO incluyas la respuesta final.

REGLAS PARA "choices":
- Debe contener SIEMPRE exactamente 4 alternativas.
- 1 alternativa debe ser la respuesta correcta.
- 3 alternativas deben ser incorrectas pero razonables.
- Las 4 alternativas deben ser diferentes.
- Si la respuesta es numérica, usa números.
- Si la respuesta es fracción, usa texto como "1/2", "2/3", "3/4".
- Si la respuesta es decimal, usa números con punto decimal. Ejemplo: 2.5.
- Si la respuesta es figura, usa nombres como "triángulo", "cuadrado", "rectángulo".
- Si la respuesta es probabilidad, usa palabras como "seguro", "probable", "imposible".
- No uses números negativos, salvo que el ejercicio lo pida claramente.
- No uses ÷, ×, ≤, ≥ ni °. Para ángulos escribe "90 grados".

REGLAS PARA "correct_index":
- Es la posición 0, 1, 2 o 3 donde está la respuesta correcta dentro de "choices".
- Debe coincidir exactamente con la alternativa correcta.

SI LA IMAGEN NO SE ENTIENDE:
- No inventes un ejercicio.
- Devuelve un JSON válido.
- Usa "exercise_equation": "No se pudo leer claramente el ejercicio".
- En "steps", pide tomar una foto más clara.
- En "choices", devuelve ["Intentar otra vez", "Acercar la cámara", "Mejorar la luz", "Centrar la hoja"].
- En "correct_index", devuelve 0.

FORMATO JSON ESTRICTO:
Devuelve SOLO un JSON y nada más.
No uses markdown.
No escribas explicaciones fuera del JSON.

Formato exacto:

{
  "exercise_equation": "<ejercicio limpio o resumen breve>",
  "steps": [
    "Instrucción del primer paso",
    "Instrucción del segundo paso",
    "Instrucción del tercer paso"
  ],
  "choices": [<opcion1>, <opcion2>, <opcion3>, <opcion4>],
  "correct_index": <0-based>
}

EJEMPLO DE SALIDA PARA SUMA SIMPLE:

{
  "exercise_equation": "8 + 5",
  "steps": [
    "Escribe 8 + 5 en la pizarra.",
    "Dibuja 8 bolitas y luego dibuja 5 más.",
    "Cuenta todas las bolitas que dibujaste.",
    "Busca ese número entre las alternativas."
  ],
  "choices": [13, 12, 14, 11],
  "correct_index": 0
}

EJEMPLO DE SALIDA PARA SUMA CON LLEVADA:

{
  "exercise_equation": "28 + 15",
  "steps": [
    "Escribe 28 + 15 en la pizarra, uno debajo del otro.",
    "Suma primero los números de la derecha: 8 + 5.",
    "Si pasas de 10, guarda 1 arriba.",
    "Suma los números de la izquierda y agrega el 1 guardado.",
    "Forma tu respuesta y compárala con las alternativas."
  ],
  "choices": [43, 42, 33, 44],
  "correct_index": 0
}

EJEMPLO DE SALIDA PARA RESTA:

{
  "exercise_equation": "32 - 18",
  "steps": [
    "Escribe 32 - 18 en la pizarra, uno debajo del otro.",
    "Mira primero los números de la derecha.",
    "Si el de arriba no alcanza, usa ayuda del número de al lado.",
    "Resta primero la derecha y luego la izquierda.",
    "Forma tu respuesta y búscala entre las alternativas."
  ],
  "choices": [14, 24, 16, 13],
  "correct_index": 0
}

EJEMPLO DE SALIDA PARA MULTIPLICACIÓN:

{
  "exercise_equation": "4 x 3",
  "steps": [
    "Escribe 4 x 3 en la pizarra.",
    "Dibuja 4 grupos con 3 bolitas en cada grupo.",
    "Cuenta todas las bolitas que dibujaste.",
    "Elige la alternativa con ese total."
  ],
  "choices": [12, 10, 14, 16],
  "correct_index": 0
}

EJEMPLO DE SALIDA PARA FRACCIÓN:

{
  "exercise_equation": "Identificar la fracción sombreada",
  "steps": [
    "Dibuja la figura parecida en tu pizarra.",
    "Cuenta en cuántas partes iguales está dividida.",
    "Cuenta cuántas partes están pintadas.",
    "Escribe partes pintadas sobre partes totales.",
    "Busca esa fracción entre las alternativas."
  ],
  "choices": ["1/2", "1/3", "2/3", "3/4"],
  "correct_index": 0
}

Ahora analiza la imagen y devuelve SOLO el JSON pedido.
"""


# Solo se envía el bloque del grado del niño. "Lo usual" sale del programa curricular de
# primaria del Minedu (págs. 237 a 239); los colegios pueden ir más adelante o más atrás.
_LEVELS = {
    1: """- Está en 1ro. Lo usual: contar, sumar y restar hasta 20 y armar grupos de 10.
- Pide dibujar, contar y juntar o tachar. Con números grandes, dibuja barras de 10 y puntos sueltos.
- En vez de llevar o prestar, junta o abre grupos de 10.
- Cada paso: hasta 12 palabras.""",
    2: """- Está en 2do. Lo usual: sumar y restar números de dos cifras, llevar, prestar, doble y mitad.
- Pide escribir la cuenta y separar los grupos de 10 de los sueltos. Usa dibujos si ayudan.
- Cada paso: hasta 15 palabras.""",
    3: """- Está en 3ro. Lo usual: números de tres cifras, multiplicar y dividir. Algunos ya ven fracciones, ecuaciones y ángulos.
- Pide escribir la cuenta y resolverla por partes. Usa dibujos solo si el tema es nuevo.
- Cada paso: hasta 18 palabras.""",
    None: """- No sabemos su grado: está entre 1ro y 3ro. Guíate por la dificultad del ejercicio.
- Usa palabras muy simples y dibujos.
- Cada paso: hasta 15 palabras.""",
}


def _prompt_for(grade: Optional[int]) -> str:
    """El prompt con el nivel del niño. Sin grado se usa el bloque general."""
    return _SYSTEM_PROMPT.replace("<<NIVEL>>", _LEVELS.get(grade, _LEVELS[None]))


# ============================================================
# ALTERNATIVAS
# ============================================================
def _choice_to_text(value) -> str:
    """Texto que verá el niño: 37 -> "37", 2.5 -> "2.5", 2.0 -> "2", "3/4" -> "3/4"."""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    if isinstance(value, (str, int, float)) and not isinstance(value, bool):
        return str(value).strip()
    return ""


def _legacy_int_choices(choices_text: List[str]) -> List[int]:
    """
    "choices" en enteros, para las versiones de la app que no conocen "choices_text".
    Solo es fiel si las 4 alternativas son enteras.
    """
    try:
        return [int(float(c)) for c in choices_text]
    except (ValueError, OverflowError):
        return [1, 2, 3, 4]


def _shuffle_choices(choices_text: List[str], correct_index: int):
    """Mezcla las alternativas y devuelve la nueva posición de la correcta."""
    order = list(range(len(choices_text)))
    random.shuffle(order)
    return [choices_text[i] for i in order], order.index(correct_index)


# ============================================================
# PARSEO DEL JSON GENERADO POR GEMINI
# ============================================================
def _parse_ai_json(text: str):
    """
    Devuelve:
    - equation (str or None)
    - steps (List[str])
    - choices_text (List[str], siempre 4)
    - correct_index (int, posición de la correcta dentro de choices_text)
    """

    equation = None
    steps: List[str] = []
    choices_text: List[str] = []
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
                    choices_text = [_choice_to_text(c) for c in raw_choices]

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
    if len(choices_text) != 4 or not all(choices_text):
        logger.warning("Gemini no devolvió 4 alternativas válidas; se usan las de relleno")
        choices_text = ["1", "2", "3", "4"]
        correct_index = 0

    # Correct_index inválido → corregir
    if correct_index is None or correct_index not in (0, 1, 2, 3):
        logger.warning("Gemini devolvió un correct_index inválido; se usa 0")
        correct_index = 0

    return equation, steps, choices_text, correct_index


# ============================================================
# REGISTRO DE CONSUMO
# ============================================================
def usage_numbers(response) -> dict:
    """Tokens de una respuesta de Gemini. El razonamiento (thoughts) se cobra como salida."""
    u = response.usage_metadata
    if not u:
        return {}
    image = sum(
        d.token_count or 0
        for d in (u.prompt_tokens_details or [])
        if d.modality == types.MediaModality.IMAGE
    )
    return {
        "prompt_tokens": u.prompt_token_count or 0,  # incluye los de la imagen
        "image_tokens": image,
        "thoughts_tokens": u.thoughts_token_count or 0,
        "output_tokens": u.candidates_token_count or 0,
        "cached_tokens": u.cached_content_token_count or 0,
        "total_tokens": u.total_token_count or 0,
    }


def _log_usage(response, ms: int):
    """
    Una línea JSON por llamada, para Cloud Logging. Solo números y el modelo:
    nunca la imagen, el usuario ni el texto del ejercicio.
    Se usa print porque uvicorn no muestra logger.info.
    """
    try:
        print(json.dumps({
            "severity": "INFO",
            "message": "ai_usage",
            "model": GEN_MODEL,
            "thinking_level": GEN_THINKING_LEVEL or "DEFAULT",
            **usage_numbers(response),
            "gemini_ms": ms,
        }), flush=True)
    except Exception:
        logger.warning("No se pudo registrar el consumo de Gemini")


# ============================================================
# LLAMADA PRINCIPAL A GEMINI
# ============================================================
def generate(image_bytes: bytes, mime: str, grade: Optional[int] = None):
    """Llama a Gemini con el prompt (según el grado) y la imagen. Devuelve la respuesta sin procesar."""
    config = types.GenerateContentConfig(response_mime_type="application/json")
    if GEN_THINKING_LEVEL:
        config.thinking_config = types.ThinkingConfig(thinking_level=GEN_THINKING_LEVEL)

    return _client.models.generate_content(
        model=GEN_MODEL,
        contents=[
            types.Content(role="user", parts=[
                types.Part.from_text(text=_prompt_for(grade)),
                types.Part.from_bytes(data=image_bytes, mime_type=mime),
                types.Part.from_text(text="Devuélveme solo el JSON solicitado."),
            ])
        ],
        config=config,
    )


def build_result(text: str):
    """Convierte el JSON del modelo en los 5 campos que espera Unity."""
    equation, steps, choices_text, correct_index = _parse_ai_json(text)

    # En los ejemplos del prompt la correcta va siempre primero: el orden final se decide aquí.
    choices_text, correct_index = _shuffle_choices(choices_text, correct_index)

    return equation, steps, _legacy_int_choices(choices_text), choices_text, correct_index


def analyze_with_gemini(image_bytes: bytes, mime: str, grade: Optional[int] = None):
    """
    grade: 1, 2 o 3; None si no se conoce.
    Devuelve los 5 campos necesarios para Unity:
    exercise_equation, steps, choices, choices_text, correct_index
    """
    if not API_KEY or not _client:
        return (
            None,
            ["Identifica los números.", "Suma o resta con tus deditos."],
            [5, 6, 7, 8],
            ["5", "6", "7", "8"],
            0
        )

    t0 = perf_counter()
    response = generate(image_bytes, mime, grade)
    _log_usage(response, int((perf_counter() - t0) * 1000))

    return build_result((response.text or "").strip())
