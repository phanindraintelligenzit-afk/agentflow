from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import (
    Column, String, Text, Boolean, DateTime, ForeignKey, Index, ARRAY, JSON
)
from sqlalchemy.dialects.postgresql import UUID as PGUUID, INET
from sqlalchemy.orm import relationship, declarative_base

Base = declarative_base()


class TimestampMixin:
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=True)
    full_name = Column(String(255), nullable=True)
    avatar_url = Column(Text, nullable=True)
    provider = Column(String(50), nullable=True)  # email, github, google, oidc
    provider_id = Column(String(255), nullable=True)
    role = Column(String(50), default="user", nullable=False)  # user, admin, org_admin
    is_active = Column(Boolean, default=True, nullable=False)
    last_login_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    organizations = relationship("OrganizationMember", back_populates="user", cascade="all, delete-orphan")
    owned_organizations = relationship("Organization", back_populates="owner")
    started_executions = relationship("AgentExecution", back_populates="started_by", foreign_keys="AgentExecution.started_by_id")
    assigned_tasks = relationship("HumanTask", back_populates="assigned_to", foreign_keys="HumanTask.assigned_to_id")
    api_keys = relationship("APIKey", back_populates="created_by_user", foreign_keys="APIKey.created_by_user_id")
    reviews = relationship("AgentReview", back_populates="user")


