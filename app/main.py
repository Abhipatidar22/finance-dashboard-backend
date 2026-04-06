from fastapi import FastAPI

from app.core.config import settings
from app.db.database import Base, engine
from app.db.init_db import seed_default_admin
from app.routes import analytics, auth, transactions, users
from sqlalchemy.orm import Session

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    docs_url="/docs",
    redoc_url="/redoc",
)


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)
    with Session(engine) as db:
        seed_default_admin(db)


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok"}


app.include_router(auth.router, prefix=settings.api_prefix)
app.include_router(users.router, prefix=settings.api_prefix)
app.include_router(transactions.router, prefix=settings.api_prefix)
app.include_router(analytics.router, prefix=settings.api_prefix)
