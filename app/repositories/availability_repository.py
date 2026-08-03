from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.availability import Availability, DayOfWeek
from app.models.appointments import Appointment, AppointmentStatus
from datetime import date, datetime


class AvailabilityRepository:
    
    async def get_by_provider_and_day(
        self, 
        db: AsyncSession,
        provider_id: int,
        day_of_week: DayOfWeek
    ) -> Availability | None:
        result = await db.execute(
            select(Availability).where(
                Availability.provider_id == provider_id,
                Availability.day_of_week == day_of_week,
            )
        )
        return result.scalar_one_or_none()
    
    
    async def get_all_for_provider(
        self,
        db: AsyncSession,
        provider_id: int,
    ) -> list[Availability]:
        result = await db.execute(
            select(Availability).where(
                Availability.provider_id == provider_id
            )
        )
        return result.scalars().all()
    
    
    async def create(
        self,
        db: AsyncSession,
        provider_id: int,
        day_of_week: DayOfWeek,
        start_time,
        end_time,
    ) -> Availability:
        availability = Availability(
            provider_id = provider_id,
            day_of_week = day_of_week,
            start_time = start_time,
            end_time = end_time
        )
        db.add(availability)
        await db.flush()
        await db.refresh(availability)
        return availability
    
    
    async def get_appointments_for_date(
        self,
        db: AsyncSession,
        provider_id: int,
        target_date: date
    ) -> list[Appointment]:
        """Fetch all confirmed appointments for a provider on a specific date"""
        day_start = datetime.combine(target_date, datetime.min.time())
        day_end = datetime.combine(target_date, datetime.max.time())
        result = await db.execute(
            select(Appointment).where(
                Appointment.provider_id == provider_id,
                Appointment.start_time >= day_start,
                Appointment.end_time <= day_end,
                Appointment.status != AppointmentStatus.CANCELLED
            )
        )
        
        return result.scalars().all()
    
    
availability_repository = AvailabilityRepository()