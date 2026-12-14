from simpy import Container

from src.models.feed import FeedModel
from src.utils.conversion import to_kobo

class Feed(FeedModel):
    def model_post_init(self, __context):
        super().model_post_init(__context)
        
        # Start the expiry process
        self.containers['weight'] = Container(self.sim.env, init=self.options.get('weight', 0))
        self.processes['existence'] = self.sim.env.process(self.exist())    

    def get_cost(self, weight: int) -> int:
        """Get the cost of weight of feed"""

        # Floatable feed are more expensive
        sink_rate = .8 if not self.metadata.floats else 1

        # Get the size effect, the bigger the size the less expensive the feed due to the lower cost of production
        size_effect = 7/float(self.metadata.size)

        # Get the conversion rate effect, the higher the conversion rate the less expensive the feed due to the higher cost of production
        conversion_effect = 1.5/self.metadata.rate

        grade_effect = 1 if self.metadata.grade == 'High' else .8 if self.metadata.grade == 'Medium' else 0.5

        # Get the cost of a gram of the feed
        gram_rate = sink_rate * size_effect * conversion_effect * grade_effect

        # Get the cost
        cost = self.sim.inflated_price(gram_rate * weight)
        return to_kobo(cost)

    def exist(self):
        yield self.sim.env.timeout(0)
        if self.active:
            # Start the expiry process
            self.sim.env.process(self.schedule(90, self.terminate))

    def terminate(self):
        self.active = False
        yield self.sim.env.timeout(0)