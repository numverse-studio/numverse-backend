from pydantic import BaseModel
from typing import List, Optional

class AnalyzeOut(BaseModel):
    request_id: str                 # id único de la petición
    steps: List[str]                # pasos para resolver el ejercicio
    choices: List[int]              # versión en enteros, solo para apps anteriores a choices_text
    choices_text: List[str]         # SIEMPRE 4 alternativas, tal como se muestran ("37", "3/4", "2.5", "triángulo")
    correct_index: int              # índice correcto (0,1,2,3), igual para choices y choices_text
    duration_ms: int                # duración en milisegundos
    uid: Optional[str] = None       # id del usuario que hizo la petición
    source_scene: Optional[str] = None  # fuente de la imagen
    exercise_equation: Optional[str] = None  # devuelve la ecuación limpia de la foto
