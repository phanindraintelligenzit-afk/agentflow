import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional, List
from uuid import UUID

from sqlalchemy import select, func, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import (
    User, Organization, OrganizationMember, Agent, AgentVersion, 
    AgentExecution, ExecutionStep, HumanTask, AgentTemplate, 
    AgentReview, APIKey, AuditLog
)
from app.schemas import (
    UserCreate, UserUpdate, OrganizationCreate, OrganizationUpdate,
    AgentCreate, AgentUpdate, AgentVersionCreate, ExecutionCreate,
    HumanTaskCreate, HumanTaskSubmit, APIKeyCreate, AgentReviewCreate,
    MarketplaceSearchParams, PageParams
)
from app.core.security import verify_password, get_password_hash, create_access_token, create_refresh_token, decode_token


class UserService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_user(self, user_data: UserCreate) -> User:
        user = User(
            email=user_data.email,
            password_hash=get_password_hash(user_data.password),
            full_name=user_data.full_name,
            provider="email"
        )
        self.db.add(user)
        await self.db.flush()
        return user

    async def get_user_by_email(self, email: str) -> Optional[User]:
        result = await self.db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    async def get_user_by_id(self, user_id: UUID) -> Optional[User]:
        result = await self.db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    async def authenticate(self, email: str, password: str) -> Optional[User]:
        user = await self.get_user_by_email(email)
        if not user or not user.password_hash:
            return None
        if not verify_password(password, user.password_hash):
            return None
        return user

    async def update_user(self, user_id: UUID, user_data: UserUpdate) -> Optional[User]:
        user = await self.get_user_by_id(user_id)
        if not user:
            return None
        for field, value in user_data.model_dump(exclude_unset=True).items():
            setattr(user, field, value)
        user.updated_at = datetime.now(timezone.utc)
        await self.db.flush()
        return user

    async def create_tokens(self, user: User, org_id: Optional[UUID] = None) -> dict:
        access_token = create_access_token({
            "sub": str(user.id),
            "email": user.email,
            "org_id": str(org_id) if org_id else None,
            "scopes": ["read", "write"]
        })
        refresh_token = create_refresh_token({"sub": str(user.id)})
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": 30 * 60
        }


class OrganizationService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_organization(self, org_data: OrganizationCreate, owner_id: UUID) -> Organization:
        org = Organization(
            name=org_data.name,
            slug=org_data.slug,
            description=org_data.description,
            owner_id=owner_id
        )
        self.db.add(org)
        await self.db.flush()
        
        # Add owner as member
        member = OrganizationMember(
            organization_id=org.id,
            user_id=owner_id,
            role="owner"
        )
        self.db.add(member)
        
        # Create default audit log
        audit = AuditLog(
            organization_id=org.id,
            user_id=owner_id,
            action="organization_created",
            resource_type="organization",
            resource_id=org.id,
            new_values={"name": org.name, "slug": org.slug}
        )
        self.db.add(audit)
        
        await self.db.flush()
        return org

    async def get_organization(self, org_id: UUID) -> Optional[Organization]:
        result = await self.db.execute(
            select(Organization).options(selectinload(Organization.members)).where(Organization.id == org_id)
        )
        return result.scalar_one_or_none()

    async def get_user_organizations(self, user_id: UUID) -> List[Organization]:
        result = await self.db.execute(
            select(Organization)
            .join(OrganizationMember, Organization.id == OrganizationMember.organization_id)
            .where(OrganizationMember.user_id == user_id)
        )
        return list(result.scalars().all())

    async def update_organization(self, org_id: UUID, org_data: OrganizationUpdate) -> Optional[Organization]:
        org = await self.get_organization(org_id)
        if not org:
            return None
        for field, value in org_data.model_dump(exclude_unset=True).items():
            setattr(org, field, value)
        org.updated_at = datetime.now(timezone.utc)
        await self.db.flush()
        return org

    async def add_member(self, org_id: UUID, user_id: UUID, role: str = "member") -> OrganizationMember:
        member = OrganizationMember(organization_id=org_id, user_id=user_id, role=role)
        self.db.add(member)
        await self.db.flush()
        return member

    async def get_members(self, org_id: UUID) -> List[OrganizationMember]:
        result = await self.db.execute(
            select(OrganizationMember).options(selectinload(OrganizationMember.user)).where(OrganizationMember.organization_id == org_id)
        )
        return list(result.scalars().all())

    async def update_member_role(self, org_id: UUID, user_id: UUID, role: str) -> Optional[OrganizationMember]:
        result = await self.db.execute(
            select(OrganizationMember).where(
                and_(OrganizationMember.organization_id == org_id, OrganizationMember.user_id == user_id)
            )
        )
        member = result.scalar_one_or_none()
        if not member:
            return None
        member.role = role
        await self.db.flush()
        return member

    async def remove_member(self, org_id: UUID, user_id: UUID) -> bool:
        result = await self.db.execute(
            select(OrganizationMember).where(
                and_(OrganizationMember.organization_id == org_id, OrganizationMember.user_id == user_id)
            )
        )
        member = result.scalar_one_or_none()
        if not member:
            return False
        await self.db.delete(member)
        return True


