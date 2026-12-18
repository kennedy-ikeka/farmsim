from typing import get_args

from src.models.feedstore import FeedMetadata, StoreFeedMetadata, FeedStoreModel
from utils.costing import estimate_feed_cost
from utils.literals import FEED_SIZES


class FeedStore(FeedStoreModel):
    def model_post_init(self, __context):
        super().model_post_init(__context)
        self.__generate_feeds()

    def __generate_feeds(self):
            self.feeds = []
            self.business_model.feeds = (
                self.business_model.feeds if len(self.business_model.feeds) 
                else self.__generate_sizes()
            )

            for i, feed in enumerate(self.business_model.feeds):
                self.feeds.append(
                    StoreFeedMetadata(
                        brand=self.brand,
                        price=feed.price,
                        size=feed.size,
                        floats=feed.floats,
                        rate=feed.rate,
                        packs=feed.packs
                    )
                )

    def __generate_sizes(self):
        sizes: list[FeedMetadata] = []
        for a in get_args(FEED_SIZES):
            rate = 1
            sizes.extend([
                FeedMetadata(
                    size=a,
                    price={0: estimate_feed_cost(a, rate, floating=f)},
                    floats=f,
                    rate=rate,
                    packs=[1000]
                ) for f in [True, False]
            ])
        return sizes
                                               