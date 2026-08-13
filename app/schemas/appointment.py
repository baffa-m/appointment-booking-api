from pydantic import BaseModel, Field, model_validator
from datetime import datetime, timezone
from app.models.appointments import AppointmentStatus



class AppointmentCreate(BaseModel):
    """Schema for booking a new appointment."""
    provider_id: int = Field(gt=0)
    start_time: datetime
    notes: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def must_be_future(self) -> "AppointmentCreate":
        start = self.start_time
        if start.tzinfo is not None:
            start = start.astimezone(timezone.utc).replace(tzinfo=None)
            
        if start <= datetime.utcnow():
            raise ValueError("Appointment must be scheduled in the future")
        return self

class AppointmentCancel(BaseModel):
    cancellation_reason: str = Field(min_length=5, max_length=500)
    
    
class AppointmentResponse(BaseModel):
    id: int 
    provider_id: int
    client_id: int
    start_time: datetime
    end_time: datetime
    status: AppointmentStatus
    notes: str | None 
    cancellation_reason: str | None
    created_at: datetime
    
    model_config = {"from_attributes": True}