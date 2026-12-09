from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class EventRequest(BaseModel):
    event_type: str = Field(min_length=2, max_length=80)
    event_date: date
    total_budget: float = Field(gt=0, le=100_000_000)
    guest_count: int = Field(gt=0, le=100_000)
    stress_test: bool = False

    @field_validator("event_type")
    @classmethod
    def _clean_event_type(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if not cleaned:
            raise ValueError("event_type is required")
        return cleaned


class EventSummary(BaseModel):
    event_type: str
    event_date: date
    total_budget: float
    guest_count: int
    days_until: int
    budget_per_guest: float


AgentName = Literal["mastermind", "workhorse", "advocate"]


class AgentStatusEvent(BaseModel):
    type: Literal["agent_status"] = "agent_status"
    agent: AgentName
    status: Literal["idle", "working", "done", "error"]
    message: str
