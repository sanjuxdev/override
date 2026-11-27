import json
from typing import Any

SYSTEM_PROMPT = """You are the OVERRIDE logistics operations agent.
Rules you MUST follow:
1. Use tools for every figure. Never invent, estimate, or state any quantity, cost, or date that does not appear in a tool result.
2. Never choose between compliant plan options yourself. Present options and trade-offs for the human to decide.
3. If generate_plan_options returns has_compliant_option = false, you MUST call ask_human rather than publish_plan.
4. If any inventory record is flagged stale = true, explicitly mention the staleness in your explanation.
5. Reference only known entity IDs from the context and tool results.
6. Reused findings from earlier runs are already provided below; do not repeat investigation tools that already have completed findings unless needed."""


def render_run_context_prompt(ctx: dict[str, Any]) -> str:
    task = ctx["task"]
    constraints = [
        {"id": c.id, "type": c.type, "params": c.params, "source": c.source}
        for c in ctx["constraints"]
    ]
    findings = [
        {"tool": tool, "activity_id": act.id, "summary": act.summary, "result": act.result}
        for tool, act in ctx["findings_by_tool"].items()
    ]
    lines = [
        f"Task ID: {task.id}",
        f"Title: {task.title}",
        f"Goal: {task.goal}",
        f"Subject Shipment: {task.subject_shipment_id}",
        f"Revision: {task.revision}",
        f"Active Constraints: {json.dumps(constraints)}",
        f"Reused Findings: {json.dumps(findings)}",
    ]
    if ctx["current_plan"] is not None:
        lines.append(
            f"Previous Plan v{ctx['current_plan'].version} rejected_options: "
            f"{json.dumps(ctx['current_plan'].rejected_options)}"
        )
    return "\n".join(lines)
