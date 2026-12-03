from dataclasses import dataclass
from typing import Literal, Optional
from typing_extensions import Generator

from pydantic import Field
from simpy import Container

from src.models.asset import Asset

class FeedModel(Asset): 
    size: float = Field(..., description="The size of the feed")
    brand: str = Field(..., description="The brand name of the feed")
    floats: bool = Field(default=True, description="Does the feed sink in water")
    rate: float = Field(default=1.0, description="The conversion rate of the feed")
    farm_id: Optional[str] = Field(default=None, description="The farm id for the feed")

    def get_cost(self, weight: int) -> int:
        ...
   