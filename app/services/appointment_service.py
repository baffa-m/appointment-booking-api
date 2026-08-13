from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import timedelta
from app.models.appointments import AppointmentStatus, Appointment
from app.models.user import User, UserRole
from app.repositories.appointment_repository import appointment_repository
from app.repositories.provider_repository import provider_reposiotry
from app.repositories.availability_repository import availability_repository
from app.schemas.appointment import AppointmentCreate, AppointmentCancel
from app.models.availability import DayOfWeek


class AppointmentService:
    """
    Handles all business logic for appointment.
    
    - Validate provider existence
    - Validate requested slot falls within provider availability
    - Detect and reject conflicts
    - Enforce valid status transitions
    - Apply role based access rules
    """
    
    async def book(
        self,
        db: AsyncSession,
        client: User,
        data: AppointmentCreate
    ) -> Appointment:
        """Book an appointment with a provider"""
        
        # make sure only users with client profiles can book
        if client.role != UserRole.CLIENT:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only Clients can book appointments"
            )
            
        # the provider must also exist for the appointment to take place
        provider = await provider_reposiotry.get_by_id(db, data.provider_id)
        if not provider:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Provider not Found"
            )
            
        # make sure provider is accepting clients
        if not provider.is_accepting_clients:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This provider is not currently accepting new clients"
            )
            
        # requested time should be within provider availability
        day_name = data.start_time.strftime("%A").lower()
        day_of_week = DayOfWeek(day_name)
        availability = await availability_repository.get_by_provider_and_day(db, data.provider_id, day_of_week)
        if not availability:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Provider has no availabiliity on {day_name.capitalize()}s"
                )
        end_time = data.start_time + timedelta(minutes=provider.session_duration_minutes)
        slot_start_time = data.start_time.time()
        slot_end_time = end_time.time()
        
        if (slot_start_time < availability.start_time or slot_end_time > availability.end_time):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Requested time {slot_start_time} - {slot_end_time} is outside "
                    f"provider availability {availability.start_time} - {availability.end_time}"
                )
            )
            
        # not conflicting confirmed appointment 
        conflict = await appointment_repository.get_conflicting(
            db=db,
            provider_id=data.provider_id,
            start_time=data.start_time,
            end_time=end_time,
        )
        if conflict:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This time slot is already booked. Please choose another"
            )
        
        # create the appointment after all conditions have passed
        appointment = await appointment_repository.create(
            db=db,
            client_id=client.id,
            provider_id=data.provider_id,
            start_time=data.start_time,
            end_time=end_time,
            notes=data.notes
        )
        return appointment
    
    
    async def confirm(
        self,
        db: AsyncSession,
        appointment_id: int,
        provider_user: User,
    ) -> Appointment:
        """"Provider Confirms a pending appointment"""
        
        appointment = await self._get_or_404(db, appointment_id)
        await self._assert_is_provider(appointment, provider_user)
        self._assert_status(appointment, AppointmentStatus.PENDING, "confirm")
        
        # Re-check for conflicts before confirming
        # Another booking may have been confirmed since this was created
        conflict = await appointment_repository.get_conflicting(
            db=db,
            provider_id=appointment.provider_id,
            start_time=appointment.start_time,
            end_time=appointment.end_time,
            exclude_id=appointment.id,
        )
        if conflict:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Another Appointment was confirmed for this slot"
            )
        return await appointment_repository.update_status(
            db, appointment, AppointmentStatus.CONFIRMED
        )
        
    async def cancel(
        self,
        db: AsyncSession,
        appointment_id: int,
        current_user: User,
        data: AppointmentCancel
    ) -> Appointment:
        """Cancel an Appointment. Both Client and Provider can Cancel"""
        appointment = await self._get_or_404(db, appointment_id)
        await self._assert_can_access(db, appointment, current_user)
        
        if appointment.status in (
            AppointmentStatus.CANCELLED,
            AppointmentStatus.COMPLETED
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot Cancel an appointmetn with status: {appointment.status}"
            )
            
        return await appointment_repository.update_status(
            db=db,
            appointment=appointment,
            status=AppointmentStatus.CANCELLED,
            cancellation_reason=data.cancellation_reason
        )
        
    async def complete(
        self,
        db: AsyncSession,
        appointment_id: int,
        provider_user: User
    ) -> Appointment:
        """provider marks an appointment as completed"""
        
        appointment = await self._get_or_404(db, appointment_id)
        await self._assert_is_provider(appointment, provider_user)
        self._assert_status(appointment, AppointmentStatus.CONFIRMED, "complete")
        
        return await appointment_repository.update_status(
            db, appointment, AppointmentStatus.COMPLETED
        )
        
        
    # Helper methodss
    
    async def _get_or_404(
        self,
        db: AsyncSession,
        appointment_id: int,
    ) -> Appointment:
        appointment = await appointment_repository.get_by_id(db, appointment_id)
        if not appointment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Appointment {appointment_id} not found"
            )
        return appointment
    
    async def _assert_is_provider(
        self,
        appointment: Appointment,
        user: User
    ) -> None:
        """Verify if the user is the provider for the appointment"""
        provider = appointment.provider
        if provider.user_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not the provider for this appointment"
            )
            
    
    async def _assert_can_access(
        self,
        db: AsyncSession,
        appointment: Appointment,
        user: User
    ) -> None:
        """Verify wether the user is either client or provider of the appointment"""
        
        is_client = appointment.client_id == user.id
        is_provider = appointment.provider_id == user.id
        
        if not is_client and not is_provider:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have access to this appointment"
            )
        
    def _assert_status(
        self,
        appointment: Appointment,
        required: AppointmentStatus,
        action: str,
    ) -> None:
        """Verify the appointment is in the required status for an action"""
        if appointment.status != required:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Cannot {action} an appointment with status"
                )
            )
            
            
            
appointment_service = AppointmentService()