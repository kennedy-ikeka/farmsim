from typing import Optional, get_args

from typing_extensions import Literal
from faker import Faker
from pydantic import BaseModel, Field, field_validator

from src.simulations.feed import Feed
from src.models.feed_types import FEED_GRADE, FEED_SIZES
from src.models.stock import Stock

faker = Faker()

class FeedBusinessModel(BaseModel):
    brand: str = Field(default=faker.company(), description="The brand name of the business")
    grade: FEED_GRADE = Field(default='Medium', description="The grade of the feed")
    floats: Optional[bool] = Field(default=None, description="The float status of feeds") 
    sizes: list[FEED_SIZES] = Field(default=list(get_args(FEED_SIZES)), description="The feeds business sell")
    feeds: list[Feed] = Field(default_factory=list, description="The feeds sold by this business")

    def generate_feeds(self, rate: float):
        self.feeds = []
        for s in self.sizes:
            float_types = (
                [True, False] if self.floats == None
                else [True] if self.floats
                else [False]
            )
            self.feeds.extend([
                Feed(
                    brand=self.brand,
                    size=s,
                    floats=f,
                    rate=float(s) + rate,
                    grade=self.grade
                ) for f in float_types
            ])


class FarmBusinessModel(BaseModel):
    capital: int = Field(default=100_000_00, description="The farming capital", ge=0)
    stocks: list[Stock] = Field(default_factory=list, min_length=1)
    feeding_hours: dict[int, list[int]] = Field(default={0: [7, 19]}, description="The hours for feeding fishes based on size") # at 7am and 7pm
    feed_conversion_rate: dict[int, float] = Field(default={0: 1.2}, description="The conversion of rate of the feed based on size")
    feed_floating: dict[int, bool] = Field(default={0: False}, description="The interval for medicating fishes based on size")
    hunger_quench_rate: dict[int, float] = Field(default={0: 1}, description="The rate to quench hunger")
    max_biomass_per_m3: dict[int, int] = Field(default={0: 30}, description="Max biomax for pond based on size")
    pond_contamination_limit: dict[int, float] = Field(default={0: .5}, description="Contamination limits based on size")
    stock_increase_rate: float = Field(default=0, description="The rate at which the stocking quantity increases", ge=0, le=1) # TODO
    medication_interval: dict[int, int] = Field(default={0: 14}, description="The interval for medicating fishes based on size") # every 2weeks TODO
    sampling_interval: dict[int, int] = Field(default={0: 14}, description="The interval for sampling batches to get weights") # every 2weeks TODO
    sampling_size: dict[int, int] = Field(default={0: 30}, description="The number of fishes to sample") # 30 TODO

    @field_validator('pond_contamination_limit')
    def vaidate_pond_contamination_limit(cls, v: dict[int, float]):
        for k, val in v.items():
            if k < 0:
                raise ValueError(f"Not a valid weight for pond_contamination_limit: {k}")
            if 0 >= val >= 1:
                raise ValueError(f"Not a valid pond_contamination_limit: {val}, for weight: {k}")
        return v

    @field_validator('feed_conversion_rate')
    def vaidate_feed_conversion_rate(cls, v: dict[int, float]):
        for k, val in v.items():
            if k < 0:
                raise ValueError(f"Not a valid weight for feed_conversion_rate: {k}")
            if 1 > val > 1.5:
                raise ValueError(f"Not a valid feed_conversion_rate: {val}, for weight: {k}")
        return v

    @field_validator('feeding_hours')
    def vaidate_feeding_hours(cls, v: dict[int, list[int]]):
        for k, val in v.items():
            if k < 0:
                raise ValueError(f"Not a valid weight for feeding_hourse: {k}")
            for t in val:
                if 0 > t > 24:
                    raise ValueError(f"Not a valid feeding_hours: {t}, for weight: {k} ")
        return v

    @field_validator('hunger_quench_rate')
    def vaidate_hunger_quench_rate(cls, v: dict[int, float]):
        for k, val in v.items():
            if k < 0:
                raise ValueError(f"Not a valid weight for hunger_quench_rate: {k}")
            if 0 >= val >= 1:
                raise ValueError(f"Not a valid hunger_quench_rate: {val}, for weight: {k}")
        return v


class BusinessModel(BaseModel):
    farmers: dict[str, FarmBusinessModel] = Field(default_factory=dict, description="The business models of the farms")
    feeders: dict[str, FeedBusinessModel] = Field(default_factory=dict, description="The business models of the feeds")