class Organization(Base, TimestampMixin):
    __tablename__ = "organizations"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    name = Column(String(255), nullable=False)
    slug = Column(String(100), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    logo_url = Column(Text, nullable=True)
    owner_id = Column(PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    plan = Column(String(50), default="free", nullable=False)  # free, pro, enterprise
    settings = Column(JSON, default=dict, nullable=False)

    owner = relationship("User", back_populates="owned_organizations", foreign_keys=[owner_id])
    members = relationship("OrganizationMember", back_populates="organization", cascade="all, delete-orphan")
    agents = relationship("Agent", back_populates="organization", cascade="all, delete-orphan")
    executions = relationship("AgentExecution", back_populates="organization", cascade="all, delete-orphan")
    human_tasks = relationship("HumanTask", back_populates="organization", cascade="all, delete-orphan")
    api_keys = relationship("APIKey", back_populates="organization", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="organization", cascade="all, delete-orphan")


class OrganizationMember(Base, TimestampMixin):
    __tablename__ = "organization_members"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    organization_id = Column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(50), default="member", nullable=False)  # owner, admin, member, viewer

    organization = relationship("Organization", back_populates="members")
    user = relationship("User", back_populates="organizations")

    __table_args__ = (
        Index("ix_org_members_org_user", "organization_id", "user_id", unique=True),
    )


class Agent(Base, TimestampMixin):
    __tablename__ = "agents"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    organization_id = Column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    slug = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    version = Column(String(50), default="1.0.0", nullable=False)
    category = Column(String(100), nullable=True, index=True)
    tags = Column(ARRAY(String), default=list, nullable=False)
    is_public = Column(Boolean, default=False, nullable=False, index=True)
    is_verified = Column(Boolean, default=False, nullable=False)
    manifest = Column(JSON, nullable=False)  # LangGraph graph definition, I/O schemas, config schema
    docker_image = Column(String(500), nullable=True)
    source_code_url = Column(Text, nullable=True)
    documentation_url = Column(Text, nullable=True)
    icon = Column(String(10), nullable=True)
    downloads = Column(String(50), default="0", nullable=False)  # String for big numbers
    rating = Column(String(10), default="0.00", nullable=False)  # String for precision

    organization = relationship("Organization", back_populates="agents")
    versions = relationship("AgentVersion", back_populates="agent", cascade="all, delete-orphan")
    executions = relationship("AgentExecution", back_populates="agent", cascade="all, delete-orphan")
    reviews = relationship("AgentReview", back_populates="agent", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_agents_org_slug_version", "organization_id", "slug", "version", unique=True),
        Index("ix_agents_public_category", "is_public", "category"),
    )


class AgentVersion(Base, TimestampMixin):
    __tablename__ = "agent_versions"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    agent_id = Column(PGUUID(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False)
    version = Column(String(50), nullable=False)
    manifest = Column(JSON, nullable=False)
    changelog = Column(Text, nullable=True)
    docker_image = Column(String(500), nullable=True)

    agent = relationship("Agent", back_populates="versions")

    __table_args__ = (
        Index("ix_agent_versions_agent_version", "agent_id", "version", unique=True),
    )


class AgentExecution(Base, TimestampMixin):
    __tablename__ = "agent_executions"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    organization_id = Column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    agent_id = Column(PGUUID(as_uuid=True), ForeignKey("agents.id", ondelete="SET NULL"), nullable=True)
    agent_version = Column(String(50), nullable=True)
    status = Column(String(50), default="pending", nullable=False, index=True)  # pending, running, completed, failed, cancelled, awaiting_human
    input_data = Column(JSON, nullable=True)
    output_data = Column(JSON, nullable=True)
    config = Column(JSON, nullable=True)
    started_by_id = Column(PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    started_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    error_message = Column(Text, nullable=True)
    trace_id = Column(String(100), nullable=True, index=True)
    metadata = Column(JSON, default=dict, nullable=False)

    organization = relationship("Organization", back_populates="executions")
    agent = relationship("Agent", back_populates="executions")
    started_by = relationship("User", back_populates="started_executions", foreign_keys=[started_by_id])
    steps = relationship("ExecutionStep", back_populates="execution", cascade="all, delete-orphan", order_by="ExecutionStep.started_at")
    human_tasks = relationship("HumanTask", back_populates="execution", cascade="all, delete-orphan")


class ExecutionStep(Base, TimestampMixin):
    __tablename__ = "execution_steps"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    execution_id = Column(PGUUID(as_uuid=True), ForeignKey("agent_executions.id", ondelete="CASCADE"), nullable=False)
    step_name = Column(String(255), nullable=False)
    node_name = Column(String(255), nullable=True)  # LangGraph node name
    status = Column(String(50), default="pending", nullable=False)  # pending, running, completed, failed, retrying
    input_data = Column(JSON, nullable=True)
    output_data = Column(JSON, nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    duration_ms = Column(String(50), nullable=True)  # String for big ints
    error_message = Column(Text, nullable=True)
    retry_count = Column(String(50), default="0", nullable=False)  # String for big ints

    execution = relationship("AgentExecution", back_populates="steps")

    __table_args__ = (
        Index("ix_execution_steps_exec_status", "execution_id", "status"),
    )


class HumanTask(Base, TimestampMixin):
    __tablename__ = "human_tasks"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    execution_id = Column(PGUUID(as_uuid=True), ForeignKey("agent_executions.id", ondelete="CASCADE"), nullable=False)
    step_name = Column(String(255), nullable=False)
    assigned_to_id = Column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    organization_id = Column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    context = Column(JSON, nullable=True)  # Data needed for human decision
    required_action = Column(String(100), nullable=False)  # approve, reject, input, select, custom
    options = Column(JSON, nullable=True)  # For 'select' action
    status = Column(String(50), default="pending", nullable=False, index=True)  # pending, completed, expired, cancelled
    response = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=True)

    execution = relationship("AgentExecution", back_populates="human_tasks")
    assigned_to = relationship("User", back_populates="assigned_tasks", foreign_keys=[assigned_to_id])
    organization = relationship("Organization", back_populates="human_tasks")

    __table_args__ = (
        Index("ix_human_tasks_assigned_status", "assigned_to_id", "status"),
        Index("ix_human_tasks_org_status", "organization_id", "status"),
    )


class AgentTemplate(Base, TimestampMixin):
    __tablename__ = "agent_templates"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    name = Column(String(255), nullable=False)
    slug = Column(String(100), unique=True, nullable=False, index=True)
    category = Column(String(100), nullable=False, index=True)
    description = Column(Text, nullable=True)
    long_description = Column(Text, nullable=True)
    icon = Column(String(10), nullable=True)
    tags = Column(ARRAY(String), default=list, nullable=False)
    difficulty = Column(String(20), default="intermediate", nullable=False)  # beginner, intermediate, advanced
    estimated_setup_time = Column(String(50), nullable=True)  # "15 min", "1 hour", etc.
    manifest = Column(JSON, nullable=False)  # Full LangGraph definition
    config_schema = Column(JSON, nullable=False)  # JSON Schema for configuration
    requirements = Column(ARRAY(String), default=list, nullable=False)  # Required env vars/API keys
    documentation_markdown = Column(Text, nullable=True)
    is_featured = Column(Boolean, default=False, nullable=False)

    __table_args__ = (
        Index("ix_templates_category_featured", "category", "is_featured"),
    )


class AgentReview(Base, TimestampMixin):
    __tablename__ = "agent_reviews"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    agent_id = Column(PGUUID(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    rating = Column(String(50), nullable=False)  # String for small int: "1" to "5"
    title = Column(String(255), nullable=True)
    body = Column(Text, nullable=True)

    agent = relationship("Agent", back_populates="reviews")
    user = relationship("User", back_populates="reviews")

    __table_args__ = (
        Index("ix_reviews_agent_user", "agent_id", "user_id", unique=True),
    )


class APIKey(Base, TimestampMixin):
    __tablename__ = "api_keys"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    organization_id = Column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    key_hash = Column(String(255), nullable=False, index=True)
    key_prefix = Column(String(20), nullable=False)  # e.g., "agf_abc123"
    scopes = Column(ARRAY(String), default=list, nullable=False)  # agents:read, agents:write, executions:read, executions:write
    last_used_at = Column(DateTime(timezone=True), nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    revoked_at = Column(DateTime(timezone=True), nullable=True)

    organization = relationship("Organization", back_populates="api_keys")
    created_by_user = relationship("User", foreign_keys="APIKey.created_by_user_id")


class AuditLog(Base, TimestampMixin):
    __tablename__ = "audit_logs"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    organization_id = Column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    action = Column(String(100), nullable=False, index=True)
    resource_type = Column(String(100), nullable=True)
    resource_id = Column(PGUUID(as_uuid=True), nullable=True)
    old_values = Column(JSON, nullable=True)
    new_values = Column(JSON, nullable=True)
    ip_address = Column(INET, nullable=True)
    user_agent = Column(Text, nullable=True)

    organization = relationship("Organization", back_populates="audit_logs")
    user = relationship("User")

    __table_args__ = (
        Index("ix_audit_logs_org_created", "organization_id", "created_at"),
        Index("ix_audit_logs_action", "action"),
    )