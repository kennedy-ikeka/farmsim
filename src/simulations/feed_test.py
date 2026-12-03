from pydantic import ValidationError
import pytest

from simulations.simulation import Simulation
from src.simulations.feed import Feed

class TestFeed:
    @pytest.mark.parametrize("params", [
        {"id": "1", "brand": "Random", "size": 1.0},
        {"id": "1", "brand": "Random", "size": 1.0, "floats": True},
        {"id": "1", "brand": "Random", "size": 1.0, "floats": False, "rate": .9}
    ])
    def test_create_feed(self, params):
        feed = Feed(**params)
        assert feed.brand == 'Random'
        assert feed.tag == f'Feed_1'

    @pytest.mark.parametrize("params", [
        {},
        {"id": 1}
    ])
    def test_fail_create_invalid_feed(self, params):
        with pytest.raises(ValidationError):
            Feed(**params)

    @pytest.mark.parametrize("params", [
        # {"until": 10, "active": True},
        {"until": 110, "active": False},
    ])
    def test_feed_existence(self, params):
        until = params['until']
        active = params['active']

        feed = Feed(brand="Random", size=1.0, options={'weight': 10})   
        feed.env.run(until=until)
        assert feed.active == active

    @pytest.mark.parametrize("params", [
        {"feed_params": {"size": 1.0}, "weight": 1000, "feed_cost": 10000_00},
        {"feed_params": {"size": 0.8}, "weight": 1000, "feed_cost": 12500_00},
        {"feed_params": {"size": 1, "floats": False}, "weight": 1000, "feed_cost": 8000_00},
        {"feed_params": {"size": 1, "rate": .8}, "weight": 1000, "feed_cost": 8000_00}
    ])
    def test_feed_cost(self, params):
        feed_params = params['feed_params']
        weight = params['weight']
        feed_cost = params["feed_cost"]

        sim = Simulation()
        feed = Feed(brand="Random", **feed_params, sim=sim)
        cost = feed.get_cost(weight)
        assert cost == feed_cost
        