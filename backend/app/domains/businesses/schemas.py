from datetime import datetime
from typing import Optional
from pydantic import EmailStr, Field
from app.schemas.base import BaseSchema


class BusinessBase(BaseSchema):
    name: str = Field(..., description="Trade name of the enterprise")
    legal_name: Optional[str] = Field(None, description="Registered legal name")
    registration_number: Optional[str] = Field(None, description="Corporate/GST/Udyam registration number")
    contact_email: Optional[str] = Field(None, description="Primary contact email")
    contact_phone: Optional[str] = Field(None, description="Primary contact phone number")


class BusinessCreate(BusinessBase):
    pass


class BusinessUpdate(BaseSchema):
    name: Optional[str] = None
    legal_name: Optional[str] = None
    registration_number: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None


class BusinessResponse(BusinessBase):
    id: str
    created_at: datetime
    updated_at: datetime


class BusinessProfileBase(BaseSchema):
    business_id: str = Field(..., description="Associated business ID")
    industry: str = Field(..., description="Industrial sector, e.g., chemical, textile, metallurgy, automotive")
    location_state: str = Field(..., description="Operating state, e.g., Tamil Nadu, Gujarat, Maharashtra")
    location_district: Optional[str] = Field(None, description="Operating district")
    project_size: str = Field(..., description="Size scale: micro, small, medium, large")
    investment: float = Field(default=0.0, ge=0.0, description="Project investment amount")
    business_activity: str = Field(..., description="Specific activity or product manufacturing description")
    hazardous_materials: bool = Field(default=False, description="Whether process handles hazardous chemicals/substances")
    operational_stage: str = Field(default="pre-construction", description="Stage: pre-construction, construction, operation, expansion")


class BusinessProfileCreate(BusinessProfileBase):
    pass


class BusinessProfileUpdate(BaseSchema):
    industry: Optional[str] = None
    location_state: Optional[str] = None
    location_district: Optional[str] = None
    project_size: Optional[str] = None
    investment: Optional[float] = None
    business_activity: Optional[str] = None
    hazardous_materials: Optional[bool] = None
    operational_stage: Optional[str] = None
    is_active: Optional[bool] = None


class BusinessProfileResponse(BusinessProfileBase):
    id: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
