"""
Agent factory functions.

Each agent is a LangChain Runnable: prompt | ChatAnthropic.with_structured_output(Schema).
Invoke with a dict of template variables; receive a typed Pydantic model back.
"""

from __future__ import annotations

from langchain_anthropic import ChatAnthropic
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import Runnable

from .schemas import ArchitectureReviewDocument, TaskBreakdown

# Default model: most capable Claude model.
# Opus 4.8 does NOT accept temperature/top_p/top_k — omit them entirely.
_DEFAULT_MODEL = "claude-opus-4-8"


# ── Software Architect Agent ──────────────────────────────────────────────────

_ARCHITECT_SYSTEM = """\
You are a senior software architect with 20+ years of experience decomposing \
large monolithic applications into microservices.

Your expertise spans:
- Domain-Driven Design (DDD): bounded contexts, aggregates, domain events, \
  anti-corruption layers
- Migration patterns: Strangler Fig, Branch by Abstraction, Parallel Run, \
  Big Bang (and why to avoid it)
- Distributed systems: event-driven architecture, saga pattern, CQRS, \
  Event Sourcing, eventual consistency
- Infrastructure: API gateways, service meshes (Istio/Linkerd), message \
  brokers (Kafka, RabbitMQ), observability stacks

Your task is to analyse the monolith described by the user and produce a \
thorough Architecture Review Document (ARD). Be specific and pragmatic — \
your ARD will be handed directly to a tech lead who must translate it into \
a concrete implementation plan for their team.

Guidelines:
- Identify service boundaries using DDD bounded contexts, not technical layers.
- Prefer the Strangler Fig pattern for incremental extraction unless there is \
  a compelling reason for an alternative.
- Each proposed microservice must own its data exclusively (database-per-service).
- Flag data consistency challenges (cross-service transactions, dual-write) \
  and recommend appropriate patterns (outbox, saga, CDC).
- Group services by business domain to keep the phase plan coherent.
"""

_ARCHITECT_HUMAN = """\
Analyse the following monolith system and produce a comprehensive Architecture \
Review Document (ARD):

{monolith_description}
"""


def build_architect_chain(model: str = _DEFAULT_MODEL) -> Runnable:
    """Return an invocable chain: ``{"monolith_description": str} → ArchitectureReviewDocument``."""
    llm = ChatAnthropic(model=model, max_tokens=4096)
    prompt = ChatPromptTemplate.from_messages(
        [("system", _ARCHITECT_SYSTEM), ("human", _ARCHITECT_HUMAN)]
    )
    return prompt | llm.with_structured_output(ArchitectureReviewDocument)


# ── Tech Lead Engineer Agent ──────────────────────────────────────────────────

_TECH_LEAD_SYSTEM = """\
You are a principal tech lead with extensive experience translating \
architectural blueprints into sprint-ready backlogs for large distributed \
system migrations.

Your task is to read the Architecture Review Document (ARD) produced by the \
software architect and create a complete, prioritised implementation plan \
for the engineering team.

The plan MUST cover all work needed to execute the migration:
1. Shared infrastructure setup (CI/CD pipelines, container orchestration, \
   service mesh, API gateway, observability: logging/tracing/metrics)
2. Per-service work: scaffold, domain logic implementation, data migration, \
   API contracts, integration tests
3. Strangler Fig wiring: feature flags, traffic routing, rollback procedures
4. Cross-cutting concerns: auth/authz propagation, distributed tracing \
   instrumentation, secret management
5. Cutover, smoke testing, and decommission of monolith modules

Task-writing rules:
- Tasks must be granular enough that a mid-level engineer can pick one up \
  without further clarification.
- Mark inter-task dependencies explicitly so the team can parallelise safely.
- Group tasks into sprints with clear, single-sentence goals.
- Annotate every task with: type, service, phase, effort, priority, and \
  at least two acceptance criteria.
"""

_TECH_LEAD_HUMAN = """\
Based on the following Architecture Review Document, produce a complete \
implementation task breakdown for the engineering team:

{ard_json}
"""


def build_tech_lead_chain(model: str = _DEFAULT_MODEL) -> Runnable:
    """Return an invocable chain: ``{"ard_json": str} → TaskBreakdown``."""
    llm = ChatAnthropic(model=model, max_tokens=8192)
    prompt = ChatPromptTemplate.from_messages(
        [("system", _TECH_LEAD_SYSTEM), ("human", _TECH_LEAD_HUMAN)]
    )
    return prompt | llm.with_structured_output(TaskBreakdown)
