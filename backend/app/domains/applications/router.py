from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_async_db
from app.domains.applications.repository import (
    ApplicationRepository,
    TimelineEventRepository,
    WorkflowStepRepository,
)
from app.domains.applications.schemas import (
    AdvanceApplicationRequest,
    ApplicationCreateRequest,
    ApplicationResponse,
    ApplicationTimelineResponse,
    QueryRequest,
    QueryRespondRequest,
)
from app.domains.applications.service import ApplicationService
from app.domains.approvals.repository import ApprovalRepository
from app.domains.documents.repository import AuditLogRepository
from app.domains.sla.schemas import SLAMonitoringResponse, SLASimulationRequest
from app.schemas.base import ResponseEnvelope

router = APIRouter(prefix="/applications", tags=["Application Workflow & SLA Monitoring"])


def get_app_service(db: AsyncSession = Depends(get_async_db)) -> ApplicationService:
    return ApplicationService(
        db=db,
        app_repo=ApplicationRepository(db),
        step_repo=WorkflowStepRepository(db),
        timeline_repo=TimelineEventRepository(db),
        approval_repo=ApprovalRepository(db),
        audit_repo=AuditLogRepository(db),
    )


@router.post(
    "",
    response_model=ResponseEnvelope[ApplicationResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create a new statutory approval application (DRAFT)",
)
async def create_application(
    request: ApplicationCreateRequest,
    service: ApplicationService = Depends(get_app_service),
) -> ResponseEnvelope[ApplicationResponse]:
    result = await service.create_application(
        business_id=request.business_id,
        approval_id=request.approval_id,
        business_profile_id=request.business_profile_id,
        checklist_id=request.checklist_id,
        applicant_notes=request.applicant_notes,
    )
    return ResponseEnvelope(success=True, data=result, message="Application created in DRAFT state.")


@router.post(
    "/{application_id}/submit",
    response_model=ResponseEnvelope[ApplicationResponse],
    status_code=status.HTTP_200_OK,
    summary="Submit application for processing (DRAFT -> SUBMITTED)",
)
async def submit_application(
    application_id: str,
    service: ApplicationService = Depends(get_app_service),
) -> ResponseEnvelope[ApplicationResponse]:
    result = await service.submit_application(application_id)
    return ResponseEnvelope(success=True, data=result, message="Application submitted successfully.")


@router.get(
    "/{application_id}",
    response_model=ResponseEnvelope[ApplicationResponse],
    status_code=status.HTTP_200_OK,
    summary="Retrieve application details and current status",
)
async def get_application(
    application_id: str,
    service: ApplicationService = Depends(get_app_service),
) -> ResponseEnvelope[ApplicationResponse]:
    result = await service.get_application(application_id)
    return ResponseEnvelope(success=True, data=result, message="Application retrieved.")


@router.get(
    "/{application_id}/timeline",
    response_model=ResponseEnvelope[ApplicationTimelineResponse],
    status_code=status.HTTP_200_OK,
    summary="Retrieve full chronological timeline for frontend display",
)
async def get_application_timeline(
    application_id: str,
    service: ApplicationService = Depends(get_app_service),
) -> ResponseEnvelope[ApplicationTimelineResponse]:
    result = await service.get_timeline(application_id)
    return ResponseEnvelope(success=True, data=result, message="Timeline retrieved.")


@router.post(
    "/{application_id}/query",
    response_model=ResponseEnvelope[ApplicationResponse],
    status_code=status.HTTP_200_OK,
    summary="Raise a clarification query on an application",
)
async def raise_query(
    application_id: str,
    request: QueryRequest,
    service: ApplicationService = Depends(get_app_service),
) -> ResponseEnvelope[ApplicationResponse]:
    try:
        result = await service.raise_query(application_id, request)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    return ResponseEnvelope(success=True, data=result, message="Query raised successfully.")


@router.post(
    "/{application_id}/query/respond",
    response_model=ResponseEnvelope[ApplicationResponse],
    status_code=status.HTTP_200_OK,
    summary="Submit applicant response to a raised query",
)
async def respond_to_query(
    application_id: str,
    request: QueryRespondRequest,
    service: ApplicationService = Depends(get_app_service),
) -> ResponseEnvelope[ApplicationResponse]:
    try:
        result = await service.respond_query(application_id, request)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    return ResponseEnvelope(success=True, data=result, message="Query response recorded.")


@router.post(
    "/{application_id}/advance",
    response_model=ResponseEnvelope[ApplicationResponse],
    status_code=status.HTTP_200_OK,
    summary="Advance application to the next workflow state",
)
async def advance_application(
    application_id: str,
    request: AdvanceApplicationRequest,
    service: ApplicationService = Depends(get_app_service),
) -> ResponseEnvelope[ApplicationResponse]:
    try:
        result = await service.advance_application(application_id, request)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    return ResponseEnvelope(
        success=True,
        data=result,
        message=f"Application advanced to '{result.status.value}'.",
    )


@router.get(
    "/{application_id}/sla",
    response_model=ResponseEnvelope[SLAMonitoringResponse],
    status_code=status.HTTP_200_OK,
    summary="Retrieve SLA monitoring metrics with optional prototype simulation query params",
)
async def get_application_sla(
    application_id: str,
    simulated_elapsed_days: Optional[float] = None,
    simulated_current_time: Optional[datetime] = None,
    service: ApplicationService = Depends(get_app_service),
) -> ResponseEnvelope[SLAMonitoringResponse]:
    result = await service.get_sla(
        application_id=application_id,
        simulated_elapsed_days=simulated_elapsed_days,
        simulated_current_time=simulated_current_time,
    )
    sim_text = " (Simulated)" if result.is_simulated else ""
    return ResponseEnvelope(
        success=True,
        data=result,
        message=f"SLA status: {result.sla_status.value}{sim_text}. NOTE: sla_days and thresholds are DEMO configurations.",
    )


@router.post(
    "/{application_id}/sla/simulate",
    response_model=ResponseEnvelope[SLAMonitoringResponse],
    status_code=status.HTTP_200_OK,
    summary="Simulate SLA metrics at a specific point in the approval lifecycle (Demo / Test mode)",
)
async def simulate_application_sla(
    application_id: str,
    request: SLASimulationRequest,
    service: ApplicationService = Depends(get_app_service),
) -> ResponseEnvelope[SLAMonitoringResponse]:
    result = await service.get_sla(
        application_id=application_id,
        simulated_elapsed_days=request.elapsed_days,
        simulated_current_time=request.simulated_current_time,
    )
    return ResponseEnvelope(
        success=True,
        data=result,
        message=f"SLA simulation completed. Status: {result.sla_status.value}.",
    )
