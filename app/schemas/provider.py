from pydantic import BaseModel, Field
from app.schemas.user import UserResponse

class ProviderCreate(BaseModel):
    specialty: str = Field(min_length=2, max_length=255)
    bio: str | None = Field(default=None, max_length=1000)
    years_of_experience: int = Field(default=0, ge=0, le=50)
    session_duration_minutes: int = Field(default=60, ge=15, le=480)
    price_per_session: float = Field(gt=0)
    
class ProviderUpdate(BaseModel):
    specialty: str | None = Field(default=None, min_length=2, max_length=255)
    bio: str | None = Field(default=None, max_length=1000)
    years_of_experience: int | None = Field(default=None, ge=0, le=50)
    session_duration_minutes: int | None = Field(default=None, ge=15, le=480)
    price_per_session: float | None = Field(default=None, gt=0)
    is_accepting_clients: bool | None = None
    
    
class ProviderResponse(BaseModel):
    id: int
    specialty: str
    bio: str | None
    years_of_experience: int
    session_duration_minutes: int
    price_per_session: float
    is_accepting_clients: bool
    user: UserResponse
    
    model_config = {"from_attributes": True}