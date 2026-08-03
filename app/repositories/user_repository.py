from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.user import User, UserRole

class UserRepository:
    """Handles all database operations for the User model """
    
    async def get_user_by_id(self, db: AsyncSession, user_id: int) -> User | None:
        """fetch use by id"""
        return await db.get(User, user_id)
    
    async def get_by_email(self, db: AsyncSession, email: str) -> User | None:
        """Fetch User by Email"""
        result = await db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()
    
    async def email_exists(self, db: AsyncSession, email: str) -> bool:
        """check if an email already exists"""
        user = await self.get_by_email(db, email)
        return user is not None
    
    async def create(
        self,
        db: AsyncSession,
        email: str,
        full_name: str,
        password_hash: str,
        role: UserRole = UserRole.CLIENT
    ) -> User:
        """Create new user"""
        user = User(
            email=email,
            full_name=full_name,
            password_hash=password_hash,
            role=role
        )
        db.add(user)
        await db.flush()
        await db.refresh(user)
        return user
    
user_repository = UserRepository()