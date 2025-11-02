from pydantic import BaseModel
from typing import List, Optional

class AnalyzeOut(BaseModel):
    request_id: str
    steps: List[str]
    duration_ms: int
    uid: Optional[str] = None
    source_scene: Optional[str] = None