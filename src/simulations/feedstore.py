from src.models.feed import FeedModel
from src.models.feedstore import FeedStoreModel


class FeedStore(FeedStoreModel):
    def model_post_init(self, __context):
        super().model_post_init(__context)
        self.__generate_feeds()

    def __generate_feeds(self):
            rate = self.sim.rng.integers(0, 9) * .001
            self.feeds = []
            for s in self.business_model.sizes:
                float_types = (
                    [True, False] if self.business_model.floats == None
                    else [True] if self.business_model.floats
                    else [False]
                )
                self.feeds.extend([
                    FeedModel(
                        brand=self.brand,
                        size=s,
                        floats=f,
                        rate=float(s) + rate,
                        grade=self.business_model.grade
                    ) for f in float_types
                ])