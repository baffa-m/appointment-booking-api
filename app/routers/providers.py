from fastapi import APIRouter, HTTPException, status, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db
from app.repositories.provider_repository import provider_repository
from app.core.dependencies import get_current_user, require_provider
from app.models import User, UserRole
from app.schemas.provider import ProviderCreate, ProviderResponse, ProviderUpdate

router = APIRouter(prefix="/providers", tags=["providers"])

@router.post("/me", response_model=ProviderResponse, status_code=status.HTTP_201_CREATED)
async def create_provider_profile(
    data: ProviderCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> ProviderResponse:
    if current_user.role != UserRole.PROVIDER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Users with provider role can create provider profile"
        )
    provider = await provider_repository.create(
        db=db,
        user_id=current_user.id,
        specialty=data.specialty,
        bio=data.bio,
        years_of_experience=data.years_of_experience,
        session_duration_minutes=data.session_duration_minutes,
        price_per_session=data.price_per_session
    )
    provider = await provider_repository.get_by_id(db, provider.id)
    return ProviderResponse.model_validate(provider)

@router.get("/me", response_model=ProviderResponse)
async def get_my_provider_profile(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_provider),
) -> ProviderResponse:
    provider = await provider_repository.get_by_user_id(db, current_user.id)
    if not provider:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider profile not found"
        )
    return ProviderResponse.model_validate(provider)


@router.patch("/me", response_model=ProviderResponse)
async def update_my_provider_profile(
    data: ProviderUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_provider),
) -> ProviderResponse:
    provider = await provider_repository.get_by_user_id(db, current_user.id)
    if not provider:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider Profile not found"
        )
    provider = await provider_repository.update(
        db=db,
        provider=provider,
        data=data.model_dump(exclude_none=True)
    )
    provider = await provider_repository.get_by_id(db, provider.id)
    return ProviderResponse.model_validate(provider)

router.get("/{provider_id}", response_model=ProviderResponse)
async def get_provider(provider_id: int, db: AsyncSession = Depends(get_db)) -> ProviderResponse:
    provider = await provider_repository.get_by_id(db, provider_id)
    if not provider:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider Profile not found"
        )
    return ProviderResponse.model_validate(provider)

@router.get("", response_model=list[ProviderResponse])
async def list_providers(
    skip: int = 0,
    limit: int = 20,
    db: AsyncSession = Depends(get_db)
) -> list[ProviderResponse]:
    providers = await provider_repository.get_all(db, skip=skip, limit=limit)
    return [ProviderResponse.model_validate(p) for p in providers]