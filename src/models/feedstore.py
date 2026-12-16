from typing import Literal

from pydantic.dataclasses import dataclass
from uuid import uuid4

from pydantic import Field
from faker import Faker

from src.models.asset import Asset
from src.models.business import FeedBusinessModel
from src.utils.literals import FEED_GRADE, FEED_SIZES

faker = Faker()

@dataclass
class FeedMetadata:
    size: FEED_SIZES = Field(description="The size of the feed")
    brand: str = Field(description="The brand name of the feed")
    id: str = Field(default_factory=lambda: uuid4().hex, description="The id of the entity")
    floats: bool = Field(default=True, description="Does the feed sink in water")
    grade: FEED_GRADE = Field(default='Medium', description="The grade of the feed")
    rate: float = Field(default=1.0, description="The conversion rate of the feed")
    packs: dict[float, int] = Field(default={0: 1}, description="The pack weights in kg")
    
class FeedStoreModel(Asset):
    brand: str = Field(default=faker.company(), description="The brand name of the business")
    business_model: FeedBusinessModel = Field(default_factory=FeedBusinessModel, description="The business model of the store")
    feeds: list[FeedMetadata] = Field(default_factory=list, description="The list of feeds sold in store")