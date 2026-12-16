from src.models.feedstore import FeedMetadata, FeedStoreModel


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
                    FeedMetadata(
                        brand=self.brand,
                        size=s,
                        floats=f,
                        rate=float(s) + rate,
                        grade=g,
                        packs=self.business_model.packs
                    )
                    for g in self.business_model.grades
                    for f in float_types
                ])
                