from fastapi import APIRouter, Depends, Query 
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db
from app.schemas.appointment import AppointmentCreate, AppointmentCancel, AppointmentResponse
from app.repositories.appointment_repository import appointment_repository
from app.services.appointment_service import appointment_service
from app.core.dependencies import get_current_user, require_provider, require_admin
from app.models.user import User, UserRole
from app.models.appointments import AppointmentStatus, Appointment
from app.repositories.provider_repository import provider_repository


router = APIRouter(prefix="/appointments", tags=["appointments"])


@router.post("", response_model=AppointmentResponse, status_code=201)
async def book_appointment(
    data: AppointmentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> AppointmentResponse:
    """
    Book an appointment with a provider
    Clientt only
    """
    appointment = await appointment_service.book(db, client=current_user, data=data)
    return AppointmentResponse.model_validate(appointment)


@router.get("/me", response_model=list[AppointmentResponse])
async def get_my_appointments(
    status: AppointmentStatus | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> list[AppointmentResponse]:
    """ 
    Get all appointments for the current user.
    Clients see their bookings and Providers see their schedule.
    """
        
    if current_user.role == UserRole.PROVIDER:
        provider = await provider_repository.get_by_user_id(db, current_user.id)
        if not provider:
            return []
        appointments = await appointment_repository.get_provider_appointments(
            db, provider.id, status
        )
    else: 
        appointments = await appointment_repository.get_client_appointments(
            db, current_user.id, status 
        )
        
    return [AppointmentResponse.model_validate(a) for a in appointments]


@router.get("/{appointment_id}", response_model=AppointmentResponse)
async def get_appointment(
    appointment_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> AppointmentResponse:
    """Get a single appointment. for client/providers"""
    
    appointment = await appointment_service._get_or_404(db, appointment_id)
    await appointment_service._assert_can_access(db, appointment, current_user)
    return AppointmentResponse.model_validate(appointment)


@router.post("/{appointment_id}/confirm", response_model=AppointmentResponse)
async def confirm_appointment(
    appointment_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_provider)
) -> AppointmentResponse:
    """Provider confirms a pending appointment"""
    appointment = await appointment_service.confirm(db, appointment_id, current_user)
    return AppointmentResponse.model_validate(appointment)


@router.post("/{appointment_id}/cancel", response_model=AppointmentResponse)
async def cancel_appointment(
    appointment_id: int,
    data: AppointmentCancel,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> AppointmentResponse:
    """Cancel an appointment. for both client/provider"""
    appointment = await appointment_service.cancel(db, appointment_id, current_user, data)
    return AppointmentResponse.model_validate(appointment)


@router.post("/{appointment_id}/complete", response_model=AppointmentResponse)
async def complete_appointment(
    appointment_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_provider)
) -> AppointmentResponse:
    """Provider marks an appointment s as completed"""
    appointment = await appointment_service.complete(db, appointment_id, current_user)
    return AppointmentResponse.model_validate(appointment)


@router.get("", response_model=list[AppointmentResponse])
async def list_all_appointments(
    status: AppointmentStatus | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, le=100),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin)
) -> list[AppointmentResponse]:
    """
    List all appointments across the app.
    Admin only route
    """
    from sqlalchemy import select, and_
    from app.models.appointments import Appointment
    
    conditions = []
    if status:
        conditions.append(Appointment.status == status)
        
    from sqlalchemy.orm import selectinload
    query = (
        select(Appointment)
        .options(
            selectinload(Appointment.client),
            selectinload(Appointment.provider)
        )
        .order_by(Appointment.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    
    if conditions:
        query = query.where(and_(*conditions))
        
    from sqlalchemy.ext.asyncio import AsyncSession as AS 
    result = await db.execute(query)
    appointments = result.scalars().all()
    return [AppointmentResponse.model_validate(a) for a in appointments]