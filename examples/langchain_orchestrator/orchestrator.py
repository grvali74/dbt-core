"""
LangGraph-based multi-agent orchestrator for monolith decomposition.

Workflow
--------

    monolith description
         │
         ▼
    ┌──────────────┐
    │   Architect  │  → ArchitectureReviewDocument (ARD)
    └──────┬───────┘
           │ ARD (JSON)
           ▼
    ┌──────────────┐
    │   Tech Lead  │  → TaskBreakdown
    └──────┬───────┘
           │
           ▼
       final state

The LangGraph StateGraph enforces the sequencing and carries typed artifacts
between nodes so each agent has exactly the context it needs.
"""

from __future__ import annotations

import json
from typing import Optional

from langgraph.graph import END, START, StateGraph
from typing_extensions import TypedDict

from .agents import build_architect_chain, build_tech_lead_chain
from .schemas import ArchitectureReviewDocument, TaskBreakdown


# ── Orchestrator state ────────────────────────────────────────────────────────

class OrchestrationState(TypedDict):
    """Shared state passed between graph nodes."""

    monolith_description: str
    ard: Optional[ArchitectureReviewDocument]
    task_breakdown: Optional[TaskBreakdown]


# ── Node implementations ──────────────────────────────────────────────────────

def _architect_node(state: OrchestrationState) -> dict:
    """
    Software Architect node.

    Receives: ``monolith_description``
    Produces: ``ard`` (ArchitectureReviewDocument)
    """
    print("[Architect] Analysing monolith and producing ARD …", flush=True)

    chain = build_architect_chain()
    ard: ArchitectureReviewDocument = chain.invoke(
        {"monolith_description": state["monolith_description"]}
    )

    print(
        f"[Architect] ARD ready — {len(ard.proposed_services)} services across "
        f"{len(ard.migration_phases)} phases.",
        flush=True,
    )
    return {"ard": ard}


def _tech_lead_node(state: OrchestrationState) -> dict:
    """
    Tech Lead Engineer node.

    Receives: ``ard`` (ArchitectureReviewDocument)
    Produces: ``task_breakdown`` (TaskBreakdown)
    """
    print("[Tech Lead] Reading ARD and planning implementation tasks …", flush=True)

    ard: ArchitectureReviewDocument = state["ard"]
    # Serialise the ARD to JSON so the LLM can read it in a stable, structured form.
    ard_json = json.dumps(ard.model_dump(), indent=2)

    chain = build_tech_lead_chain()
    breakdown: TaskBreakdown = chain.invoke({"ard_json": ard_json})

    epics = sum(1 for t in breakdown.tasks if t.task_type == "epic")
    print(
        f"[Tech Lead] Task breakdown ready — {len(breakdown.tasks)} tasks "
        f"({epics} epics) across {len(breakdown.sprints)} sprints.",
        flush=True,
    )
    return {"task_breakdown": breakdown}


# ── Graph assembly ────────────────────────────────────────────────────────────

def _build_graph() -> StateGraph:
    graph = StateGraph(OrchestrationState)

    graph.add_node("architect", _architect_node)
    graph.add_node("tech_lead", _tech_lead_node)

    graph.add_edge(START, "architect")
    graph.add_edge("architect", "tech_lead")
    graph.add_edge("tech_lead", END)

    return graph.compile()


# ── Public interface ──────────────────────────────────────────────────────────

class MonolithDecompositionOrchestrator:
    """
    Two-agent orchestrator for monolith-to-microservices decomposition.

    Usage
    -----
    >>> orchestrator = MonolithDecompositionOrchestrator()
    >>> result = orchestrator.run(monolith_description)
    >>> ard: ArchitectureReviewDocument = result["ard"]
    >>> plan: TaskBreakdown = result["task_breakdown"]

    Streaming (yields state dict after each node completes)
    -------------------------------------------------------
    >>> for state in orchestrator.stream(monolith_description):
    ...     print(state)
    """

    def __init__(self) -> None:
        self._graph = _build_graph()

    def run(self, monolith_description: str) -> OrchestrationState:
        """Execute the full pipeline and return the final state."""
        initial: OrchestrationState = {
            "monolith_description": monolith_description,
            "ard": None,
            "task_breakdown": None,
        }
        return self._graph.invoke(initial)

    def stream(self, monolith_description: str):
        """
        Stream state updates as each agent completes.

        Each yielded value is a dict containing the keys updated by that node.
        """
        initial: OrchestrationState = {
            "monolith_description": monolith_description,
            "ard": None,
            "task_breakdown": None,
        }
        yield from self._graph.stream(initial)
