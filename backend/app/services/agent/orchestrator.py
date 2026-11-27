import json
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import Settings
from app.db.models import AgentRun, Shipment, Task
from app.services.agent.explanation_check import check_explanation_numbers
from app.services.agent.llm import LLMClient, LLMError, get_llm_client
from app.services.agent.prompts import SYSTEM_PROMPT, render_run_context_prompt
from app.services.agent.scripted import (
    execute_run_activity,
    finalize_plan_or_question,
    render_template_explanation,
)
from app.services.agent.tools import (
    tool_generate_plan_options,
    tool_get_affected_orders,
    tool_get_inventory_availability,
    tool_get_shipment,
    tool_get_transfer_lanes,
)
from app.services.collaboration import build_run_context, commit_run_output
from app.services.events import append_event

MAX_TOOL_CALLS = 12

TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "get_shipment",
            "description": "Retrieve shipment details including status and current ETA.",
            "parameters": {
                "type": "object",
                "properties": {"shipment_id": {"type": "string"}},
                "required": ["shipment_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_affected_orders",
            "description": "Retrieve customer orders depending on a shipment.",
            "parameters": {
                "type": "object",
                "properties": {"shipment_id": {"type": "string"}},
                "required": ["shipment_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_inventory_availability",
            "description": "Compute per-warehouse availability and staleness for a product.",
            "parameters": {
                "type": "object",
                "properties": {"product_id": {"type": "string"}},
                "required": ["product_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_transfer_lanes",
            "description": "Retrieve inbound transfer lanes and source availability for a warehouse.",
            "parameters": {
                "type": "object",
                "properties": {"to_warehouse_id": {"type": "string"}},
                "required": ["to_warehouse_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "generate_plan_options",
            "description": "Run the deterministic planner against active database constraints.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "publish_plan",
            "description": "Publish the latest compliant plan with an explanation.",
            "parameters": {
                "type": "object",
                "properties": {"explanation": {"type": "string"}},
                "required": ["explanation"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "ask_human",
            "description": "Ask the human how to proceed when no compliant option exists.",
            "parameters": {
                "type": "object",
                "properties": {
                    "prompt": {"type": "string"},
                    "kind": {"type": "string"},
                },
                "required": ["prompt", "kind"],
            },
        },
    },
]


async def _call_llm_with_retry(
    client: LLMClient,
    *,
    messages: list[dict[str, Any]],
    tools: list[dict[str, Any]],
) -> Any:
    try:
        return await client.run_with_tools(messages=messages, tools=tools)
    except LLMError:
        return await client.run_with_tools(messages=messages, tools=tools)


async def run_llm_agent(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    task_id: str,
    run_id: str,
    settings: Settings,
    llm_client: LLMClient | None = None,
) -> None:
    client = llm_client or get_llm_client(settings)

    async with session_factory() as session:
        ctx = await build_run_context(session, task_id)
        run = await session.get(AgentRun, run_id)
        if run is None:
            return
        base_revision = run.base_revision
        task: Task = ctx["task"]
        shipment = await session.get(Shipment, task.subject_shipment_id)
        if shipment is None:
            raise RuntimeError(f"Shipment {task.subject_shipment_id} not found.")
        product_id = shipment.product_id
        dest_wh = shipment.destination_warehouse_id
        evidence_ids: list[str] = list(ctx["reused_activity_ids"])
        tool_results: list[Any] = [act.result for act in ctx["findings_by_tool"].values() if act.result]
        context_prompt = render_run_context_prompt(ctx)

    messages: list[dict[str, Any]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": context_prompt},
    ]

    latest_plan: dict[str, Any] | None = None
    tool_calls_count = 0
    delay_ms = settings.agent_step_min_duration_ms
    stale_hours = settings.stale_inventory_hours

    while tool_calls_count < MAX_TOOL_CALLS:
        resp = await _call_llm_with_retry(client, messages=messages, tools=TOOL_DEFINITIONS)
        if not resp.tool_calls:
            if latest_plan is not None:
                prose = resp.content or render_template_explanation(latest_plan)
                await _finalize_with_explanation_check(
                    session_factory,
                    task_id=task_id,
                    run_id=run_id,
                    base_revision=base_revision,
                    plan_result=latest_plan,
                    prose=prose,
                    tool_results=tool_results,
                    stale_hours=stale_hours,
                )
                return
            raise RuntimeError("LLM finished without generating or publishing a plan.")

        assistant_msg: dict[str, Any] = {
            "role": "assistant",
            "content": resp.content,
            "tool_calls": [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {"name": tc.name, "arguments": json.dumps(tc.arguments)},
                }
                for tc in resp.tool_calls
            ],
        }
        messages.append(assistant_msg)

        for tc in resp.tool_calls:
            tool_calls_count += 1
            if tool_calls_count > MAX_TOOL_CALLS:
                raise RuntimeError("Exceeded maximum of 12 tool calls in a single run.")

            if tc.name == "get_shipment":
                sid = str(tc.arguments.get("shipment_id", task.subject_shipment_id))
                aid, res, _ = await execute_run_activity(
                    session_factory,
                    task_id=task_id,
                    run_id=run_id,
                    base_revision=base_revision,
                    tool_name="get_shipment",
                    tool_input={"shipment_id": sid},
                    label=f"Checking shipment {sid}",
                    step_delay_ms=delay_ms,
                    fn=lambda s, _sid=sid: tool_get_shipment(s, _sid),
                )
                evidence_ids.append(aid)
                tool_results.append(res)
                messages.append({"role": "tool", "tool_call_id": tc.id, "content": json.dumps(res)})

            elif tc.name == "get_affected_orders":
                sid = str(tc.arguments.get("shipment_id", task.subject_shipment_id))
                aid, res, _ = await execute_run_activity(
                    session_factory,
                    task_id=task_id,
                    run_id=run_id,
                    base_revision=base_revision,
                    tool_name="get_affected_orders",
                    tool_input={"shipment_id": sid},
                    label=f"Finding orders affected by {sid}",
                    step_delay_ms=delay_ms,
                    fn=lambda s, _sid=sid: tool_get_affected_orders(s, _sid),
                )
                evidence_ids.append(aid)
                tool_results.append(res)
                messages.append({"role": "tool", "tool_call_id": tc.id, "content": json.dumps(res)})

            elif tc.name == "get_inventory_availability":
                pid = str(tc.arguments.get("product_id", product_id))
                aid, res, _ = await execute_run_activity(
                    session_factory,
                    task_id=task_id,
                    run_id=run_id,
                    base_revision=base_revision,
                    tool_name="get_inventory_availability",
                    tool_input={"product_id": pid},
                    label=f"Checking inventory availability for {pid}",
                    step_delay_ms=delay_ms,
                    fn=lambda s, _pid=pid: tool_get_inventory_availability(
                        s, _pid, stale_hours=stale_hours
                    ),
                )
                evidence_ids.append(aid)
                tool_results.append(res)
                messages.append({"role": "tool", "tool_call_id": tc.id, "content": json.dumps(res)})

            elif tc.name == "get_transfer_lanes":
                wh = str(tc.arguments.get("to_warehouse_id", dest_wh))
                aid, res, _ = await execute_run_activity(
                    session_factory,
                    task_id=task_id,
                    run_id=run_id,
                    base_revision=base_revision,
                    tool_name="get_transfer_lanes",
                    tool_input={"to_warehouse_id": wh},
                    label=f"Checking transfer lanes into {wh}",
                    step_delay_ms=delay_ms,
                    fn=lambda s, _wh=wh: tool_get_transfer_lanes(
                        s, _wh, product_id, stale_hours=stale_hours
                    ),
                )
                evidence_ids.append(aid)
                tool_results.append(res)
                messages.append({"role": "tool", "tool_call_id": tc.id, "content": json.dumps(res)})

            elif tc.name == "generate_plan_options":
                _, res, _ = await execute_run_activity(
                    session_factory,
                    task_id=task_id,
                    run_id=run_id,
                    base_revision=base_revision,
                    tool_name="generate_plan_options",
                    tool_input={},
                    label="Computing plan options against active constraints",
                    step_delay_ms=delay_ms,
                    fn=lambda s: tool_generate_plan_options(
                        s, task_id, evidence_ids, stale_hours=stale_hours
                    ),
                )
                latest_plan = res
                tool_results.append(res)
                messages.append({"role": "tool", "tool_call_id": tc.id, "content": json.dumps(res)})

            elif tc.name == "publish_plan":
                if latest_plan is None:
                    messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": tc.id,
                            "content": json.dumps({"error": "Call generate_plan_options first."}),
                        }
                    )
                    continue
                if not latest_plan.get("has_compliant_option"):
                    messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": tc.id,
                            "content": json.dumps(
                                {"error": "Refused: no compliant option exists. Call ask_human instead."}
                            ),
                        }
                    )
                    continue
                prose = str(tc.arguments.get("explanation") or "")
                await _finalize_with_explanation_check(
                    session_factory,
                    task_id=task_id,
                    run_id=run_id,
                    base_revision=base_revision,
                    plan_result=latest_plan,
                    prose=prose,
                    tool_results=tool_results,
                    stale_hours=stale_hours,
                )
                return

            elif tc.name == "ask_human":
                if latest_plan is None:
                    messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": tc.id,
                            "content": json.dumps({"error": "Call generate_plan_options first."}),
                        }
                    )
                    continue
                prompt_text = str(tc.arguments.get("prompt") or "")
                await _finalize_with_explanation_check(
                    session_factory,
                    task_id=task_id,
                    run_id=run_id,
                    base_revision=base_revision,
                    plan_result=latest_plan,
                    prose=prompt_text,
                    tool_results=tool_results,
                    question_prompt=prompt_text,
                    stale_hours=stale_hours,
                )
                return

            else:
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": json.dumps({"error": f"Unknown tool '{tc.name}'."}),
                    }
                )

    raise RuntimeError("Exceeded maximum of 12 tool calls in a single run.")


