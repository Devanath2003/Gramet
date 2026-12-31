from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated, Any

import yaml
from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, ValidationError

from app.core.config import get_settings

def _strip_text(value: Any) -> Any:
    if isinstance(value, str):
        return value.strip()
    return value

NonEmptyStr = Annotated[str, BeforeValidator(_strip_text), Field(min_length=1)]