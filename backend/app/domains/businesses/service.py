from typing import Optional
from app.core.errors import EntityNotFoundError
from app.domains.businesses.models import Business, BusinessProfile
from app.domains.businesses.repository import BusinessProfileRepository, BusinessRepository
from app.domains.businesses.schemas import BusinessCreate, BusinessProfileCreate
from app.services.base import BaseService


class BusinessService(BaseService[Business, BusinessRepository]):
    def __init__(self, repository: BusinessRepository):
        super().__init__(repository)

    async def create_business(self, payload: BusinessCreate) -> Business:
        return await self.repository.create(**payload.model_dump())

    async def get_or_fail(self, business_id: str) -> Business:
        biz = await self.repository.get_by_id(business_id)
        if not biz:
            raise EntityNotFoundError("Business", business_id)
        return biz


class BusinessProfileService(BaseService[BusinessProfile, BusinessProfileRepository]):
    def __init__(
        self,
        repository: BusinessProfileRepository,
        business_repo: BusinessRepository,
    ):
        super().__init__(repository)
        self.business_repo = business_repo

    async def create_profile(self, payload: BusinessProfileCreate) -> BusinessProfile:
        biz = await self.business_repo.get_by_id(payload.business_id)
        if not biz:
            raise EntityNotFoundError("Business", payload.business_id)
        return await self.repository.create(**payload.model_dump())

    async def get_active_profile(self, business_id: str) -> BusinessProfile:
        profile = await self.repository.get_active_by_business_id(business_id)
        if not profile:
            raise EntityNotFoundError("BusinessProfile for business", business_id)
        return profile
