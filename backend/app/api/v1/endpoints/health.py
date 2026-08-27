from datetime import datetime, timezone
from fastapi import APIRouter, status
from app.ai.openai_client import openai_manager
from app.core.config import settings
from app.core.database import check_db_health
from app.graph.neo4j_client import neo4j_manager
from app.schemas.health import HealthResponse

router = APIRouter()


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="System Health & Readiness Check",
    description="Returns the live status of the backend API and connected subsystems.",
)
async def get_health_status() -> HealthResponse:
    # Check Database connectivity
    db_ok = await check_db_health()
    db_status = "healthy" if db_ok else "unreachable"

    # Check OpenAI configuration
    openai_status = "configured" if openai_manager.is_configured else "not_configured"

    # Check Neo4j connectivity
    neo4j_ok = await neo4j_manager.verify_connectivity()
    neo4j_status = "healthy" if neo4j_ok else "unreachable"

    overall_status = "healthy" if db_ok else "degraded"

    return HealthResponse(
        status=overall_status,
        app_name=settings.PROJECT_NAME,
        version=settings.VERSION,
        environment=settings.ENVIRONMENT,
        timestamp=datetime.now(timezone.utc),
        services={
            "database": db_status,
            "openai": openai_status,
            "neo4j": neo4j_status,
        },
    )
