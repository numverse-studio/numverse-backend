from pydantic import BaseModel, Field, validator
from typing import List, Optional, Literal

AvatarLiteral = Literal["boy", "girl"]

class ProfileDTO(BaseModel):
    user_id: str = Field(..., min_length=6)
    avatar: Optional[AvatarLiteral] = None
    grade: Optional[int] = Field(None, description="1, 2 o 3")
    topics_enabled: List[str] = Field(default_factory=list)

    @validator("grade")
    def _check_grade(cls, v):
        if v is None:
            return v
        if v not in (1, 2, 3):
            raise ValueError("grade debe ser 1, 2 o 3")
        return v

class ProfileGetResponse(ProfileDTO):
    pass

class ProfileUpsertRequest(ProfileDTO):
    """
    Upsert parcial: envía solo los campos que quieras actualizar.
    user_id obligatorio para direccionar el doc.
    """
    pass