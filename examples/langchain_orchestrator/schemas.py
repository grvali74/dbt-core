"""Pydantic output schemas for the monolith decomposition orchestrator."""

from __future__ import annotations

from typing import List, Literal, Optional
from pydantic import BaseModel, Field


# ── Architect Agent output ────────────────────────────────────────────────────

class Microservice(BaseModel):
    """A proposed microservice extracted from the monolith."""

    name: str = Field(description="PascalCase service name, e.g. OrderService")
    domain: str = Field(description="Business domain this service belongs to")
    description: str = Field(description="One-paragraph purpose statement")
    responsibilities: List[str] = Field(
        description="Business capabilities owned by this service"
    )
    data_entities: List[str] = Field(
        description="Database entities / aggregates owned exclusively by this service"
    )
    api_surface: List[str] = Field(
        description="Public contracts exposed: REST endpoints, gRPC methods, or events"
    )
    dependencies: List[str] = Field(
        description="Names of other services this service calls at runtime",
        default_factory=list,
    )
    recommended_stack: List[str] = Field(
        description="Technology recommendations (language, framework, DB)",
        default_factory=list,
    )


class MigrationPhase(BaseModel):
    """A discrete phase in the incremental migration plan."""

    phase: int = Field(description="Ordinal phase number, starting at 1")
    name: str = Field(description="Short phase title")
    objective: str = Field(description="What this phase accomplishes")
    services_extracted: List[str] = Field(
        description="Service names extracted from the monolith in this phase"
    )
    prerequisites: List[str] = Field(
        description="What must exist before this phase can begin",
        default_factory=list,
    )
    duration_estimate: str = Field(description="Calendar estimate, e.g. '6 weeks'")


class ArchitectureReviewDocument(BaseModel):
    """
    ARD produced by the Software Architect agent.

    Describes the target microservices architecture and a phased migration
    strategy from the existing monolith.
    """

    title: str
    executive_summary: str
    current_system_analysis: str = Field(
        description="Assessment of the current monolith: size, coupling, pain points"
    )
    pain_points: List[str] = Field(
        description="Key problems driving the decomposition"
    )
    bounded_contexts: List[str] = Field(
        description="DDD bounded contexts identified in the domain"
    )
    proposed_services: List[Microservice]
    migration_pattern: str = Field(
        description="Primary migration pattern, e.g. 'Strangler Fig', 'Branch by Abstraction'"
    )
    migration_phases: List[MigrationPhase]
    shared_infrastructure: List[str] = Field(
        description="Cross-cutting concerns: API gateway, service mesh, message broker, "
                    "observability stack, secret store, CI/CD pipeline"
    )
    data_strategy: str = Field(
        description="How the monolith DB is decomposed: event sourcing, CDC, dual-write, etc."
    )
    technical_considerations: List[str] = Field(
        description="Distributed systems challenges to address: eventual consistency, "
                    "saga pattern, distributed tracing, etc."
    )
    risks: List[str] = Field(
        description="Key risks with mitigation strategies"
    )
    success_metrics: List[str] = Field(
        description="Measurable outcomes that indicate a successful migration"
    )


# ── Tech Lead Agent output ────────────────────────────────────────────────────

TaskType = Literal["epic", "story", "task", "spike", "chore"]
Priority = Literal["critical", "high", "medium", "low"]


class ImplementationTask(BaseModel):
    """A single actionable work item for the engineering team."""

    id: str = Field(description="Unique identifier, e.g. TASK-001")
    parent_id: Optional[str] = Field(
        description="ID of the parent epic or story, null for top-level epics",
        default=None,
    )
    title: str
    description: str = Field(
        description="Detailed description a mid-level engineer can act on without further context"
    )
    task_type: TaskType
    service: str = Field(
        description="Target service name or 'shared-infrastructure'"
    )
    phase: int = Field(description="Migration phase this task belongs to")
    depends_on: List[str] = Field(
        description="IDs of tasks that must complete before this one starts",
        default_factory=list,
    )
    effort: str = Field(
        description="Estimate in story points or time, e.g. '5 sp', '3 days'"
    )
    priority: Priority
    acceptance_criteria: List[str] = Field(
        description="Conditions that must be true for this task to be done",
        default_factory=list,
    )


class Sprint(BaseModel):
    number: int
    goal: str = Field(description="Single-sentence sprint goal")
    task_ids: List[str] = Field(description="IDs of tasks targeted in this sprint")
    deliverables: List[str] = Field(
        description="Concrete artifacts the team ships at the end of this sprint"
    )


class TaskBreakdown(BaseModel):
    """
    Implementation plan produced by the Tech Lead agent.

    Translates the ARD into a sprint-ready backlog the engineering team
    can pick up immediately.
    """

    project_name: str
    total_duration_estimate: str
    team_size_recommendation: str
    required_roles: List[str] = Field(
        description="Engineering roles needed: backend, frontend, SRE, QA, etc."
    )
    technical_prerequisites: List[str] = Field(
        description="Infrastructure or tooling that must exist before any dev work starts"
    )
    tasks: List[ImplementationTask]
    sprints: List[Sprint]
    definition_of_done: List[str] = Field(
        description="Org-level DoD criteria that apply to every task"
    )
    key_risks: List[str] = Field(
        description="Implementation risks the tech lead has identified"
    )
    notes: str = Field(
        description="Additional guidance for the team on sequencing, parallelism, or gotchas"
    )
