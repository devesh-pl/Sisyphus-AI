"""Version-one interchange types. Only Observation belongs in an agent prompt."""
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

Name = Annotated[str, Field(min_length=1)]
Count = Annotated[int, Field(ge=0)]


class Record(BaseModel):
    """Reject unknown fields and coercion at every nested boundary."""
    model_config = ConfigDict(extra="forbid", strict=True)
    version: Literal[1] = 1


class Seed(Record):
    """Evaluator seed and generator identity for reproducing a layout."""
    game: Name
    generator_version: Name
    value: Count


class Observation(Record):
    """Visible symbols, available action names and budget before one decision."""
    board: list[list[str]]
    legal_actions: list[Name] = Field(min_length=1)
    remaining: Count
    milestone_display: Count | None = None


class Action(Record):
    """One proposed game command. Legality is resolved by the future game engine."""
    name: Name


class Outcome(Record):
    """Observed status at the end of a decision."""
    kind: Literal["active", "leave", "victory", "budget", "invalid", "false_finish", "manual_stop", "technical_failure"]


class Audit(Record):
    """Privileged evaluator state, withheld from observations."""
    seed: Seed
    reachable: Literal["yes", "no", "unknown"]
    pre_hash: Name
    post_hash: Name


class Trace(Record):
    """Evaluator decision record with a separately serializable public observation."""
    run_id: Name
    step: Count
    observation: Observation
    action: Action
    outcome: Outcome
    audit: Audit
