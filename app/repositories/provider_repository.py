from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.models.provider import Provider
from app.models.user import User

class ProviderRepository:
    
    async def get_by_id(self, db: AsyncSession, provider_id: int) -> Provider | None:
        result = await db.execute(
            select(Provider).where(Provider.id == provider_id)
            .options(selectinload(Provider.user))
        )
        
        return result.scalar_one_or_none()
    
    
    async def get_by_user_id(self, db: AsyncSession, user_id: int) -> Provider | None:
        result = await db.execute(
            select(Provider).where(Provider.user_id == user_id)
            .options(selectinload(Provider.user))
        )
        return result.scalar_one_or_none()
    
    async def get_all(
        self,
        db: AsyncSession,
        skip: int = 0,
        limit: int = 20,
    ) -> list[Provider]:
        """Fetch all active providers"""
        result = await db.execute(
            select(Provider)
            .where(Provider.is_accepting_clients == True)
            .options(selectinload(Provider.user))
            .offset(skip)
            .limit(limit)
        )
        
        return result.scalars().all()
    
    
    async def create(
        self,
        db: AsyncSession,
        user_id: int,
        specialty: str,
        bio: str | None,
        years_of_experience: int,
        session_duration_minutes: int,
        price_per_session: int 
    ) -> Provider:
        provider = Provider(
            user_id=user_id,
            specialty=specialty,
            bio=bio,
            years_of_experience=years_of_experience,
            session_duration_minutes=session_duration_minutes,
            price_per_session=price_per_session
        )
        db.add(provider)
        await db.flush()
        await db.refresh(provider)
        return provider
    

    async def update(
        self,
        db: AsyncSession,
        provider: Provider,
        data: dict
    ) -> Provider:
        for field, value in data.items():
            if value is not None:
                setattr(provider, field, value)
        await db.flush()
        await db.refresh(provider)
        return provider
        
provider_reposiotry = ProviderRepository()