from simpy import Container

from simulations.feedstore import FeedStore
from src.models.feed import FeedModel
from src.utils.conversion import to_kobo, to_naira
from utils.costing import estimate_feed_cost
from utils.helper import get_param

class Feed(FeedModel):
    def model_post_init(self, __context):
        super().model_post_init(__context)
        
        # Start the expiry process
        self.containers['weight'] = Container(self.sim.env, init=self.options.get('weight', 0))
        self.processes['existence'] = self.sim.env.process(self.exist())    

    def get_cost(self, weight: int) -> int:
        """Get the cost of weight of feed"""
        price_list = (
            list(self.metadata.price.items()) 
            if len(list(self.metadata.price)) 
            else [(0.0, estimate_feed_cost(self.metadata.size, self.metadata.rate, self.metadata.floats))]
        )
        timed_price = get_param(price_list, self.env.now)
        duration = self.env.now - timed_price[0]
        duration = duration if duration > 0 else None

        price_per_gram = self.sim.inflated_price(timed_price[1], duration)
        return to_kobo(to_naira(price_per_gram * weight))

    def exist(self):
        yield self.sim.env.timeout(0)
        if self.active:
            # Start the expiry process
            self.sim.env.process(self.schedule(90, self.terminate))

    def terminate(self):
        self.active = False
        yield self.sim.env.timeout(0)
        