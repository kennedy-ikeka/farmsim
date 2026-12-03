from simpy import Container

from src.models.feed import FeedModel
from src.utils.conversion import to_kobo

class Feed(FeedModel):
    def model_post_init(self, __context):
        super().model_post_init(__context)
        
        # Start the expiry process
        self.containers['weight'] = Container(self.env, init=self.options.get('weight', 0))
        self.processes['existence'] = self.env.process(self.exist())    

    def get_cost(self, weight: int):
        """Get the cost of weight of feed"""

        # Floatable feed are more expensive
        sink_rate = .8 if not self.floats else 1

        # Get the cost of a gram of the feed
        gram_rate = (self.rate/self.size) * sink_rate * 10

        # Get the cost
        cost = self.sim.inflated_price(gram_rate * weight)
        return to_kobo(cost)

    def exist(self):
        yield self.env.timeout(0)
        if self.active:
            # Start the expiry process
            self.env.process(self.schedule(90, self.terminate))

    def terminate(self):
        self.active = False
        yield self.env.timeout(0)