from pydantic import BaseModel, Field
from typing import List, Optional

class ProfileIn(BaseModel):
    user_id: str
    display_name: Optional[str] = None
    grade: int = Field(ge=1, le=3)
    topics_enabled: List[str] = ["addition", "subtraction"]

class ProfileOut(ProfileIn):
    pass
