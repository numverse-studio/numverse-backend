"""
Modo de prueba: responde con ejemplos fijos, sin llamar a Gemini ni gastar tokens.

Se activa con AI_TEST_UIDS, la lista de cuentas (UID de Firebase) que lo usan:
- vacía: apagado (por defecto).
- "uid1" o "uid1;uid2": solo esas cuentas. Las demás siguen usando Gemini.
- "*": todas las cuentas. Solo funciona en local; en Cloud Run se ignora.
"""
from itertools import cycle
import json, logging, os

from app.config import settings
from app.services.ai_service import build_result

logger = logging.getLogger(__name__)

# Cloud Run define K_SERVICE por su cuenta y no permite cambiarla
_IN_CLOUD_RUN = bool(os.getenv("K_SERVICE"))

if "*" in settings.AI_TEST_UIDS and _IN_CLOUD_RUN:
    logger.warning("AI_TEST_UIDS=* se ignora en Cloud Run: indica las cuentas una por una")

# Mismo formato que devuelve Gemini, para pasar por el mismo procesamiento.
_EXAMPLES = [
    {   # enteros
        "exercise_equation": "[PRUEBA] 24 + 13",
        "steps": [
            "Escribe 24 + 13 en la pizarra, uno debajo del otro.",
            "Suma los números de la derecha: 4 + 3.",
            "Suma los números de la izquierda: 2 + 1.",
            "Forma tu respuesta y búscala entre las alternativas.",
        ],
        "choices": [37, 36, 47, 27],
        "correct_index": 0,
    },
    {   # fracciones
        "exercise_equation": "[PRUEBA] 1/2 + 1/4",
        "steps": [
            "Dibuja un círculo y divídelo en 4 partes iguales.",
            "Pinta la mitad del círculo.",
            "Pinta una parte más.",
            "Cuenta las partes pintadas y busca esa fracción.",
        ],
        "choices": ["3/4", "2/6", "1/4", "2/4"],
        "correct_index": 0,
    },
    {   # decimales
        "exercise_equation": "[PRUEBA] 1.5 + 1",
        "steps": [
            "Escribe 1.5 + 1 en la pizarra.",
            "Junta los números que están antes del punto.",
            "Copia el número que está después del punto.",
        ],
        "choices": [2.5, 2.0, 3.5, 1.6],
        "correct_index": 0,
    },
    {   # texto
        "exercise_equation": "[PRUEBA] ¿Qué figura tiene 3 lados?",
        "steps": [
            "Dibuja en la pizarra las figuras que conoces.",
            "Cuenta los lados de cada figura.",
            "Encierra la figura que tiene 3 lados.",
        ],
        "choices": ["triángulo", "cuadrado", "círculo", "rectángulo"],
        "correct_index": 0,
    },
    {   # foto ilegible
        "exercise_equation": "[PRUEBA] No se pudo leer claramente el ejercicio",
        "steps": [
            "Pon la hoja en un lugar con más luz.",
            "Acerca la cámara a la hoja.",
            "Toma la foto otra vez.",
        ],
        "choices": ["Intentar otra vez", "Acercar la cámara", "Mejorar la luz", "Centrar la hoja"],
        "correct_index": 0,
    },
]
_next_example = cycle(_EXAMPLES)


def is_test_user(uid: str) -> bool:
    if uid in settings.AI_TEST_UIDS:
        return True
    return "*" in settings.AI_TEST_UIDS and not _IN_CLOUD_RUN


def analyze_test():
    """Devuelve los mismos 5 campos que analyze_with_gemini, con el siguiente ejemplo de la lista."""
    print(json.dumps({"severity": "INFO", "message": "ai_test_mode"}), flush=True)
    return build_result(json.dumps(next(_next_example)))
