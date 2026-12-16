"""Local process settings shared by the service and its operator commands."""
import os
from pathlib import Path
from typing import Annotated

from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseModel):
    """Validated TCP port and SQLite location. The bind address is always loopback."""
    port: Annotated[int, Field(ge=1, le=65535)] = 8765
    database: Path = ROOT / "data" / "lab.sqlite3"

    @classmethod
    def from_env(cls):
        """Read the two supported overrides. Invalid ports raise ValidationError."""
        values = {key: os.environ[var] for key, var in
                  (("port", "SISYPHUS_PORT"), ("database", "SISYPHUS_DB")) if var in os.environ}
        return cls.model_validate(values)
