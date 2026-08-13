from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from sqlalchemy.orm import selectinload
from datetime import datetime
from app.models.appointments import AppointmentStatus, Appointment



class AppointmentRepository:
    """Handles all db operations for the appointment modal """
    
    async def get_by_id(
        self,
        db: AsyncSession,
        appointment_id: int,
    ) -> Appointment | None:
        """ Fetch by id """
        result = await db.execute(
            select(Appointment)
            .where(Appointment.id == appointment_id)
            .options(
                selectinload(Appointment.client),
                selectinload(Appointment.provider)
            )
        )
        
        return result.scalar_one_or_none()
    
    
    async def get_conflicting(
        self,
        db: AsyncSession,
        provider_id: int,
        start_time: datetime,
        end_time: datetime,
        exclude_id: int | None = None,
    ) -> Appointment | None:
        """Find a confirmed appoitment that overlaps the given time
        Overlap condition: existing_start < new_end AND existing_end > new_start
        This is the standard interval overlap formula.
        """
        
        conditions = [
            Appointment.provider_id == provider_id,
            Appointment.status == AppointmentStatus.CONFIRMED,
            Appointment.start_time < end_time,
            Appointment.end_time > start_time
        ]
        
        if exclude_id: 
            conditions.append(Appointment.id != exclude_id)
            
        result = await db.execute(
            select(Appointment).where(and_(*conditions))
        )
        return result.scalar_one_or_none()
        
        
    async def get_client_appointments(
        self,
        db: AsyncSession,
        client_id: int,
        status: AppointmentStatus | None = None,
    ) -> list[Appointment]:
        """Fetch all Appointments for a given client"""
        
        conditions = [Appointment.client_id == client_id]
        
        if status:
            conditions.append(Appointment.status == status)
        
        result = await db.execute(
            select(Appointment)
            .where(and_(*conditions))
            .options(selectinload(Appointment.provider))
            .order_by(Appointment.start_time.desc())
        )
        
        return result.scalars().all()
    
    
    async def get_provider_appointments(
        self,
        db: AsyncSession,
        provider_id: int,
        status: AppointmentStatus | None = None,
    ) -> list[Appointment]:
        """Fetch all Appointments for a given client"""
        
        conditions = [Appointment.provider_id == provider_id]
        
        if status:
            conditions.append(Appointment.status == status)
        
        result = await db.execute(
            select(Appointment)
            .where(and_(*conditions))
            .options(selectinload(Appointment.client))
            .order_by(Appointment.start_time.asc())
        )
        
        return result.scalars().all()
    
    async def create(
        self,
        db: AsyncSession,
        client_id: int,
        provider_id: int,
        start_time: datetime,
        end_time: datetime,
        notes: str | None
    ) -> Appointment:
        """Create a new appointment"""
        
        appointment = Appointment(
            client_id = client_id,
            provider_id = provider_id,
            start_time = start_time,
            end_time = end_time,
            status = AppointmentStatus.PENDING,
            notes = notes
        )
        
        db.add(appointment)
        await db.flush()
        await db.refresh(appointment)
        return appointment
    
    
    async def update_status(
        self,
        db: AsyncSession,
        appointment: Appointment,
        status: AppointmentStatus,
        cancellation_reason: str | None = None
    ) -> Appointment:
        """Update and appointment or cancel """
        
        appointment.status = status
        if cancellation_reason:
            appointment.cancellation_reason = cancellation_reason
            
        await db.flush()
        await db.refresh(appointment)
        return appointment
    
    
appointment_repository = AppointmentRepository()