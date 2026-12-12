from pydantic import Field, computed_field
from faker import Faker

from src.models.asset import Asset
from src.models.business import FeedBusinessModel
from src.models.feed import FeedModel

faker = Faker()

class FeedStoreModel(Asset):
    brand: str = Field(default=faker.company(), description="The brand name of the business")
    business_model: FeedBusinessModel = Field(default_factory=FeedBusinessModel, description="The business model of the store")
    feeds: list[FeedModel] = Field(default_factory=list, description="The list of feeds sold in store")