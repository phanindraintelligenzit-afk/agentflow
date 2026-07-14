from datetime import datetime, timedelta, timezone
from typing import Optional, List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Query, BackgroundTasks
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import decode_token
from app.schemas import (
    UserCreate, UserUpdate, UserResponse, Token,
    OrganizationCreate, OrganizationUpdate, OrganizationResponse, OrganizationMemberResponse,
    OrganizationMemberInvite, OrganizationMemberUpdate,
    AgentCreate, AgentUpdate, AgentResponse, AgentVersionCreate, AgentVersionResponse,
    AgentTemplateResponse, ExecutionCreate, ExecutionResponse, ExecutionStepResponse,
    ExecutionStreamEvent, HumanTaskCreate, HumanTaskResponse, HumanTaskSubmit,
    APIKeyCreate, APIKeyResponse, APIKeyWithSecret, AgentReviewCreate, AgentReviewResponse,
    MarketplaceSearchParams, MarketplaceSearchResponse, AuditLogResponse, PageParams,
    PaginatedResponse
)
from app.services import (
    UserService, OrganizationService, AgentService, 
    AgentTemplateService, ExecutionService, HumanTaskService,
    APIKeyService, AuditService
)
from app.agents.registry import agent_registry

router = APIRouter()
security = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> UUID:
    if not credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    
    token_data = decode_token(credentials.credentials)
    if not token_data:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    
    user_service = UserService(db)
    user = await user_service.get_user_by_id(UUID(token_data.user_id))
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")
    
    return user.id


