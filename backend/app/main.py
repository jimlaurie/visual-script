"""
VisualScript - Visual-First Storyboarding Tool
FastAPI application entry point
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from app.config import settings
from app.database import init_db
from app.api import projects

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events"""
    # Startup
    logger.info("Starting VisualScript API...")
    init_db()
    logger.info("Database initialized")
    logger.info("✓ API Ready")
    
    yield
    
    # Shutdown
    logger.info("Shutting down VisualScript API...")


def create_app() -> FastAPI:
    """Create and configure FastAPI application"""
    
    app = FastAPI(
        title="VisualScript API",
        description="Visual-first storyboarding tool powered by AI",
        version="0.1.0",
        lifespan=lifespan,
    )
    
    # CORS Middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Health Check
    @app.get("/health")
    async def health_check():
        return {
            "status": "healthy",
            "version": "0.1.0",
            "environment": settings.ENVIRONMENT,
        }
    
    # Root
    @app.get("/")
    async def root():
        return {
            "message": "VisualScript API",
            "version": "0.1.0",
            "docs": "/docs",
        }
    
    # Register routers
    app.include_router(
        projects.router,
        prefix="/api/v1/projects",
        tags=["projects"]
    )
    
    logger.info("API routes registered")
    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower(),
    )
