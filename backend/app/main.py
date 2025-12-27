"""
BodyFit AI API - Point d'entrée FastAPI
"""
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from app.api.v1 import (
    analysis, exercises, health, morphology, recommendations, programs,
    profiles, analyses_storage, programs_storage, workouts, progress
)
from app.core.config import settings
from app.core.logging import setup_logging
from app.core.exceptions import CustomException, custom_exception_handler
import logging
import time

logger = logging.getLogger(__name__)
setup_logging()

app = FastAPI(
    title="BodyFit AI API",
    version="1.0.0",
    description="API pour l'analyse morphologique et recommandation de programmes d'entraînement",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS Middleware
# For development: allow all origins (including file:// protocol)
# In production, use specific origins in CORS_ORIGINS
cors_origins = settings.CORS_ORIGINS
# If DEBUG mode or if we want to allow file://, use ["*"]
# Note: allow_credentials must be False when allow_origins=["*"]
if settings.DEBUG or "null" in cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,  # Must be False with "*"
        allow_methods=["*"],
        allow_headers=["*"],
    )
else:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# Middleware de logging des requêtes
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log toutes les requêtes HTTP avec temps de réponse"""
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    logger.info(
        f"{request.method} {request.url.path} - {response.status_code} - {process_time:.3f}s"
    )
    return response

# Exception handlers
app.add_exception_handler(CustomException, custom_exception_handler)

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Gère les erreurs de validation Pydantic"""
    logger.warning(f"Validation error on {request.url.path}: {exc.errors()}")
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": exc.errors(), "body": exc.body}
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Gère les erreurs inattendues"""
    logger.error(f"Unexpected error on {request.url.path}: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"}
    )

# Routes
app.include_router(health.router, prefix=settings.API_V1_PREFIX, tags=["Health"])
app.include_router(analysis.router, prefix=settings.API_V1_PREFIX, tags=["Analysis"])
app.include_router(exercises.router, prefix=settings.API_V1_PREFIX, tags=["Exercises"])
app.include_router(morphology.router, prefix=settings.API_V1_PREFIX, tags=["Morphology"])
app.include_router(recommendations.router, prefix=settings.API_V1_PREFIX, tags=["Recommendations"])
app.include_router(programs.router, prefix=settings.API_V1_PREFIX, tags=["Programs"])
app.include_router(profiles.router, prefix=settings.API_V1_PREFIX, tags=["Profiles"])
app.include_router(analyses_storage.router, prefix=settings.API_V1_PREFIX, tags=["Analyses Storage"])
app.include_router(programs_storage.router, prefix=settings.API_V1_PREFIX, tags=["Programs Storage"])
app.include_router(workouts.router, prefix=settings.API_V1_PREFIX, tags=["Workouts"])
app.include_router(progress.router, prefix=settings.API_V1_PREFIX, tags=["Progress"])

@app.get("/")
async def root():
    """Endpoint racine - Informations API"""
    return {
        "message": "BodyFit AI API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/v1/health"
    }

