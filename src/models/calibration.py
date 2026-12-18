from pydantic import BaseModel, Field, field_validator

from src.models.farm import FarmBusinessModel
from src.models.feedstore import FeedBusinessModel
from src.models.stock import Stock

class Calibration(BaseModel):
    inflation_rate: float = Field(default=0.2, description="The rate of inflation in the simulation", gt=0, lt=1)
    farmers: dict[str, FarmBusinessModel] = Field(default_factory=dict, description="The business models of the farms")
    feed_stores: dict[str, FeedBusinessModel] = Field(default_factory=dict, description="The business models of the feeds")
