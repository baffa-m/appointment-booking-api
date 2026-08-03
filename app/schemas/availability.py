from pydantic import BaseModel, model_validator
from datetime import time 
from app.models.availability import DayOfWeek



class AvailabilityCreate(BaseModel):
    day_of_week: DayOfWeek
    start_time: time 
    end_time: time
    
    @model_validator(mode="after")
    def end_after_start(self) -> "AvailabilityCreate":
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        return self
    
    
class AvailabilityResponse(BaseModel):
    id: int
    day_of_week: DayOfWeek
    start_time: time
    end_time: time
    
    model_config = {"from_attributes": True}
    
    
class SlotResponse(BaseModel):
    start: str
    end: str
    available: bool