from dataclasses import dataclass
from typing import Literal, Optional
from typing_extensions import Generator

from pydantic import Field
from simpy import Container

from src.models.feed_types import FEED_GRADE, FEED_SIZES
from src.models.asset import Asset

class FeedModel(Asset): 
    brand: str = Field(..., description="The brand name of the feed")
    size: FEED_SIZES = Field(..., description="The size of the feed")
    floats: bool = Field(default=True, description="Does the feed sink in water")
    grade: FEED_GRADE = Field(default='Medium', description="The grade of the feed")
    rate: float = Field(default=1.0, description="The conversion rate of the feed")
    farm_id: Optional[str] = Field(default=None, description="The farm id for the feed")

    def get_cost(self, weight: int) -> int:
        ...
   