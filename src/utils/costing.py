from utils.conversion import to_kobo
from utils.literals import FEED_SIZES


def estimate_feed_cost(size: FEED_SIZES, rate: float, floating: bool) -> int:
    """Get the cost of weight of feed"""

    # Floatable feed are more expensive
    sink_rate = .8 if not floating else 1

    # Get the size effect, the bigger the size the less expensive the feed due to the lower cost of production
    size_effect = 7/float(size)

    # Get the conversion rate effect, the higher the conversion rate the less expensive the feed due to the higher cost of production
    conversion_effect = 1.2/rate

    # Get the cost of a gram of the feed
    cost = sink_rate * size_effect * conversion_effect
    return to_kobo(cost)

def estimate_pond_cost():
    ...

def estimate_fish_cost():
    ...