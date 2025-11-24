from pydantic import BaseModel
from typing import List, Optional

class AnalyzeOut(BaseModel):
    request_id: str                 # id único de la petición
    steps: List[str]                # pasos para resolver el ejercicio
    choices: List[int]              # SIEMPRE 4 alternativas
    correct_index: int              # índice correcto (0,1,2,3)
    duration_ms: int                # duración en milisegundos
    uid: Optional[str] = None       # id del usuario que hizo la petición
    source_scene: Optional[str] = None  # fuente de la imagen
    exercise_equation: Optional[str] = None  # devuelve la ecuación limpia de la foto
