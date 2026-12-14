from pydantic.dataclasses import dataclass
from typing import Optional

from pydantic import Field, field_validator

from src.utils.literals import FISH_SIZE_LABELS, FISH_TYPES


@dataclass
class Phase():
    duration: int
    fractions: list[float] = Field(description="The division of phase batches")
    harvest: float = Field(description="The fraction to harvest after phase", le=1, ge=0)
    target_size: FISH_SIZE_LABELS = Field(description="The target size for this phase")

    @field_validator("fractions", check_fields=False)
    def validate_phases(cls, v: list[float]):
        if abs(sum(v) - 1.0) > 1e-9:
            raise ValueError("All stock phases must sum up to 1")
        return v

@dataclass
class Stock():
    id: int
    type: FISH_TYPES
    count: int
    size: FISH_SIZE_LABELS
    phases: list[Phase]
    std: float = .2
    gap: Optional[int] = None

    @property
    def duration(self) -> int:
        return sum([p.duration for p in self.phases])