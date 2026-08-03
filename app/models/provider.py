from sqlalchemy import String, Integer, Text, ForeignKey, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.session import Base
from app.models.user import User


class Provider(Base):
    __tablename__ = "providers"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True
    )
    
    specialty: Mapped[str] = mapped_column(String(255), nullable=False)
    bio: Mapped[str | None] = mapped_column(Text, nullable=True)
    years_of_experience: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    session_duration_minutes: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    price_per_session: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    is_accepting_clients: Mapped[bool] = mapped_column(default=True, nullable=False)
    
    
    # relationships
    user: Mapped["User"] = relationship("User", back_populates="provider")
    appointments: Mapped[list["Appointment"]] = relationship("Appointment", back_populates="provider", cascade="all, delete-orphan")
    availability: Mapped[list["Availability"]] = relationship("Availability", back_populates="provider", cascade="all, delete-orphan")