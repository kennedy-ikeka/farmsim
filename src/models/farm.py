from pydantic import BaseModel, Field, computed_field, field_validator
from typing_extensions import Generator, Literal

from src.models.business import FarmBusinessModel
from src.models.asset import Asset
from src.models.pond import PondModel
from src.models.feed import FeedModel
from src.utils.literals import FEED_SIZES, FISH_SIZE_LABELS

TRANSACTION_TYPES = Literal["credit", "debit"]


class FarmModel(Asset):
    name: str = Field(..., description="The name of the farm")
    business_model: FarmBusinessModel = Field(default_factory=FarmBusinessModel, description="The business model of the farm")
    pond_ids: list[str] = Field(default_factory=list, description="The ponds for the farm")
    feed_ids: list[str] = Field(default_factory=list, description="The feeds for the farm")
    cycle_ids: list[str] = Field(default_factory=list, description="The cycles implemented by the farm")
    stocking_pond_id: str = Field(default="", description="The ponds stocking portable pond")
    
    def transact(self, type: TRANSACTION_TYPES, amount: int, item: str, entity_tag: str, quantity=1) -> Generator:
        ...

    def feed_exists(self, size: float) -> bool:
        ...
        
    def stock_feed(self, feed: FeedModel, weight: float) -> Generator:
        ...

    def get_appropriate_feed(self, size: FEED_SIZES, rate: float, floats: bool) -> FeedModel:
        ...

    def consume_feeds(self, feed_size: FEED_SIZES, feed_weight: float, batch_weight, batch_id: str) -> Generator:
        ...

    def get_available_pond(self, volume: float) -> PondModel:
        ...

    def acquire_pond(self, pond: PondModel) -> Generator:
        ...

    def generate_appropriate_pond(self, target_weight: FISH_SIZE_LABELS, count: int, duration: int) -> PondModel:
        ...

    def pond_subscription(self, issolated=False):
        ...

    def run_cycles(self) -> Generator:
        ...

    
        