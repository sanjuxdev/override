from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from app.schemas.constraints import ConstraintSpec


class TaskMode(str, Enum):
    collaborative = "collaborative"
    baseline = "baseline"
    baseline_info = "baseline_info"


class TaskStatus(str, Enum):
    active = "active"
    awaiting_human = "awaiting_human"
    awaiting_approval = "awaiting_approval"
    paused = "paused"
    executing = "executing"
    completed = "completed"
    cancelled = "cancelled"
    failed = "failed"


class RunStatus(str, Enum):
    running = "running"
    completed = "completed"
    superseded = "superseded"
    cancelled = "cancelled"
    failed = "failed"


class RunKind(str, Enum):
    investigate = "investigate"
    replan = "replan"


class ActivityStatus(str, Enum):
    running = "running"
    completed = "completed"
    discarded = "discarded"
    failed = "failed"


class ControlAction(str, Enum):
    pause = "pause"
    resume = "resume"
    cancel = "cancel"
    retry = "retry"


class TaskCreateIn(BaseModel):
    title: str = Field(min_length=1)
    goal: str = Field(min_length=1)
    subject_shipment_id: str = Field(min_length=1)
    mode: TaskMode = TaskMode.collaborative


class ConstraintCreateIn(BaseModel):
    expected_revision: int = Field(ge=1)
    type: str
    params: dict[str, Any]
    source: str = "human_direct"
    source_text: str | None = None


class ConstraintUpdateIn(BaseModel):
    expected_revision: int = Field(ge=1)
    params: dict[str, Any]


class QuestionAnswerIn(BaseModel):
    expected_revision: int = Field(ge=1)
    choice_id: str = Field(min_length=1)
    extra_constraints: list[ConstraintSpec] = Field(default_factory=list)
    note: str | None = None


class ControlIn(BaseModel):
    expected_revision: int = Field(ge=1)
    action: ControlAction


class WhatIfIn(BaseModel):
    add: list[ConstraintSpec] = Field(default_factory=list)
    remove_constraint_ids: list[str] = Field(default_factory=list)


class RejectOptionIn(BaseModel):
    expected_revision: int = Field(ge=1)
    option_id: str = Field(min_length=1)
    reason: str = Field(min_length=1)


class InterventionOut(BaseModel):
    revision: int
    constraint_id: str | None = None
    constraint_ids: list[str] | None = None
    superseded_run_id: str | None = None
    new_run_id: str | None = None
    invalidated_approval_id: str | None = None


class ControlOut(BaseModel):
    status: str
    revision: int
    new_run_id: str | None = None


class TaskSummaryOut(BaseModel):
    id: str
    title: str
    goal: str
    subject_shipment_id: str
    mode: str
    status: str
    revision: int
    created_at: datetime
    updated_at: datetime
