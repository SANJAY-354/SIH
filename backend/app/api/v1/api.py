from fastapi import APIRouter
from app.api.v1.endpoints import health
from app.domains.approvals.router import router as approvals_router
from app.domains.businesses.router import router as businesses_router
from app.domains.checklists.router import router as checklists_router
from app.domains.documents.router import router as documents_router
from app.domains.applications.router import router as applications_router
from app.domains.risk.router import router as risk_router

api_router = APIRouter()

# System & Health
api_router.include_router(health.router, tags=["System & Health"])

# Business Profile Management
api_router.include_router(businesses_router, tags=["Businesses & Profiles"])

# Regulatory Intelligence & Approval Identification
api_router.include_router(approvals_router, tags=["Regulatory Approvals"])

# Customised Compliance Checklist
api_router.include_router(checklists_router, tags=["Compliance Checklists"])

# Intelligent Document Processing (IDP) & Verification
api_router.include_router(documents_router, tags=["Intelligent Document Processing (IDP)"])

# Application Lifecycle Workflow & SLA Monitoring
api_router.include_router(applications_router, tags=["Application Workflow & SLA Monitoring"])

# Predictive Approval Delay & Bottleneck Risk Assistant
api_router.include_router(risk_router, tags=["Predictive Risk & Delay Bottleneck Assistant"])
