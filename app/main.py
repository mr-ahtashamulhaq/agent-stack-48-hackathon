from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.assessment_routes import router as assessment_router
from app.api.outline_routes import router as outline_router
from app.api.resource_routes import router as resource_router
from app.api.routes import router
from app.api.study_plan_routes import router as study_plan_router
from app.database.connection import init_db


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    init_db()
    yield


app = FastAPI(
    title="BioPath API",
    description="Backend foundation for the BioPath adaptive biology learning platform.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8501",
        "http://127.0.0.1:8501",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
app.include_router(outline_router)
app.include_router(resource_router)
app.include_router(study_plan_router)
app.include_router(assessment_router)
