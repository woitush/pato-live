from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict
from .model import Label, Positive


class CrashReport(BaseModel):
    """Confirmed vessel destruction from the launcher's local KSP/Luna log."""
    model_config = ConfigDict(extra="forbid")
    id: UUID
    vessel_id: UUID
    vessel_name: Label
    body: Label
    at: AwareDatetime
    session_id: UUID | None = None
    attempt_id: UUID | None = None
    cause: Literal["destroyed", "water", "terrain"] = "destroyed"
    impact_m_s: Positive | None = None
    tolerance_m_s: Positive | None = None
