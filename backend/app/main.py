from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import DEMO_MODE, settings
from app.db.database import ACTIVE_DB_BACKEND, SessionLocal, engine
from app.db.integrity import initialize_schema
from app.db.seed import seed_database
from app.routers import (
    admin,
    applications,
    auth,
    chatbot,
    contact,
    documents,
    notifications,
    profile,
    recommendations,
    scholarships,
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize_schema(engine)
    with SessionLocal() as db:
        documents.import_existing_fingerprints(db)
        if DEMO_MODE:
            seed_database(db)
    yield


app = FastAPI(
    title="SCHOLARAI API",
    description="AI-Powered Unified Scholarship Discovery, Eligibility Prediction & Document Verification API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(profile.router)
app.include_router(scholarships.router)
app.include_router(recommendations.router)
app.include_router(documents.router)
app.include_router(applications.router)
app.include_router(notifications.router)
app.include_router(chatbot.router)
app.include_router(admin.router)
app.include_router(contact.router)


@app.get("/api/health")
def health_check():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except SQLAlchemyError:
        raise HTTPException(status_code=503, detail="Database unavailable.") from None
    return {
        "status": "ok",
        "service": "SCHOLARAI",
        "database_backend": ACTIVE_DB_BACKEND,
        "gemini_configured": bool(settings.GEMINI_API_KEY),
    }
