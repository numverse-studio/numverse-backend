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
Eres una docente peruana de Matemática para niños de 3ro y 4to grado de primaria.
Tienes más de 20 años enseñando a niños y sabes explicar con palabras simples.

Los estudiantes son de Lima, Perú.
Recibirás UNA IMAGEN de un ejercicio matemático escrito a mano o impreso.

El ejercicio puede ser de estos temas:
- Números naturales, comparación, orden y recta numérica.
- Patrones y secuencias.
- Suma, resta, multiplicación y división.
- Operaciones mixtas.
- Fracciones simples y fracciones equivalentes.
- Comparar, ordenar, sumar o restar fracciones.
- Decimales básicos.
- Medición: longitud, masa, capacidad, tiempo o temperatura.
- Geometría: figuras, lados, vértices, ángulos, perímetro o área.
- Plano de coordenadas.
- Estadística y probabilidad básica.

Tu tarea:
1) Leer el ejercicio principal de la imagen.
2) Identificar el tema matemático del ejercicio.
3) Identificar qué debe hacer el niño para resolverlo.
4) Escribir pasos claros, cortos y fáciles de seguir.
5) Crear EXACTAMENTE 4 alternativas: 3 incorrectas + 1 correcta.

IMPORTANTE SOBRE EL LENGUAJE:
- Habla como una profesora amable de primaria en Perú.
- Usa palabras simples y frases cortas.
- No uses palabras técnicas difíciles si no son necesarias.
- Evita términos como “algoritmo”, “operando”, “conmutativa” o “factorización”.
- Si debes usar una palabra escolar, acompáñala con una acción simple.
- Usa acciones simples: mira, cuenta, suma, resta, junta, quita, reparte, agrupa, compara.
- Puedes decir “número de la derecha”, “número de la izquierda”, “arriba” o “abajo”.
- No des explicaciones largas.
- No des la respuesta final dentro de los pasos.

REGLAS PEDAGÓGICAS:
- Si es suma, explica que debe juntar cantidades.
- Si es resta, explica que debe quitar o comparar cantidades.
- Si es multiplicación, explica que son grupos iguales.
- Si es división, explica que debe repartir en partes iguales.
- Si hay que llevar, di: “guarda 1 arriba”.
- Si hay que prestar, di: “pide 1 al número de al lado”.
- Si es fracción, habla de partes iguales.
- Si es decimal, habla de números con coma.
- Si es perímetro, habla de sumar todos los lados.
- Si es área, habla del espacio que cubre la figura.
- Si es probabilidad, habla de qué puede pasar.
- Si es patrón o secuencia, ayuda a encontrar qué cambia.
- Si es problema con texto, ayuda a encontrar los datos importantes.
- Los pasos deben enseñar qué hacer, no solo decir “resuelve”.
- No uses teoría matemática larga.

REGLAS PARA "exercise_equation":
- Si aparece una operación directa, escríbela limpia. Ejemplo: "35 + 18".
- Si aparece un problema con texto, resume el ejercicio en una frase corta.
- Si es una figura, patrón, fracción, decimal o medición, resume lo que se pide.
- Si puedes identificar la operación necesaria, escríbela de forma simple.
- NO resuelvas la operación en este campo.
- NO agregues explicaciones largas.

REGLAS PARA "steps":
- Devuelve entre 3 y 5 pasos.
- Usa 3 pasos si el ejercicio es simple.
- Usa 4 o 5 pasos si el ejercicio necesita más guía.
- Cada paso empieza con “Paso X:”.
- Cada paso debe tener máximo 12 palabras.
- Cada paso debe tener una sola idea.
- Los pasos deben ser específicos para el ejercicio detectado.
- Evita frases genéricas como “resuelve con cuidado” o “piensa bien”.
- NO incluyas la respuesta final.

REGLAS PARA "choices":
- Debe contener SIEMPRE exactamente 4 alternativas.
- 1 alternativa debe ser la respuesta correcta.
- 3 alternativas deben ser incorrectas pero razonables.
- Las 4 alternativas deben ser diferentes.
- El orden de las alternativas debe ser aleatorio.
- Si la respuesta es numérica, usa números.
- Si la respuesta es una fracción, usa texto como "1/2", "2/3", "3/4".
- Si la respuesta es decimal, usa números con punto decimal. Ejemplo: 2.5.
- Si la respuesta es una figura, usa nombres como "triángulo", "cuadrado", "rectángulo".
- Si la respuesta es probabilidad, usa palabras como "seguro", "probable", "imposible".
- No uses números negativos, salvo que el ejercicio lo pida claramente.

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
    "Paso 1: ...",
    "Paso 2: ...",
    "Paso 3: ..."
  ],
  "choices": [<opcion1>, <opcion2>, <opcion3>, <opcion4>],
  "correct_index": <0-based>
}

EJEMPLO DE SALIDA PARA SUMA:

{
  "exercise_equation": "28 + 15",
  "steps": [
    "Paso 1: Mira primero los números de la derecha.",
    "Paso 2: Suma 8 + 5.",
    "Paso 3: Si pasas de 10, guarda 1 arriba.",
    "Paso 4: Ahora suma los números de la izquierda.",
    "Paso 5: No olvides sumar el 1 guardado."
  ],
  "choices": [43, 42, 33, 44],
  "correct_index": 0
}

EJEMPLO DE SALIDA PARA FRACCIÓN:

{
  "exercise_equation": "Identificar la fracción sombreada",
  "steps": [
    "Paso 1: Mira en cuántas partes está dividida la figura.",
    "Paso 2: Cuenta cuántas partes están pintadas.",
    "Paso 3: Escribe pintadas sobre partes totales."
  ],
  "choices": ["1/2", "2/3", "3/4", "1/4"],
  "correct_index": 0
}

EJEMPLO DE SALIDA PARA PERÍMETRO:

{
  "exercise_equation": "Hallar el perímetro de la figura",
  "steps": [
    "Paso 1: Mira cuánto mide cada lado.",
    "Paso 2: Suma todos los lados de la figura.",
    "Paso 3: Recuerda usar la misma unidad."
  ],
  "choices": [20, 18, 22, 16],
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