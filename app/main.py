from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.security import OAuth2PasswordBearer
from app.core.config import settings 
from app.db.session import engine, Base
from app.routers import auth, users, providers, availability, appointments

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    #Shutdown: close engine
    await engine.dispose()
    
    
app = FastAPI(
    title="Appointment Booking API",
    description="Multi-provider appointment Booking",
    version="0.1.0",
    lifespan=lifespan,
    swagger_ui_parameters={"persistAuthorization": True},

)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(providers.router)
app.include_router(availability.router)
app.include_router(appointments.router)


@app.get("/health", tags=["health"])
async def health_check() -> dict[str, str]:
    """Check API health"""
    return {"status": "ok", "environment": settings.environment}

