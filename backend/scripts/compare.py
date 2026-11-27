import argparse
import asyncio
import csv
import json
from pathlib import Path
import statistics
from typing import Any

import httpx


async def _wait_for_idle(
    client: httpx.AsyncClient, headers: dict[str, str], task_id: str, timeout: float = 30.0
) -> dict[str, Any]:
    deadline = asyncio.get_running_loop().time() + timeout
    while asyncio.get_running_loop().time() < deadline:
        resp = await client.get(f"/api/v1/tasks/{task_id}", headers=headers)
        resp.raise_for_status()
        data = resp.json()
        if data["status"] in ("awaiting_human", "completed", "failed", "cancelled"):
            return data
        await asyncio.sleep(0.05)
    raise TimeoutError(f"Task {task_id} timed out waiting for idle")


async def run_single_trial(
    client: httpx.AsyncClient,
    *,
    headers: dict[str, str],
    scenario: str,
    condition: str,
    offset: int,
    rep: int,
) -> dict[str, Any]:
    # 1. Reset demo
    r_reset = await client.post(f"/api/v1/admin/reset-demo?scenario={scenario}", headers=headers)
    r_reset.raise_for_status()

    shipment_id = "SHP-1001" if scenario == "S1" else "SHP-1002"
    product_id = "CU-450" if scenario == "S1" else "PV-220"
    cust_id = "CUST-APEX" if scenario == "S1" else "CUST-MARINA"
    dest_wh = "BLR" if scenario == "S1" else "MAA"
    from_wh = "MYS" if scenario == "S1" else "BLR"
    res_qty = 100 if scenario == "S1" else 90
    budget = 4800 if scenario == "S1" else 6000

    # 2. Create task
    r_task = await client.post(
        "/api/v1/tasks",
        headers=headers,
        json={
            "title": f"{shipment_id} delay",
            "goal": f"Investigate {shipment_id} delay and recommend plan.",
            "subject_shipment_id": shipment_id,
            "mode": condition,
        },
    )
    r_task.raise_for_status()
    task_id = r_task.json()["id"]

    # 3. Submit reservation
    if condition == "collaborative":
        if offset > 0:
            await asyncio.sleep(0.02 * offset)
        await client.post(
            f"/api/v1/tasks/{task_id}/constraints",
            headers=headers,
            json={
                "expected_revision": 1,
                "type": "reserve_stock",
                "params": {
                    "product_id": product_id,
                    "customer_id": cust_id,
                    "quantity": res_qty,
                    "warehouse_id": dest_wh,
                },
            },
        )
        state = await _wait_for_idle(client, headers, task_id)
        # 4. Answer question with lane + budget
        if state["open_question"]:
            qid = state["open_question"]["id"]
            await client.post(
                f"/api/v1/tasks/{task_id}/questions/{qid}/answer",
                headers=headers,
                json={
                    "expected_revision": state["revision"],
                    "choice_id": f"lane:{from_wh}-{dest_wh}",
                    "extra_constraints": [
                        {
                            "type": "transport_budget",
                            "params": {"max_cost": budget, "currency": "INR"},
                        }
                    ],
                },
            )
            state = await _wait_for_idle(client, headers, task_id)
    else:
        state = await _wait_for_idle(client, headers, task_id)
        await client.post(
            f"/api/v1/tasks/{task_id}/messages",
            headers=headers,
            json={
                "expected_revision": state["revision"],
                "text": f"Reserve {res_qty} units for {cust_id} at {dest_wh}.",
            },
        )
        state = await _wait_for_idle(client, headers, task_id)
        await client.post(
            f"/api/v1/tasks/{task_id}/messages",
            headers=headers,
            json={
                "expected_revision": state["revision"],
                "text": f"Allow transfer from {from_wh} to {dest_wh} with budget {budget} INR.",
            },
        )
        state = await _wait_for_idle(client, headers, task_id)

    # 5. Select first compliant option and approve
    pv = state["current_plan"]
    compliant_opt = next(o for o in pv["result"]["options"] if o["compliant"])
    r_sel = await client.post(
        f"/api/v1/tasks/{task_id}/plans/{pv['version']}/select",
        headers=headers,
        json={"expected_revision": state["revision"], "option_id": compliant_opt["option_id"]},
    )
    r_sel.raise_for_status()
    ap_id = r_sel.json()["approval"]["id"]
    r_app = await client.post(
        f"/api/v1/approvals/{ap_id}/decision",
        headers=headers,
        json={"decision": "approve", "reason": None},
    )
    r_app.raise_for_status()

    # 6. Export metrics + events
    r_exp = await client.get(f"/api/v1/tasks/{task_id}/export", headers=headers)
    r_exp.raise_for_status()
    return r_exp.json()


async def run_comparison(
    client: httpx.AsyncClient,
    *,
    token: str,
    scenario: str = "S1",
    repetitions: int = 1,
    output_dir: Path,
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    headers = {"Authorization": f"Bearer {token}"}
    rows: list[dict[str, Any]] = []

    for condition in ("collaborative", "baseline"):
        offsets = (1, 2, 3) if condition == "collaborative" else (0,)
        for offset in offsets:
            for rep in range(1, repetitions + 1):
                export = await run_single_trial(
                    client,
                    headers=headers,
                    scenario=scenario,
                    condition=condition,
                    offset=offset,
                    rep=rep,
                )
                json_path = output_dir / f"{condition}-{offset}-{rep}.json"
                json_path.write_text(json.dumps(export, indent=2), encoding="utf-8")
                m = export["metrics"]
                lats = m["replanning_latency_ms"]
                rows.append(
                    {
                        "participant": "auto",
                        "condition": condition,
                        "task": scenario,
                        "correct": 1 if (m["completed"] and m["final_plan_compliant"]) else 0,
                        "completion_s": m["completion_seconds"] or 0,
                        "human_inputs": m["human_inputs"],
                        "rework_cycles": m["rework_cycles"],
                        "replan_latency_ms_median": int(statistics.median(lats)) if lats else 0,
                        "findings_reused": m["findings_reused"],
                        "invalid_actions": m["invalid_action_attempts"],
                        "agent_errors": m["explanations_rejected"],
                        "notes": f"offset={offset};rep={rep};agent_mode={export['agent_mode']}",
                    }
                )

    csv_path = output_dir / "results.csv"
    fieldnames = list(rows[0].keys()) if rows else []
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return csv_path


async def _main() -> None:
    parser = argparse.ArgumentParser(description="Run OVERRIDE API-only comparison.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--token", required=True)
    parser.add_argument("--scenario", default="S1", choices=["S1", "S2"])
    parser.add_argument("--repetitions", type=int, default=10)
    parser.add_argument("--output-dir", default="evaluation/scripted")
    args = parser.parse_args()

    async with httpx.AsyncClient(base_url=args.base_url, timeout=60.0) as client:
        csv_path = await run_comparison(
            client,
            token=args.token,
            scenario=args.scenario,
            repetitions=args.repetitions,
            output_dir=Path(args.output_dir),
        )
        print(f"Wrote {csv_path}")


if __name__ == "__main__":
    asyncio.run(_main())
