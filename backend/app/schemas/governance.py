from datetime import datetime
from typing import Any

from pydantic import BaseModel


class GlobalApprovalOut(BaseModel):
    id: str
    task_id: str
    task_title: str
    task_revision: int
    plan_version_id: str
    plan_version: int
    option_id: str
    proposed_actions: list[dict[str, Any]]
    expected_state_change: dict[str, Any]
    payload_hash: str
    status: str
    requested_by: str
    decided_by: str | None
    decision_reason: str | None
    created_at: datetime
    decided_at: datetime | None


class GlobalApprovalListOut(BaseModel):
    approvals: list[GlobalApprovalOut]


class GlobalActivityEventOut(BaseModel):
    id: str
    task_id: str
    task_title: str
    seq: int
    type: str
    actor: str
    actor_id: str | None
    revision: int
    run_id: str | None
    payload: dict[str, Any]
    created_at: datetime


class GlobalActivityListOut(BaseModel):
    events: list[GlobalActivityEventOut]


class SettingsOut(BaseModel):
    simulated_data: bool = True
    agent_mode: str
    allow_scripted_agent: bool
    stale_inventory_hours: int
    llm_configured: bool
