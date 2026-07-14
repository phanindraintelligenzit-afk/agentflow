from datetime import datetime
from typing import Optional, List
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, ConfigDict


# User schemas
class UserBase(BaseModel):
    email: EmailStr
    full_name: Optional[str] = None


class UserCreate(UserBase):
    password: str = Field(..., min_length=8)


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None
    is_active: Optional[bool] = None


class UserResponse(UserBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    avatar_url: Optional[str] = None
    provider: str
    role: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


# Token schemas
class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class TokenPayload(BaseModel):
    sub: str
    email: str
    org_id: Optional[str] = None
    scopes: List[str] = []


# Organization schemas
class OrganizationBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    slug: str = Field(..., min_length=1, max_length=100, pattern="^[a-z0-9-]+$")
    description: Optional[str] = None


class OrganizationCreate(OrganizationBase):
    pass


class OrganizationUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    logo_url: Optional[str] = None
    settings: Optional[dict] = None


class OrganizationResponse(OrganizationBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    owner_id: UUID
    plan: str
    logo_url: Optional[str] = None
    settings: dict
    created_at: datetime
    updated_at: datetime


class OrganizationMemberResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    user_id: UUID
    user: UserResponse
    role: str
    joined_at: datetime


class OrganizationMemberInvite(BaseModel):
    email: EmailStr
    role: str = "member"


class OrganizationMemberUpdate(BaseModel):
    role: str


# Agent schemas
class AgentBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    slug: str = Field(..., min_length=1, max_length=100, pattern="^[a-z0-9-]+$")
    description: Optional[str] = None
    category: Optional[str] = None
    tags: List[str] = []
    icon: Optional[str] = None


class AgentCreate(AgentBase):
    manifest: dict


class AgentUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    tags: Optional[List[str]] = None
    icon: Optional[str] = None
    is_public: Optional[bool] = None
    documentation_url: Optional[str] = None
    source_code_url: Optional[str] = None


class AgentVersionCreate(BaseModel):
    version: str = Field(..., pattern=r"^\d+\.\d+\.\d+$")
    manifest: dict
    changelog: Optional[str] = None
    docker_image: Optional[str] = None


class AgentResponse(AgentBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    version: str
    is_public: bool
    is_verified: bool
    manifest: dict
    docker_image: Optional[str] = None
    source_code_url: Optional[str] = None
    documentation_url: Optional[str] = None
    downloads: int
    rating: float
    created_at: datetime
    updated_at: datetime


class AgentVersionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    agent_id: UUID
    version: str
    manifest: dict
    changelog: Optional[str] = None
    docker_image: Optional[str] = None
    created_at: datetime


# Template schemas
class AgentTemplateBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    slug: str = Field(..., min_length=1, max_length=100)
    category: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    long_description: Optional[str] = None
    icon: Optional[str] = None
    tags: List[str] = []
    difficulty: str = "intermediate"
    estimated_setup_time: Optional[str] = None


class AgentTemplateCreate(AgentTemplateBase):
    manifest: dict
    config_schema: dict
    requirements: List[str] = []
    documentation_markdown: Optional[str] = None


class AgentTemplateResponse(AgentTemplateBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    manifest: dict
    config_schema: dict
    requirements: List[str]
    documentation_markdown: Optional[str] = None
    is_featured: bool
    created_at: datetime
    updated_at: datetime


# Execution schemas
class ExecutionCreate(BaseModel):
    agent_id: UUID
    agent_version: Optional[str] = None
    input_data: dict
    config: Optional[dict] = None


class ExecutionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    agent_id: Optional[UUID] = None
    agent_version: Optional[str] = None
    status: str
    input_data: dict
    output_data: Optional[dict] = None
    config: Optional[dict] = None
    started_by_id: Optional[UUID] = None
    started_at: datetime
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    trace_id: Optional[str] = None
    metadata: dict


class ExecutionStepResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    execution_id: UUID
    step_name: str
    node_name: Optional[str] = None
    status: str
    input_data: Optional[dict] = None
    output_data: Optional[dict] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_ms: Optional[int] = None
    error_message: Optional[str] = None
    retry_count: int


class ExecutionStreamEvent(BaseModel):
    type: str  # step_start, step_complete, step_error, execution_complete, execution_error, human_task
    execution_id: UUID
    step_name: Optional[str] = None
    node_name: Optional[str] = None
    data: Optional[dict] = None
    timestamp: datetime


# Human Task schemas
class HumanTaskCreate(BaseModel):
    execution_id: UUID
    step_name: str
    assigned_to_id: Optional[UUID] = None
    title: str
    description: Optional[str] = None
    context: dict
    required_action: str  # approve, reject, input, select, custom
    options: Optional[List[dict]] = None
    expires_at: Optional[datetime] = None


class HumanTaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    execution_id: UUID
    step_name: str
    assigned_to_id: Optional[UUID] = None
    organization_id: UUID
    title: str
    description: Optional[str] = None
    context: dict
    required_action: str
    options: Optional[List[dict]] = None
    status: str
    response: Optional[dict] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None


class HumanTaskSubmit(BaseModel):
    response: dict


# API Key schemas
class APIKeyCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    scopes: List[str] = []
    expires_at: Optional[datetime] = None


class APIKeyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    name: str
    key_prefix: str
    scopes: List[str]
    last_used_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    revoked_at: Optional[datetime] = None
    created_at: datetime


class APIKeyWithSecret(APIKeyResponse):
    secret: str


# Review schemas
class AgentReviewCreate(BaseModel):
    rating: int = Field(..., ge=1, le=5)
    title: Optional[str] = None
    body: Optional[str] = None


class AgentReviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    agent_id: UUID
    user_id: UUID
    user: UserResponse
    rating: int
    title: Optional[str] = None
    body: Optional[str] = None
    created_at: datetime


# Marketplace schemas
class MarketplaceSearchParams(BaseModel):
    query: Optional[str] = None
    category: Optional[str] = None
    tags: Optional[List[str]] = None
    is_public: Optional[bool] = True
    is_verified: Optional[bool] = None
    sort_by: str = "downloads"  # downloads, rating, created_at, updated_at
    sort_order: str = "desc"
    page: int = 1
    page_size: int = 20


class MarketplaceSearchResponse(BaseModel):
    items: List[AgentResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


# Audit schemas
class AuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    user_id: Optional[UUID] = None
    action: str
    resource_type: Optional[str] = None
    resource_id: Optional[UUID] = None
    old_values: Optional[dict] = None
    new_values: Optional[dict] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    created_at: datetime


# Pagination
class PageParams(BaseModel):
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)


class PaginatedResponse(BaseModel):
    items: List
    total: int
    page: int
    page_size: int
    total_pages: int