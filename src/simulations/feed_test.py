from pydantic import ValidationError
import pytest

from src.models.feedstore import StoreFeedMetadata
from src.simulations.simulation import Simulation
from src.simulations.feed import Feed

class TestFeed:
    @pytest.mark.parametrize("params", [
        {"brand": "Random", "size": '1'},
        {"brand": "Random", "size": '1', "floats": True},
        {"brand": "Random", "size": '1', "floats": False, "rate": .9}
    ])
    def test_create_feed(self, params):
        metadata = StoreFeedMetadata(**params)
        feed = Feed(metadata=metadata)
        assert feed.metadata.brand == 'Random'

    @pytest.mark.parametrize("params", [
        {},
        {"id": 1}
    ])
    def test_fail_create_invalid_feed(self, params):
        with pytest.raises(ValidationError):
            Feed(**params)

    @pytest.mark.parametrize("params", [
        {"until": 10, "active": True},
        {"until": 110, "active": False},
    ])
    def test_feed_existence(self, params):
        until = params['until']
        active = params['active']

        metadata = StoreFeedMetadata(size='0.5', brand='Random')
        feed = Feed(metadata=metadata, options={'weight': 10})
        feed.env.run(until=until)
        assert feed.active == active

    @pytest.mark.parametrize("params", [
        {"feed_params": {"size": '1', "brand": "Random"}, "weight": 1000, "feed_cost": 8_400_00},
        {"feed_params": {"size": '0.8', "brand": "Random"}, "weight": 1000, "feed_cost": 10_500_00},
        {"feed_params": {"size": '1', "floats": False, "brand": "Random"}, "weight": 1000, "feed_cost": 6_720_00},
        {"feed_params": {"size": '1', "rate": .8, "brand": "Random"}, "weight": 1000, "feed_cost": 10_500_00}
    ])
    def test_feed_cost(self, params):
        feed_params = params['feed_params']
        weight = params['weight']
        feed_cost = params["feed_cost"]

        metadata = StoreFeedMetadata(**feed_params)
        sim = Simulation()
        feed = Feed(metadata=metadata, sim=sim)
        cost = feed.get_cost(weight)
        assert cost == feed_cost
        