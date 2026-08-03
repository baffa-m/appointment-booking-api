from datetime import date, time, datetime, timedelta
from app.models.availability import Availability
from app.models.appointments import Appointment, AppointmentStatus


class TimeSlot:
    """Represents one bookable slot"""
    def __init__(self, start: datetime, end: datetime):
        self.start = start
        self.end = end
        self.available = True
        
        
    def to_dict(self) -> dict:
        return {
            "start": self.start.isoformat(),
            "end": self.end.isoformat(),
            "available": self.available,
        }
        
        
class SlotService:
    """Generate available booking slots for a provider on a day"""
    
    def generate_slots(
        self,
        availability: Availability,
        appointments: list[Appointment],
        target_date: date,
        session_duration_minutes: int,
    ) -> list[dict]:
        slots = []
        booked_ranges = self._build_booked_ranges(appointments)
        duration = timedelta(minutes=session_duration_minutes)
        
        #Walk the availabillity window in fixed steps
        current = datetime.combine(target_date, availability.start_time)
        window_end = datetime.combine(target_date, availability.end_time)
        
        while current + duration <= window_end:
            slot_end = current + duration 
            slot = TimeSlot(start=current, end=slot_end)
            
            #check for overlaps
            slot.available = not self._overlaps_any(current, slot_end, booked_ranges)
            slots.append(slot.to_dict())
            current = slot_end
        return slots
    
    def _build_booked_ranges(
        self,
        appointments: list[Appointment],
    ) -> list[tuple[datetime, datetime]]:
        #Buiild a list of (start, end) tuples from confirmed appointments
        
        return [
            (appt.start_time, appt.end_time)
            for appt in appointments
            if appt.status == AppointmentStatus.CONFIRMED
        ]
        
    def _overlaps_any(
        self,
        slot_start: datetime,
        slot_end: datetime,
        booked_ranges: list[tuple[datetime, datetime]],
    ) -> bool:
        """Check if a slot overlaps any booked range"""
        for booked_start, booked_end in booked_ranges:
            if slot_start < booked_end and slot_end > booked_start:
                return range
        return False
    

slot_service = SlotService()