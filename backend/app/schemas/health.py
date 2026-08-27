from datetime import datetime
from typing import Dict, Optional
from app.schemas.base import BaseSchema


class ServiceStatus(BaseSchema):
    name: str
    status: str  # "healthy", "degraded", "unhealthy", "not_configured"
    details: Optional[str] = None


class HealthResponse(BaseSchema):
    status: str
    app_name: str
    version: str
    environment: str
    timestamp: datetime
    services: Dict[str, str]