async def _finalize_with_explanation_check(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    task_id: str,
    run_id: str,
    base_revision: int,
    plan_result: dict[str, Any],
    prose: str,
    tool_results: list[Any],
    question_prompt: str | None = None,
    stale_hours: int = 24,
) -> None:
    ok, offending = check_explanation_numbers(prose, tool_results, plan_result)
    if ok and prose.strip():
        explanation = prose.strip()
        source = "llm"
    else:
        explanation = render_template_explanation(plan_result)
        source = "template"
        if not ok:
            async def _record_rejection(session: AsyncSession, task: Task) -> list[dict[str, Any]]:
                ev = await append_event(
                    session,
                    task_id=task_id,
                    event_type="explanation.rejected",
                    actor="system",
                    actor_id=None,
                    revision=task.revision,
                    run_id=run_id,
                    payload={
                        "run_id": run_id,
                        "reason": "Ungrounded figure(s) not present in tool results",
                        "offending_figures": offending,
                    },
                )
                return [ev]

            await commit_run_output(
                session_factory,
                task_id=task_id,
                run_id=run_id,
                base_revision=base_revision,
                write_fn=_record_rejection,
            )

    await finalize_plan_or_question(
        session_factory,
        task_id=task_id,
        run_id=run_id,
        base_revision=base_revision,
        plan_result=plan_result,
        explanation=explanation,
        explanation_source=source,
        question_prompt=explanation if question_prompt is not None else None,
        stale_hours=stale_hours,
    )
