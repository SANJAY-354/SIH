from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_async_db
from app.domains.risk.schemas import RiskAssessmentResponse, RiskExplanationResponse
from app.domains.risk.service import RiskAssessmentService
from app.schemas.base import ResponseEnvelope

router = APIRouter(prefix="/applications", tags=["Predictive Risk & Delay Bottleneck Assistant"])


def get_risk_service(db: AsyncSession = Depends(get_async_db)) -> RiskAssessmentService:
    return RiskAssessmentService(db=db)


@router.get(
    "/{application_id}/risk",
    response_model=ResponseEnvelope[RiskAssessmentResponse],
    status_code=status.HTTP_200_OK,
    summary="Evaluate approval delay risk score, risk level, and contributing factors",
)
async def evaluate_application_risk(
    application_id: str,
    simulated_elapsed_days: Optional[float] = Query(
        None, ge=0, description="Optional simulated elapsed days in SLA lifecycle for demo/testing"
    ),
    simulated_current_time: Optional[datetime] = Query(
        None, description="Optional simulated evaluation timestamp for demo/testing"
    ),
    service: RiskAssessmentService = Depends(get_risk_service),
) -> ResponseEnvelope[RiskAssessmentResponse]:
    result = await service.evaluate_application_risk(
        application_id=application_id,
        simulated_current_time=simulated_current_time,
        simulated_elapsed_days=simulated_elapsed_days,
    )
    return ResponseEnvelope(
        success=True,
        data=result,
        message=f"Risk assessment complete. Level: {result.risk_level.value} (Score: {result.risk_score}/100).",
    )


@router.get(
    "/{application_id}/risk/explanation",
    response_model=ResponseEnvelope[RiskExplanationResponse],
    status_code=status.HTTP_200_OK,
    summary="Retrieve detailed explanation and raw feature vector of the risk assessment",
)
async def explain_application_risk(
    application_id: str,
    simulated_elapsed_days: Optional[float] = Query(
        None, ge=0, description="Optional simulated elapsed days in SLA lifecycle for demo/testing"
    ),
    simulated_current_time: Optional[datetime] = Query(
        None, description="Optional simulated evaluation timestamp for demo/testing"
    ),
    service: RiskAssessmentService = Depends(get_risk_service),
) -> ResponseEnvelope[RiskExplanationResponse]:
    result = await service.explain_application_risk(
        application_id=application_id,
        simulated_current_time=simulated_current_time,
        simulated_elapsed_days=simulated_elapsed_days,
    )
    return ResponseEnvelope(
        success=True,
        data=result,
        message="Risk explanation and feature breakdown retrieved.",
    )
