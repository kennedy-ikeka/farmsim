from typing import Optional

from pydantic import Field

from src.models.feedstore import StoreFeedMetadata
from src.models.asset import Asset

class FeedModel(Asset): 
    metadata: StoreFeedMetadata = Field(description="The metadata of the feed")
    farm_id: Optional[str] = Field(default=None, description="The farm id for the feed")

    def get_cost(self, weight: int) -> int:
        ...
   