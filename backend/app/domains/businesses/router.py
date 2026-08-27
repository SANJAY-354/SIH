from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_async_db
from app.domains.businesses.repository import BusinessProfileRepository, BusinessRepository
from app.domains.businesses.schemas import (
    BusinessCreate,
    BusinessProfileCreate,
    BusinessProfileResponse,
    BusinessResponse,
)
from app.domains.businesses.service import BusinessProfileService, BusinessService
from app.schemas.base import ResponseEnvelope

router = APIRouter()


def get_business_service(db: AsyncSession = Depends(get_async_db)) -> BusinessService:
    repo = BusinessRepository(db)
    return BusinessService(repo)


def get_business_profile_service(
    db: AsyncSession = Depends(get_async_db),
) -> BusinessProfileService:
    profile_repo = BusinessProfileRepository(db)
    business_repo = BusinessRepository(db)
    return BusinessProfileService(profile_repo, business_repo)


@router.post(
    "/businesses",
    response_model=ResponseEnvelope[BusinessResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Register a new business entity",
)
async def create_business(
    payload: BusinessCreate,
    service: BusinessService = Depends(get_business_service),
) -> ResponseEnvelope[BusinessResponse]:
    business = await service.create_business(payload)
    return ResponseEnvelope(
        success=True,
        data=BusinessResponse.model_validate(business),
        message="Business registered successfully.",
    )


@router.post(
    "/business-profiles",
    response_model=ResponseEnvelope[BusinessProfileResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create or register a business operational profile",
)
async def create_business_profile(
    payload: BusinessProfileCreate,
    service: BusinessProfileService = Depends(get_business_profile_service),
) -> ResponseEnvelope[BusinessProfileResponse]:
    profile = await service.create_profile(payload)
    return ResponseEnvelope(
        success=True,
        data=BusinessProfileResponse.model_validate(profile),
        message="Business profile created successfully.",
    )