class AgentService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_agent(self, org_id: UUID, agent_data: AgentCreate, user_id: UUID) -> Agent:
        agent = Agent(
            organization_id=org_id,
            name=agent_data.name,
            slug=agent_data.slug,
            description=agent_data.description,
            category=agent_data.category,
            tags=agent_data.tags,
            manifest=agent_data.manifest,
            icon=agent_data.icon
        )
        self.db.add(agent)
        await self.db.flush()
        
        # Create initial version
        version = AgentVersion(
            agent_id=agent.id,
            version="1.0.0",
            manifest=agent_data.manifest,
            changelog="Initial version"
        )
        self.db.add(version)
        await self.db.flush()
        return agent

    async def get_agent(self, agent_id: UUID) -> Optional[Agent]:
        result = await self.db.execute(
            select(Agent).options(selectinload(Agent.organization)).where(Agent.id == agent_id)
        )
        return result.scalar_one_or_none()

    async def get_org_agents(self, org_id: UUID, page: int = 1, page_size: int = 20) -> tuple[List[Agent], int]:
        query = select(Agent).where(Agent.organization_id == org_id)
        count_query = select(func.count()).select_from(Agent).where(Agent.organization_id == org_id)
        
        total = (await self.db.execute(count_query)).scalar() or 0
        
        result = await self.db.execute(
            query.order_by(Agent.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return list(result.scalars().all()), total

    async def update_agent(self, agent_id: UUID, agent_data: AgentUpdate) -> Optional[Agent]:
        agent = await self.get_agent(agent_id)
        if not agent:
            return None
        for field, value in agent_data.model_dump(exclude_unset=True).items():
            setattr(agent, field, value)
        agent.updated_at = datetime.now(timezone.utc)
        await self.db.flush()
        return agent

    async def publish_agent(self, agent_id: UUID) -> Optional[Agent]:
        agent = await self.get_agent(agent_id)
        if not agent:
            return None
        agent.is_public = True
        agent.updated_at = datetime.now(timezone.utc)
        await self.db.flush()
        return agent

    async def create_version(self, agent_id: UUID, version_data: AgentVersionCreate) -> Optional[AgentVersion]:
        agent = await self.get_agent(agent_id)
        if not agent:
            return None
        
        # Check if version exists
        existing = await self.db.execute(
            select(AgentVersion).where(and_(AgentVersion.agent_id == agent_id, AgentVersion.version == version_data.version))
        )
        if existing.scalar_one_or_none():
            raise ValueError("Version already exists")
        
        version = AgentVersion(
            agent_id=agent_id,
            version=version_data.version,
            manifest=version_data.manifest,
            changelog=version_data.changelog,
            docker_image=version_data.docker_image
        )
        self.db.add(version)
        
        # Update agent's current version
        agent.version = version_data.version
        agent.manifest = version_data.manifest
        agent.updated_at = datetime.now(timezone.utc)
        
        await self.db.flush()
        return version

    async def search_marketplace(self, params: MarketplaceSearchParams) -> tuple[List[Agent], int]:
        query = select(Agent).where(Agent.is_public == True)
        
        if params.category:
            query = query.where(Agent.category == params.category)
        if params.is_verified is not None:
            query = query.where(Agent.is_verified == params.is_verified)
        if params.tags:
            query = query.where(Agent.tags.overlap(params.tags))
        if params.query:
            query = query.where(
                or_(
                    Agent.name.ilike(f"%{params.query}%"),
                    Agent.description.ilike(f"%{params.query}%")
                )
            )
        
        # Sorting
        sort_col = getattr(Agent, params.sort_by, Agent.created_at)
        if params.sort_order == "desc":
            query = query.order_by(sort_col.desc())
        else:
            query = query.order_by(sort_col.asc())
        
        count_query = select(func.count()).select_from(query.subquery())
        total = (await self.db.execute(count_query)).scalar() or 0
        
        result = await self.db.execute(
            query.offset((params.page - 1) * params.page_size).limit(params.page_size)
        )
        return list(result.scalars().all()), total

    async def add_review(self, agent_id: UUID, user_id: UUID, review_data: AgentReviewCreate) -> AgentReview:
        # Check existing review
        existing = await self.db.execute(
            select(AgentReview).where(and_(AgentReview.agent_id == agent_id, AgentReview.user_id == user_id))
        )
        if existing.scalar_one_or_none():
            raise ValueError("User already reviewed this agent")
        
        review = AgentReview(
            agent_id=agent_id,
            user_id=user_id,
            rating=str(review_data.rating),
            title=review_data.title,
            body=review_data.body
        )
        self.db.add(review)
        
        # Update agent rating
        await self._update_agent_rating(agent_id)
        
        await self.db.flush()
        return review

    async def _update_agent_rating(self, agent_id: UUID):
        result = await self.db.execute(
            select(func.avg(AgentReview.rating.cast(int))).where(AgentReview.agent_id == agent_id)
        )
        avg_rating = result.scalar()
        if avg_rating:
            agent = await self.get_agent(agent_id)
            if agent:
                agent.rating = f"{avg_rating:.2f}"


class AgentTemplateService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_templates(self, category: Optional[str] = None, featured_only: bool = False) -> List[AgentTemplate]:
        query = select(AgentTemplate)
        if category:
            query = query.where(AgentTemplate.category == category)
        if featured_only:
            query = query.where(AgentTemplate.is_featured == True)
        query = query.order_by(AgentTemplate.is_featured.desc(), AgentTemplate.created_at.desc())
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_template(self, template_id: UUID) -> Optional[AgentTemplate]:
        result = await self.db.execute(select(AgentTemplate).where(AgentTemplate.id == template_id))
        return result.scalar_one_or_none()

    async def get_template_by_slug(self, slug: str) -> Optional[AgentTemplate]:
        result = await self.db.execute(select(AgentTemplate).where(AgentTemplate.slug == slug))
        return result.scalar_one_or_none()


class ExecutionService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_execution(self, org_id: UUID, execution_data: ExecutionCreate, user_id: UUID) -> AgentExecution:
        # Get agent for version
        from app.agents import AGENT_REGISTRY
        
        agent = None
        agent_version = execution_data.agent_version
        if execution_data.agent_id:
            result = await self.db.execute(select(Agent).where(Agent.id == execution_data.agent_id))
            agent = result.scalar_one_or_none()
            if agent and not agent_version:
                agent_version = agent.version
        
        execution = AgentExecution(
            organization_id=org_id,
            agent_id=execution_data.agent_id,
            agent_version=agent_version,
            input_data=execution_data.input_data,
            config=execution_data.config,
            started_by_id=user_id,
            status="pending"
        )
        self.db.add(execution)
        await self.db.flush()
        return execution

    async def get_execution(self, execution_id: UUID) -> Optional[AgentExecution]:
        result = await self.db.execute(
            select(AgentExecution)
            .options(
                selectinload(AgentExecution.steps),
                selectinload(AgentExecution.human_tasks)
            )
            .where(AgentExecution.id == execution_id)
        )
        return result.scalar_one_or_none()

    async def get_org_executions(self, org_id: UUID, page: int = 1, page_size: int = 20, status: Optional[str] = None) -> tuple[List[AgentExecution], int]:
        query = select(AgentExecution).where(AgentExecution.organization_id == org_id)
        if status:
            query = query.where(AgentExecution.status == status)
        
        count_query = select(func.count()).select_from(query.subquery())
        total = (await self.db.execute(count_query)).scalar() or 0
        
        result = await self.db.execute(
            query.order_by(AgentExecution.started_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return list(result.scalars().all()), total

    async def update_execution_status(self, execution_id: UUID, status: str, output_data: Optional[dict] = None, error: Optional[str] = None) -> Optional[AgentExecution]:
        execution = await self.get_execution(execution_id)
        if not execution:
            return None
        execution.status = status
        if output_data:
            execution.output_data = output_data
        if error:
            execution.error_message = error
        if status in ["completed", "failed", "cancelled"]:
            execution.completed_at = datetime.now(timezone.utc)
        await self.db.flush()
        return execution

    async def create_step(self, execution_id: UUID, step_name: str, node_name: Optional[str] = None) -> ExecutionStep:
        step = ExecutionStep(
            execution_id=execution_id,
            step_name=step_name,
            node_name=node_name,
            status="running",
            started_at=datetime.now(timezone.utc)
        )
        self.db.add(step)
        await self.db.flush()
        return step

    async def complete_step(self, step_id: UUID, status: str, output_data: Optional[dict] = None, error: Optional[str] = None) -> Optional[ExecutionStep]:
        result = await self.db.execute(select(ExecutionStep).where(ExecutionStep.id == step_id))
        step = result.scalar_one_or_none()
        if not step:
            return None
        step.status = status
        step.completed_at = datetime.now(timezone.utc)
        if step.started_at:
            duration = (step.completed_at - step.started_at).total_seconds() * 1000
            step.duration_ms = str(int(duration))
        if output_data:
            step.output_data = output_data
        if error:
            step.error_message = error
        await self.db.flush()
        return step


class HumanTaskService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_task(self, task_data: HumanTaskCreate) -> HumanTask:
        task = HumanTask(
            execution_id=task_data.execution_id,
            step_name=task_data.step_name,
            assigned_to_id=task_data.assigned_to_id,
            organization_id=task_data.organization_id,
            title=task_data.title,
            description=task_data.description,
            context=task_data.context,
            required_action=task_data.required_action,
            options=task_data.options,
            expires_at=task_data.expires_at
        )
        self.db.add(task)
        await self.db.flush()
        return task

    async def get_task(self, task_id: UUID) -> Optional[HumanTask]:
        result = await self.db.execute(
            select(HumanTask).options(selectinload(HumanTask.assigned_to)).where(HumanTask.id == task_id)
        )
        return result.scalar_one_or_none()

    async def get_user_tasks(self, user_id: UUID, status: Optional[str] = None) -> List[HumanTask]:
        query = select(HumanTask).where(HumanTask.assigned_to_id == user_id)
        if status:
            query = query.where(HumanTask.status == status)
        query = query.order_by(HumanTask.created_at.desc())
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_org_tasks(self, org_id: UUID, status: Optional[str] = None) -> List[HumanTask]:
        query = select(HumanTask).where(HumanTask.organization_id == org_id)
        if status:
            query = query.where(HumanTask.status == status)
        query = query.order_by(HumanTask.created_at.desc())
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def submit_response(self, task_id: UUID, response_data: HumanTaskSubmit, user_id: UUID) -> Optional[HumanTask]:
        task = await self.get_task(task_id)
        if not task:
            return None
        if task.assigned_to_id != user_id:
            raise PermissionError("Not assigned to this user")
        if task.status != "pending":
            raise ValueError("Task already completed")
        
        task.response = response_data.response
        task.status = "completed"
        task.completed_at = datetime.now(timezone.utc)
        await self.db.flush()
        return task


class APIKeyService:
    def __init__(self, db: AsyncSession):
        self.db = db

    def _generate_key(self) -> tuple[str, str, str]:
        prefix = "agf"
        random_part = secrets.token_urlsafe(24)
        full_key = f"{prefix}_{random_part}"
        key_hash = hashlib.sha256(full_key.encode()).hexdigest()
        key_prefix = f"{prefix}_{random_part[:8]}"
        return full_key, key_hash, key_prefix

    async def create_key(self, org_id: UUID, key_data: APIKeyCreate, user_id: UUID) -> tuple[APIKey, str]:
        full_key, key_hash, key_prefix = self._generate_key()
        
        api_key = APIKey(
            organization_id=org_id,
            name=key_data.name,
            key_hash=key_hash,
            key_prefix=key_prefix,
            scopes=key_data.scopes,
            expires_at=key_data.expires_at
        )
        self.db.add(api_key)
        await self.db.flush()
        return api_key, full_key

    async def get_keys(self, org_id: UUID) -> List[APIKey]:
        result = await self.db.execute(
            select(APIKey).where(and_(APIKey.organization_id == org_id, APIKey.revoked_at.is_(None)))
        )
        return list(result.scalars().all())

    async def revoke_key(self, key_id: UUID, org_id: UUID) -> bool:
        result = await self.db.execute(
            select(APIKey).where(and_(APIKey.id == key_id, APIKey.organization_id == org_id))
        )
        key = result.scalar_one_or_none()
        if not key:
            return False
        key.revoked_at = datetime.now(timezone.utc)
        await self.db.flush()
        return True

    async def validate_key(self, key_hash: str) -> Optional[APIKey]:
        result = await self.db.execute(
            select(APIKey).where(and_(APIKey.key_hash == key_hash, APIKey.revoked_at.is_(None)))
        )
        return result.scalar_one_or_none()


class AuditService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def log_action(
        self,
        org_id: UUID,
        action: str,
        user_id: Optional[UUID] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[UUID] = None,
        old_values: Optional[dict] = None,
        new_values: Optional[dict] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ):
        audit = AuditLog(
            organization_id=org_id,
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            old_values=old_values,
            new_values=new_values,
            ip_address=ip_address,
            user_agent=user_agent
        )
        self.db.add(audit)
        await self.db.flush()

    async def get_audit_logs(self, org_id: UUID, page: int = 1, page_size: int = 50) -> tuple[List[AuditLog], int]:
        query = select(AuditLog).where(AuditLog.organization_id == org_id).order_by(AuditLog.created_at.desc())
        count_query = select(func.count()).select_from(query.subquery())
        total = (await self.db.execute(count_query)).scalar() or 0
        
        result = await self.db.execute(query.offset((page - 1) * page_size).limit(page_size))
        return list(result.scalars().all()), total