async def get_current_org(
    user_id: UUID = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> UUID:
    # For simplicity, return first org. In production, use header or query param
    org_service = OrganizationService(db)
    orgs = await org_service.get_user_organizations(user_id)
    if not orgs:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No organization found")
    return orgs[0].id


# Auth routes
auth_router = APIRouter(prefix="/auth", tags=["Authentication"])


@auth_router.post("/register", response_model=Token)
async def register(user_data: UserCreate, db: AsyncSession = Depends(get_db)):
    user_service = UserService(db)
    
    existing = await user_service.get_user_by_email(user_data.email)
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
    
    user = await user_service.create_user(user_data)
    
    # Create default organization
    org_service = OrganizationService(db)
    org = await org_service.create_organization(
        OrganizationCreate(name=f"{user.full_name or user.email}'s Workspace", slug=user.email.split('@')[0]),
        user.id
    )
    
    tokens = await user_service.create_tokens(user, org.id)
    return tokens


@auth_router.post("/login", response_model=Token)
async def login(email: str, password: str, db: AsyncSession = Depends(get_db)):
    user_service = UserService(db)
    user = await user_service.authenticate(email, password)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    
    # Get user's first org
    org_service = OrganizationService(db)
    orgs = await org_service.get_user_organizations(user.id)
    org_id = orgs[0].id if orgs else None
    
    tokens = await user_service.create_tokens(user, org_id)
    return tokens


@auth_router.post("/refresh", response_model=Token)
async def refresh_token(refresh_token: str, db: AsyncSession = Depends(get_db)):
    from app.core.security import decode_refresh_token, create_access_token, create_refresh_token
    user_id = decode_refresh_token(refresh_token)
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")
    
    user_service = UserService(db)
    user = await user_service.get_user_by_id(UUID(user_id))
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    
    org_service = OrganizationService(db)
    orgs = await org_service.get_user_organizations(user.id)
    org_id = orgs[0].id if orgs else None
    
    tokens = await user_service.create_tokens(user, org_id)
    return tokens


@auth_router.get("/me", response_model=UserResponse)
async def get_me(user_id: UUID = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    user_service = UserService(db)
    user = await user_service.get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


# Organization routes
org_router = APIRouter(prefix="/orgs", tags=["Organizations"])


@org_router.get("", response_model=List[OrganizationResponse])
async def list_organizations(user_id: UUID = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    org_service = OrganizationService(db)
    orgs = await org_service.get_user_organizations(user_id)
    return orgs


@org_router.post("", response_model=OrganizationResponse, status_code=status.HTTP_201_CREATED)
async def create_organization(org_data: OrganizationCreate, user_id: UUID = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    org_service = OrganizationService(db)
    org = await org_service.create_organization(org_data, user_id)
    return org


@org_router.get("/{org_id}", response_model=OrganizationResponse)
async def get_organization(org_id: UUID, user_id: UUID = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    org_service = OrganizationService(db)
    org = await org_service.get_organization(org_id)
    if not org:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")
    return org


@org_router.patch("/{org_id}", response_model=OrganizationResponse)
async def update_organization(org_id: UUID, org_data: OrganizationUpdate, user_id: UUID = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    org_service = OrganizationService(db)
    org = await org_service.update_organization(org_id, org_data)
    if not org:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")
    return org


@org_router.get("/{org_id}/members", response_model=List[OrganizationMemberResponse])
async def list_members(org_id: UUID, user_id: UUID = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    org_service = OrganizationService(db)
    members = await org_service.get_members(org_id)
    return members


@org_router.post("/{org_id}/members", response_model=OrganizationMemberResponse)
async def invite_member(org_id: UUID, invite: OrganizationMemberInvite, user_id: UUID = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    org_service = OrganizationService(db)
    
    # Find user by email
    user_service = UserService(db)
    invited_user = await user_service.get_user_by_email(invite.email)
    if not invited_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    
    member = await org_service.add_member(org_id, invited_user.id, invite.role)
    return member


@org_router.patch("/{org_id}/members/{member_user_id}", response_model=OrganizationMemberResponse)
async def update_member_role(org_id: UUID, member_user_id: UUID, update: OrganizationMemberUpdate, user_id: UUID = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    org_service = OrganizationService(db)
    member = await org_service.update_member_role(org_id, member_user_id, update.role)
    if not member:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Member not found")
    return member


@org_router.delete("/{org_id}/members/{member_user_id}")
async def remove_member(org_id: UUID, member_user_id: UUID, user_id: UUID = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    org_service = OrganizationService(db)
    success = await org_service.remove_member(org_id, member_user_id)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Member not found")
    return {"message": "Member removed"}


# Agent routes
agent_router = APIRouter(prefix="/agents", tags=["Agents"])


@agent_router.get("", response_model=PaginatedResponse)
async def list_agents(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    org_id: UUID = Depends(get_current_org),
    db: AsyncSession = Depends(get_db)
):
    agent_service = AgentService(db)
    agents, total = await agent_service.get_org_agents(org_id, page, page_size)
    return PaginatedResponse(
        items=agents,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size
    )


@agent_router.post("", response_model=AgentResponse, status_code=status.HTTP_201_CREATED)
async def create_agent(agent_data: AgentCreate, org_id: UUID = Depends(get_current_org), user_id: UUID = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    agent_service = AgentService(db)
    agent = await agent_service.create_agent(org_id, agent_data, user_id)
    
    audit_service = AuditService(db)
    await audit_service.log_action(org_id, "agent_created", user_id, "agent", agent.id, new_values={"name": agent.name})
    
    return agent


@agent_router.get("/{agent_id}", response_model=AgentResponse)
async def get_agent(agent_id: UUID, org_id: UUID = Depends(get_current_org), db: AsyncSession = Depends(get_db)):
    agent_service = AgentService(db)
    agent = await agent_service.get_agent(agent_id)
    if not agent or agent.organization_id != org_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
    return agent


@agent_router.patch("/{agent_id}", response_model=AgentResponse)
async def update_agent(agent_id: UUID, agent_data: AgentUpdate, org_id: UUID = Depends(get_current_org), user_id: UUID = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    agent_service = AgentService(db)
    agent = await agent_service.get_agent(agent_id)
    if not agent or agent.organization_id != org_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
    
    agent = await agent_service.update_agent(agent_id, agent_data)
    
    audit_service = AuditService(db)
    await audit_service.log_action(org_id, "agent_updated", user_id, "agent", agent_id, new_values=agent_data.model_dump(exclude_unset=True))
    
    return agent


@agent_router.post("/{agent_id}/publish", response_model=AgentResponse)
async def publish_agent(agent_id: UUID, org_id: UUID = Depends(get_current_org), user_id: UUID = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    agent_service = AgentService(db)
    agent = await agent_service.get_agent(agent_id)
    if not agent or agent.organization_id != org_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
    
    agent = await agent_service.publish_agent(agent_id)
    
    audit_service = AuditService(db)
    await audit_service.log_action(org_id, "agent_published", user_id, "agent", agent_id)
    
    return agent


@agent_router.post("/{agent_id}/versions", response_model=AgentVersionResponse, status_code=status.HTTP_201_CREATED)
async def create_agent_version(agent_id: UUID, version_data: AgentVersionCreate, org_id: UUID = Depends(get_current_org), user_id: UUID = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    agent_service = AgentService(db)
    agent = await agent_service.get_agent(agent_id)
    if not agent or agent.organization_id != org_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
    
    try:
        version = await agent_service.create_version(agent_id, version_data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    
    audit_service = AuditService(db)
    await audit_service.log_action(org_id, "agent_version_created", user_id, "agent_version", version.id, new_values={"version": version.version})
    
    return version


@agent_router.get("/{agent_id}/versions", response_model=List[AgentVersionResponse])
async def list_agent_versions(agent_id: UUID, org_id: UUID = Depends(get_current_org), db: AsyncSession = Depends(get_db)):
    agent_service = AgentService(db)
    agent = await agent_service.get_agent(agent_id)
    if not agent or agent.organization_id != org_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
    
    from app.models import AgentVersion
    from sqlalchemy import select
    result = await db.execute(select(AgentVersion).where(AgentVersion.agent_id == agent_id).order_by(AgentVersion.created_at.desc()))
    return list(result.scalars().all())


# Marketplace routes
marketplace_router = APIRouter(prefix="/marketplace", tags=["Marketplace"])


@marketplace_router.get("/search", response_model=MarketplaceSearchResponse)
async def search_marketplace(
    query: Optional[str] = None,
    category: Optional[str] = None,
    tags: Optional[List[str]] = Query(None),
    is_verified: Optional[bool] = None,
    sort_by: str = "downloads",
    sort_order: str = "desc",
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db)
):
    params = MarketplaceSearchParams(
        query=query, category=category, tags=tags, is_verified=is_verified,
        sort_by=sort_by, sort_order=sort_order, page=page, page_size=page_size
    )
    agent_service = AgentService(db)
    agents, total = await agent_service.search_marketplace(params)
    
    return MarketplaceSearchResponse(
        items=agents,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size
    )


@marketplace_router.get("/featured", response_model=List[AgentResponse])
async def get_featured_agents(db: AsyncSession = Depends(get_db)):
    from app.models import Agent
    from sqlalchemy import select
    result = await db.execute(
        select(Agent).where(Agent.is_public == True, Agent.is_verified == True)
        .order_by(Agent.rating.desc()).limit(10)
    )
    return list(result.scalars().all())


@marketplace_router.get("/categories")
async def get_categories(db: AsyncSession = Depends(get_db)):
    from app.models import Agent
    from sqlalchemy import select, func
    result = await db.execute(
        select(Agent.category, func.count(Agent.id)).where(Agent.is_public == True, Agent.category.is_not(None))
        .group_by(Agent.category).order_by(func.count(Agent.id).desc())
    )
    return [{"category": cat, "count": cnt} for cat, cnt in result.all()]


@marketplace_router.post("/agents/{agent_id}/reviews", response_model=AgentReviewResponse)
async def add_review(agent_id: UUID, review_data: AgentReviewCreate, user_id: UUID = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    agent_service = AgentService(db)
    try:
        review = await agent_service.add_review(agent_id, user_id, review_data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    return review


@marketplace_router.get("/agents/{agent_id}/reviews", response_model=List[AgentReviewResponse])
async def get_reviews(agent_id: UUID, db: AsyncSession = Depends(get_db)):
    from app.models import AgentReview
    from sqlalchemy import select
    result = await db.execute(
        select(AgentReview).options(selectinload(AgentReview.user)).where(AgentReview.agent_id == agent_id)
        .order_by(AgentReview.created_at.desc())
    )
    return list(result.scalars().all())


# Template routes
template_router = APIRouter(prefix="/templates", tags=["Templates"])


@template_router.get("", response_model=List[AgentTemplateResponse])
async def list_templates(category: Optional[str] = None, featured: bool = False, db: AsyncSession = Depends(get_db)):
    template_service = AgentTemplateService(db)
    return await template_service.get_templates(category, featured)


@template_router.get("/{template_id}", response_model=AgentTemplateResponse)
async def get_template(template_id: UUID, db: AsyncSession = Depends(get_db)):
    template_service = AgentTemplateService(db)
    template = await template_service.get_template(template_id)
    if not template:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found")
    return template


@template_router.get("/slug/{slug}", response_model=AgentTemplateResponse)
async def get_template_by_slug(slug: str, db: AsyncSession = Depends(get_db)):
    template_service = AgentTemplateService(db)
    template = await template_service.get_template_by_slug(slug)
    if not template:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found")
    return template


# Execution routes
execution_router = APIRouter(prefix="/executions", tags=["Executions"])


@execution_router.post("", response_model=ExecutionResponse, status_code=status.HTTP_201_CREATED)
async def create_execution(execution_data: ExecutionCreate, org_id: UUID = Depends(get_current_org), user_id: UUID = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    execution_service = ExecutionService(db)
    execution = await execution_service.create_execution(org_id, execution_data, user_id)
    
    audit_service = AuditService(db)
    await audit_service.log_action(org_id, "execution_started", user_id, "execution", execution.id, new_values={"agent_id": str(execution.agent_id)})
    
    return execution


@execution_router.get("", response_model=PaginatedResponse)
async def list_executions(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[str] = None,
    org_id: UUID = Depends(get_current_org),
    db: AsyncSession = Depends(get_db)
):
    execution_service = ExecutionService(db)
    executions, total = await execution_service.get_org_executions(org_id, page, page_size, status)
    return PaginatedResponse(
        items=executions,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size
    )


@execution_router.get("/{execution_id}", response_model=ExecutionResponse)
async def get_execution(execution_id: UUID, org_id: UUID = Depends(get_current_org), db: AsyncSession = Depends(get_db)):
    execution_service = ExecutionService(db)
    execution = await execution_service.get_execution(execution_id)
    if not execution or execution.organization_id != org_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Execution not found")
    return execution


@execution_router.get("/{execution_id}/steps", response_model=List[ExecutionStepResponse])
async def get_execution_steps(execution_id: UUID, org_id: UUID = Depends(get_current_org), db: AsyncSession = Depends(get_db)):
    execution_service = ExecutionService(db)
    execution = await execution_service.get_execution(execution_id)
    if not execution or execution.organization_id != org_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Execution not found")
    return execution.steps


@execution_router.post("/{execution_id}/cancel")
async def cancel_execution(execution_id: UUID, org_id: UUID = Depends(get_current_org), user_id: UUID = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    execution_service = ExecutionService(db)
    execution = await execution_service.update_execution_status(execution_id, "cancelled")
    if not execution or execution.organization_id != org_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Execution not found")
    
    audit_service = AuditService(db)
    await audit_service.log_action(org_id, "execution_cancelled", user_id, "execution", execution_id)
    
    return {"message": "Execution cancelled"}


# SSE streaming for real-time execution updates
@execution_router.get("/{execution_id}/stream")
async def stream_execution(execution_id: UUID, org_id: UUID = Depends(get_current_org), db: AsyncSession = Depends(get_db)):
    from fastapi.responses import StreamingResponse
    import json
    
    execution_service = ExecutionService(db)
    execution = await execution_service.get_execution(execution_id)
    if not execution or execution.organization_id != org_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Execution not found")
    
    async def event_generator():
        # Send initial state
        yield f"data: {json.dumps({'type': 'execution_start', 'execution_id': str(execution_id), 'status': execution.status, 'timestamp': datetime.now(timezone.utc).isoformat()})}\n\n"
        
        # Poll for updates (in production, use Redis pub/sub or similar)
        last_step_count = len(execution.steps)
        while True:
            await asyncio.sleep(1)
            execution = await execution_service.get_execution(execution_id)
            if not execution:
                break
            
            # Send new steps
            for step in execution.steps[last_step_count:]:
                event = ExecutionStreamEvent(
                    type="step_update",
                    execution_id=execution_id,
                    step_name=step.step_name,
                    node_name=step.node_name,
                    data={
                        "status": step.status,
                        "input_data": step.input_data,
                        "output_data": step.output_data,
                        "error_message": step.error_message
                    },
                    timestamp=datetime.now(timezone.utc)
                )
                yield f"data: {event.model_dump_json()}\n\n"
            
            last_step_count = len(execution.steps)
            
            # Check for human tasks
            for task in execution.human_tasks:
                if task.status == "pending":
                    event = ExecutionStreamEvent(
                        type="human_task",
                        execution_id=execution_id,
                        step_name=task.step_name,
                        data={
                            "task_id": str(task.id),
                            "title": task.title,
                            "description": task.description,
                            "context": task.context,
                            "required_action": task.required_action,
                            "options": task.options
                        },
                        timestamp=datetime.now(timezone.utc)
                    )
                    yield f"data: {event.model_dump_json()}\n\n"
            
            if execution.status in ["completed", "failed", "cancelled"]:
                event = ExecutionStreamEvent(
                    type="execution_complete",
                    execution_id=execution_id,
                    data={"status": execution.status, "output_data": execution.output_data, "error_message": execution.error_message},
                    timestamp=datetime.now(timezone.utc)
                )
                yield f"data: {event.model_dump_json()}\n\n"
                break
    
    return StreamingResponse(event_generator(), media_type="text/event-stream")


# Human Task routes
task_router = APIRouter(prefix="/human-tasks", tags=["Human Tasks"])


@task_router.get("", response_model=List[HumanTaskResponse])
async def list_tasks(
    status: Optional[str] = None,
    user_id: UUID = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    task_service = HumanTaskService(db)
    tasks = await task_service.get_user_tasks(user_id, status)
    return tasks


@task_router.get("/org", response_model=List[HumanTaskResponse])
async def list_org_tasks(
    status: Optional[str] = None,
    org_id: UUID = Depends(get_current_org),
    db: AsyncSession = Depends(get_db)
):
    task_service = HumanTaskService(db)
    tasks = await task_service.get_org_tasks(org_id, status)
    return tasks


@task_router.get("/{task_id}", response_model=HumanTaskResponse)
async def get_task(task_id: UUID, user_id: UUID = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    task_service = HumanTaskService(db)
    task = await task_service.get_task(task_id)
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return task


@task_router.post("/{task_id}/respond", response_model=HumanTaskResponse)
async def respond_to_task(task_id: UUID, response: HumanTaskSubmit, user_id: UUID = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    task_service = HumanTaskService(db)
    try:
        task = await task_service.submit_response(task_id, response, user_id)
    except PermissionError:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not assigned to this task")
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return task


# API Key routes
apikey_router = APIRouter(prefix="/api-keys", tags=["API Keys"])


@apikey_router.get("", response_model=List[APIKeyResponse])
async def list_api_keys(org_id: UUID = Depends(get_current_org), db: AsyncSession = Depends(get_db)):
    api_key_service = APIKeyService(db)
    return await api_key_service.get_keys(org_id)


@apikey_router.post("", response_model=APIKeyWithSecret, status_code=status.HTTP_201_CREATED)
async def create_api_key(key_data: APIKeyCreate, org_id: UUID = Depends(get_current_org), user_id: UUID = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    api_key_service = APIKeyService(db)
    api_key, secret = await api_key_service.create_key(org_id, key_data, user_id)
    
    audit_service = AuditService(db)
    await audit_service.log_action(org_id, "api_key_created", user_id, "api_key", api_key.id, new_values={"name": api_key.name})
    
    response = APIKeyWithSecret.model_validate(api_key)
    response.secret = secret
    return response


@apikey_router.delete("/{key_id}")
async def revoke_api_key(key_id: UUID, org_id: UUID = Depends(get_current_org), user_id: UUID = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    api_key_service = APIKeyService(db)
    success = await api_key_service.revoke_key(key_id, org_id)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="API key not found")
    
    audit_service = AuditService(db)
    await audit_service.log_action(org_id, "api_key_revoked", user_id, "api_key", key_id)
    
    return {"message": "API key revoked"}


# Audit routes
audit_router = APIRouter(prefix="/audit", tags=["Audit Logs"])


@audit_router.get("", response_model=PaginatedResponse)
async def list_audit_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    org_id: UUID = Depends(get_current_org),
    db: AsyncSession = Depends(get_db)
):
    audit_service = AuditService(db)
    logs, total = await audit_service.get_audit_logs(org_id, page, page_size)
    return PaginatedResponse(
        items=logs,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size
    )


# Agent Registry routes (for marketplace integration)
registry_router = APIRouter(prefix="/registry", tags=["Agent Registry"])


@registry_router.get("/agents")
async def list_registry_agents():
    return agent_registry.list_agents()


@registry_router.post("/execute/{agent_key}")
async def execute_agent(agent_key: str, input_data: dict, config: dict = None, thread_id: str = None):
    try:
        result = await agent_registry.execute(agent_key, input_data, config, thread_id)
        return {"result": result}
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@registry_router.get("/agents/{agent_key}/schema")
async def get_agent_schema(agent_key: str):
    agents = agent_registry.list_agents()
    if agent_key not in agents:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
    return agents[agent_key]["config_schema"]


# Main API router
api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth_router)
api_router.include_router(org_router)
api_router.include_router(agent_router)
api_router.include_router(marketplace_router)
api_router.include_router(template_router)
api_router.include_router(execution_router)
api_router.include_router(task_router)
api_router.include_router(apikey_router)
api_router.include_router(audit_router)
api_router.include_router(registry_router)