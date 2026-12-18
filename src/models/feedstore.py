from uuid import uuid4

from pydantic.dataclasses import dataclass

from pydantic import BaseModel, Field
from faker import Faker

from src.models.asset import Asset
from utils.literals import FEED_SIZES

faker = Faker()

@dataclass
class FeedMetadata:
    size: FEED_SIZES = Field(description="The size of the feed")
    price: dict[float, int] = Field(default_factory=dict, description='The cost for a gram of the feed')
    id: str = Field(default_factory=lambda: uuid4().hex, description="The id of the entity")
    floats: bool = Field(default=True, description="Does the feed sink in water")
    rate: float = Field(default=1.0, description="The conversion rate of the feed")
    packs: list[int] = Field(default=[1000], description="The pack weights in g")

class FeedBusinessModel(BaseModel):
    feeds: list[FeedMetadata] = Field(default_factory=list, description="The list of feeds sold")
    brand: str = Field(default='Random', description="The brand name of the feed")

@dataclass
class StoreFeedMetadata(FeedMetadata):
    brand: str = Field(default='Random', description="The brand name of the feed")
    
class FeedStoreModel(Asset):
    brand: str = Field(default=faker.company(), description="The brand name of the business")
    business_model: FeedBusinessModel = Field(default_factory=FeedBusinessModel, description="The business model of the store")
    feeds: list[StoreFeedMetadata] = Field(default_factory=list, description="The list of feeds sold in store")