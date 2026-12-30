from pydantic import BaseModel, Field

class SpeakIn(BaseModel):
    text: str = Field(..., min_length=1, max_length=300)  # un paso, tal como se ve en la pizarra
