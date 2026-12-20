from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.db.database import ACTIVE_DB_BACKEND, Base, SessionLocal, engine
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
    Base.metadata.create_all(bind=engine)
    applications.ensure_application_index(engine)
    db = SessionLocal()
    try:
        documents.import_existing_fingerprints(db)
        seed_database(db)
    finally:
        db.close()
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
    return {
        "status": "ok",
        "service": "SCHOLARAI",
        "database_backend": ACTIVE_DB_BACKEND,
        "gemini_configured": bool(settings.GEMINI_API_KEY),
    }
