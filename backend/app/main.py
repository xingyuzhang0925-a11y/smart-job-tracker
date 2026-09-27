from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.constants import CITIES, JOB_TYPES, SOURCES, STATUS_ITEMS
from app.db_wait import wait_for_db
from app.routers import ai, analytics, applications, auth, reminders, resumes

wait_for_db()

app = FastAPI(title=settings.app_name, version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origins + ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(applications.router)
app.include_router(resumes.router)
app.include_router(analytics.router)
app.include_router(reminders.router)
app.include_router(ai.router)
app.mount("/uploads", StaticFiles(directory=str(settings.upload_path)), name="uploads")


@app.get("/api/health")
def health():
    return {"ok": True, "name": settings.app_name}


@app.get("/api/meta")
def meta():
    return {
        "statuses": [{"value": k, "label": v} for k, v in STATUS_ITEMS],
        "sources": SOURCES,
        "job_types": JOB_TYPES,
        "cities": CITIES,
    }
