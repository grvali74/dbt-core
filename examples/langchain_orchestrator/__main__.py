"""
Entry point for the Monolith Decomposition Orchestrator.

Usage
-----
    # Use the built-in e-commerce example:
    python -m examples.langchain_orchestrator

    # Pipe in your own monolith description:
    python -m examples.langchain_orchestrator < my_system.txt

    # Full output is saved to decomposition_output.json in the working directory.

Environment
-----------
    ANTHROPIC_API_KEY   Required — Anthropic API key.
"""

from __future__ import annotations

import json
import sys

from .orchestrator import MonolithDecompositionOrchestrator
from .schemas import ArchitectureReviewDocument, TaskBreakdown

# ── Built-in example ─────────────────────────────────────────────────────────

_EXAMPLE_MONOLITH = """
System: E-Commerce Platform ("ShopCore")
Tech stack: Ruby on Rails 5.2, PostgreSQL 13, Redis, Sidekiq, Elasticsearch
Age: 12 years old, ~600 k lines of code, 60 active developers across 8 teams

Module breakdown (all in one Rails app, one PostgreSQL database):
- Users & Auth: registration, login, OAuth2, MFA, RBAC
- Product Catalog: products, variants, categories, attributes, full-text search (Elasticsearch)
- Inventory: stock levels, warehouse locations, reservations, low-stock alerts
- Pricing & Promotions: price rules, discounts, coupons, A/B pricing experiments
- Orders: cart, checkout flow, order lifecycle (pending → confirmed → shipped → delivered)
- Payments: Stripe + PayPal integration, refunds, invoicing, fraud signals
- Fulfillment: carrier integrations (FedEx, UPS, DHL), label generation, tracking events
- Notifications: email (SendGrid), SMS (Twilio), push notifications (Firebase)
- Reviews & Ratings: product reviews, seller ratings, ML-based spam moderation
- Analytics & Reporting: sales dashboards, cohort analysis, custom ad-hoc reports
- Admin: back-office portal for ops and CS teams

Current pain points:
- Deployments take 45 minutes and happen only twice per week due to high risk.
- Any change to Orders requires regression-testing Payments, Inventory, and
  Fulfillment — blast radius spans the whole system.
- Inventory and Pricing are bottlenecks at peak load; impossible to scale them
  independently from the monolith.
- 8 teams commit to the same repository; daily merge conflicts; release trains
  are painful and slow.
- Single PostgreSQL instance at 3 TB; write latency is climbing; VACUUM storms
  during peak hours.
- No event audit trail; debugging production incidents requires trawling raw
  DB transaction logs.
- Tech debt: 200-column "orders" table, ActiveRecord callbacks creating hidden
  side-effects across modules, no module-level isolation.
"""


# ── Formatting helpers ────────────────────────────────────────────────────────

def _print_separator(title: str) -> None:
    line = "─" * 70
    print(f"\n{line}")
    print(f"  {title}")
    print(line)


def _print_ard(ard: ArchitectureReviewDocument) -> None:
    _print_separator("ARCHITECTURE REVIEW DOCUMENT")
    print(f"\nTitle : {ard.title}")
    print(f"\nSummary\n{ard.executive_summary}")
    print(f"\nMigration pattern : {ard.migration_pattern}")

    print(f"\nBounded Contexts ({len(ard.bounded_contexts)})")
    for ctx in ard.bounded_contexts:
        print(f"  • {ctx}")

    print(f"\nProposed Services ({len(ard.proposed_services)})")
    for svc in ard.proposed_services:
        print(f"  [{svc.domain}] {svc.name}")
        print(f"    {svc.description[:100]}…" if len(svc.description) > 100 else f"    {svc.description}")

    print(f"\nMigration Phases ({len(ard.migration_phases)})")
    for ph in ard.migration_phases:
        services = ", ".join(ph.services_extracted) if ph.services_extracted else "—"
        print(f"  Phase {ph.phase}: {ph.name}  [{ph.duration_estimate}]")
        print(f"    Services: {services}")

    print(f"\nShared Infrastructure")
    for item in ard.shared_infrastructure:
        print(f"  • {item}")

    print(f"\nRisks")
    for risk in ard.risks:
        print(f"  ⚠  {risk}")


def _print_task_breakdown(breakdown: TaskBreakdown) -> None:
    _print_separator("IMPLEMENTATION TASK BREAKDOWN")
    print(f"\nProject  : {breakdown.project_name}")
    print(f"Duration : {breakdown.total_duration_estimate}")
    print(f"Team     : {breakdown.team_size_recommendation}")

    # Task summary by type
    by_type: dict[str, int] = {}
    for task in breakdown.tasks:
        by_type[task.task_type] = by_type.get(task.task_type, 0) + 1
    print(f"\nTask Summary ({len(breakdown.tasks)} total)")
    for ttype, count in sorted(by_type.items()):
        print(f"  {ttype.upper():10s} {count}")

    print(f"\nSprints ({len(breakdown.sprints)})")
    for sprint in breakdown.sprints:
        print(f"  Sprint {sprint.number:02d}: {sprint.goal}  [{len(sprint.task_ids)} tasks]")

    print(f"\nDefinition of Done")
    for criterion in breakdown.definition_of_done:
        print(f"  ✓ {criterion}")

    if breakdown.notes:
        print(f"\nNotes\n{breakdown.notes}")


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    description = sys.stdin.read().strip() if not sys.stdin.isatty() else _EXAMPLE_MONOLITH.strip()

    print("Monolith Decomposition Orchestrator")
    print("Agents : Software Architect → Tech Lead Engineer")
    print("Model  : claude-opus-4-8 (Anthropic)")
    print("─" * 40)

    orchestrator = MonolithDecompositionOrchestrator()
    final_state = orchestrator.run(description)

    ard: ArchitectureReviewDocument = final_state["ard"]
    breakdown: TaskBreakdown = final_state["task_breakdown"]

    _print_ard(ard)
    _print_task_breakdown(breakdown)

    # Persist full structured output
    output_path = "decomposition_output.json"
    with open(output_path, "w") as fh:
        json.dump(
            {
                "ard": ard.model_dump(),
                "task_breakdown": breakdown.model_dump(),
            },
            fh,
            indent=2,
        )
    print(f"\nFull output saved to: {output_path}")


if __name__ == "__main__":
    main()
