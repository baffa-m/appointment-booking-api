from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import date
from app.db.session import get_db
from app.schemas.availability import AvailabilityCreate, AvailabilityResponse, SlotResponse
from app.repositories.availability_repository import availability_repository
from app.repositories.provider_repository import provider_repository
from app.core.dependencies import require_provider
from app.models.user import User
from app.models.availability import DayOfWeek
from app.services.slot_service import slot_service


router = APIRouter(tags=["availability"])


@router.post(
    "/providers/me/availability",
    response_model=AvailabilityResponse,
    status_code=status.HTTP_201_CREATED,
)
async def set_availability(
    data: AvailabilityCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_provider)
) -> AvailabilityResponse:
    """
    Set availability for a specific day of the week.
    One schedule per day — replaces existing if already set.
    """
    provider = await provider_repository.get_by_user_id(db, current_user.id)
    if not provider:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Proivdier profile not found"
        )
        
    # Replace existing availability for this day if it exists
    existing = await availability_repository.get_by_provider_and_day(db, provider.id, data.day_of_week)
    if existing:
        existing.start_time = data.start_time
        existing.end_time = data.end_time
        await db.flush()
        await db.refresh(existing)
        return AvailabilityResponse.model_validate(existing)
    
    availability = await availability_repository.create(
        db=db,
        provider_id=provider.id,
        day_of_week=data.day_of_week,
        start_time=data.start_time,
        end_time=data.end_time
    )
    return AvailabilityResponse.model_validate(availability)
    
    
@router.get(
    "/providers/me/availability",
    response_model=list[AvailabilityResponse]
)
async def get_my_availability(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_provider)
) -> list[AvailabilityResponse]:
    """Get the current provider's full weekly schedule"""
    
    provider = await provider_repository.get_by_user_id(db, current_user.id)
    if not provider:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider not founf"
        )
    schedules = await availability_repository.get_all_for_provider(db, provider.id)
    return [AvailabilityResponse.model_validate(s) for s in schedules]


@router.get(
    "/providers/{provider_id}/slots",
    response_model=list[SlotResponse]
)
async def get_available_slots(
    provider_id: int,
    date: date,
    db: AsyncSession = Depends(get_db)
) -> list[SlotResponse]:
    """
    Get all bookable slots for a provider on a specific date.
    No auth required — clients use this to browse availability.

    Query param: ?date=2026-08-03
    """
    provider = await provider_repository.get_by_id(db, provider_id)
    if not provider: 
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                            detail="Provider not found")
    #Get the day name from the date
    day_name = date.strftime("%A").lower()
    try:
        day_of_week = DayOfWeek(day_name)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid day: {day_name}"
        )
    availability = await availability_repository.get_by_provider_and_day(db, provider_id, day_of_week)
    if not availability:
        return[] # Providdr has no schedules for the chosen day
    
    appointments = await availability_repository.get_appointments_for_date(db, provider_id, date)
    
    slots = slot_service.generate_slots(
        availability= availability,
        appointments=appointments,
        target_date=date,
        session_duration_minutes=provider.session_duration_minutes
    )
    return slots