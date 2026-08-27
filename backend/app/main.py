from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from app.api.v1.api import api_router
from app.core.config import settings
from app.core.database import AsyncSessionLocal, Base, async_engine
from app.core.errors import register_error_handlers
from app.core.logging import setup_logging
from app.core.security import setup_cors
from app.domains.regulations.seed import seed_regulatory_prototype_data
from app.graph.neo4j_client import neo4j_manager

# Ensure all models are registered in Base.metadata
import app.domains.businesses.models  # noqa: F401
import app.domains.approvals.models  # noqa: F401
import app.domains.regulations.models  # noqa: F401
import app.domains.checklists.models  # noqa: F401
import app.domains.documents.models  # noqa: F401
import app.domains.sla.models  # noqa: F401
import app.domains.applications.models  # noqa: F401

# Initialize system logging
setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and graceful shutdown lifecycle manager."""
    logger.info("Starting up %s (v%s)...", settings.PROJECT_NAME, settings.VERSION)

    # 1. Initialize database tables
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables initialized.")

    # 2. Seed prototype regulatory intelligence data
    async with AsyncSessionLocal() as session:
        await seed_regulatory_prototype_data(session)

    yield

    logger.info("Shutting down %s...", settings.PROJECT_NAME)
    # Clean up Neo4j driver
    await neo4j_manager.close()
    # Clean up async database engine
    await async_engine.dispose()
    logger.info("Application shutdown complete.")


def create_application() -> FastAPI:
    """FastAPI application factory."""
    app = FastAPI(
        title=settings.PROJECT_NAME,
        version=settings.VERSION,
        openapi_url=f"{settings.API_V1_STR}/openapi.json",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # 1. Setup CORS
    setup_cors(app)

    # 2. Register global exception handlers
    register_error_handlers(app)

    # 3. Mount versioned API routes
    app.include_router(api_router, prefix=settings.API_V1_STR)

    @app.get("/", tags=["Root"])
    async def root_info() -> JSONResponse:
        return JSONResponse(
            content={
                "name": settings.PROJECT_NAME,
                "version": settings.VERSION,
                "environment": settings.ENVIRONMENT,
                "docs_url": "/docs",
                "health_url": f"{settings.API_V1_STR}/health",
            }
        )

    return app


app = create_application()
