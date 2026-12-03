from pydantic import ValidationError
import pytest
import simpy

from src.simulations.simulation import Simulation
from src.simulations.fish import Fish
from src.simulations.pond import Pond

class TestFish():
    @pytest.mark.parametrize("params", [
        {"id": "1", "type": "Catfish", "options": {"weight": 10}},
        {"id": "1", "type": "Catfish", "options": {"weight": 1000}},
    ])
    def test_create_fish(self, params):
        sim = Simulation()
        pond = Pond(sim=sim, type="Concrete_Pond")
        fish = Fish(sim=sim, pond_id=pond.id, **params)
        assert fish.tag == f'Fish_1'

    @pytest.mark.parametrize("params", [
        {},
        {"id": "1", "options": {"weight": 10}},
        {"id": "1", "type": "Catfis"},
    ])
    def test_fail_create_invalid_fish(self, params):
        sim = Simulation()
        pond = Pond(sim=sim, type="Concrete_Pond")
        with pytest.raises(ValidationError):
            Fish(sim=sim, pond_id=pond.id, **params)
            
    @pytest.mark.parametrize("params", [
        [
            {"id": "1", "type": "Catfish", "options": {"weight": 10, "stomach": 50}},
            {"id": "2", "type": "Catfish", "options": {"weight": 100, "stomach": 10}}
        ],
        [
            {"id": "1", "type": "Catfish", "options": {"weight": 10, "stomach": 0}},
            {"id": "2", "type": "Catfish", "options": {"weight": 50, "stomach": 50}},
        ],
        [
            {"id": "1", "type": "Catfish", "options": {"weight": 10, "stomach": 0}},
            {"id": "2", "type": "Catfish", "options": {"weight": 20, "stomach": 100}},
        ]
    ])
    def test_existence(self, params):        
        sim = Simulation()
        pond = Pond(sim=sim, type="Concrete_Pond")
        for p in params:
            Fish(sim=sim, pond_id=pond.id, **p)

        pond.env.run(1)
        fish_1 = sim.get_asset("Fish", "1")
        fish_2 = sim.get_asset("Fish", "2")

        assert fish_1.containers['weight'].level < fish_2.containers['weight'].level         

    @pytest.mark.parametrize("params", [
        {
            "fish_params": {"type": "Catfish", "options": {"weight": 10, "stomach": 50}},
            "hunger_rate": 0.5,
            "hunger_weight": 0.2,
            "waste_weight": 0.2
        },
        {
            "fish_params": {"type": "Catfish", "options": {"weight": 1000, "stomach": 10}},
            "hunger_rate": 0.9,
            "hunger_weight": 9,
            "waste_weight": 1
        }
    ])
    def test_fish_stomach(self, params):
        fish_params = params['fish_params']
        hunger_rate = params['hunger_rate']
        hunger_weight = params['hunger_weight']
        waste_weight = params['waste_weight']

        sim = Simulation()
        pond = Pond(sim=sim, type="Concrete_Pond")
        fish = Fish(sim=sim, pond_id=pond.id, **fish_params)

        fish_hunger_rate = round(fish.get_hunger_rate(), 2)
        fish_hunger_weight = round(fish.get_hunger_weight(), 2)
        fish_waste_weight = round(fish.get_waste_weight(), 2)

        assert fish_hunger_rate == hunger_rate
        assert fish_hunger_weight == hunger_weight
        assert fish_waste_weight == waste_weight

    @pytest.mark.parametrize("params", [
        {
            "fish_params": {"type": "Catfish", "options": {"weight": 10, "stomach": 50}},
            "feed_weight": 0.5,
            "feed_rate": 1,
            "stomach_level": 100,
            "fish_weight": 10.2,
        },
        {
            "fish_params": {"type": "Catfish", "options": {"weight": 10, "stomach": 50}},
            "feed_weight": 0.1,
            "feed_rate": 1,
            "stomach_level": 75,
            "fish_weight": 10.1,
        },
        {
            "fish_params": {"type": "Catfish", "options": {"weight": 10, "stomach": 50}},
            "feed_weight": 0.5,
            "feed_rate": 1.2,
            "stomach_level": 100,
            "fish_weight": 10.17,
        },
        {
            "fish_params": {"type": "Catfish", "options": {"weight": 10, "stomach": 50}},
            "feed_weight": 0,
            "feed_rate": 1,
            "stomach_level": 50,
            "fish_weight": 10,
        },
        {
            "fish_params": {"type": "Catfish", "options": {"weight": 10, "stomach": 50}},
            "feed_weight": 1,
            "feed_rate": 1,
            "stomach_level": 100,
            "fish_weight": 10.2,
        },
    ])
    def test_eat(self, params):
        fish_params = params['fish_params']
        feed_weight = params['feed_weight']
        feed_rate = params['feed_rate']
        stomach_level = params['stomach_level']
        fish_weight = params['fish_weight']

        sim = Simulation()
        pond = Pond(sim=sim, type="Concrete_Pond")
        fish = Fish(sim=sim, pond_id=pond.id, **fish_params)

        eat_process = fish.eat(feed_weight, feed_rate, 'NATURAL_FEED')
        if feed_weight:
            next(eat_process)
            next(eat_process)
            next(eat_process)

        assert stomach_level == round(fish.containers['stomach'].level, 2)
        assert fish_weight == round(fish.containers['weight'].level, 2)

    @pytest.mark.parametrize("params", [
        {
            "fish_params": {"type": "Catfish", "options": {"weight": 10, "stomach": 50}},
            "excrete_weight": 0.5,
            "stomach_level": 0,
            "fish_weight": 9.998,
        },
        {
            "fish_params": {"type": "Catfish", "options": {"weight": 10, "stomach": 50}},
            "excrete_weight": 0.1,
            "stomach_level": 25,
            "fish_weight": 9.9995,
        },
        {
            "fish_params": {"type": "Catfish", "options": {"weight": 10, "stomach": 50}},
            "excrete_weight": 0.0,
            "stomach_level": 50,
            "fish_weight": 10,
        },
        {
            "fish_params": {"type": "Catfish", "options": {"weight": 10, "stomach": 50}},
            "excrete_weight": 1,
            "stomach_level": 0,
            "fish_weight": 9.998,
        },
    ])
    def test_excrete(self, params):
        fish_params = params['fish_params']
        excrete_weight = params['excrete_weight']
        stomach_level = params['stomach_level']
        fish_weight = params['fish_weight']

        sim = Simulation()
        pond = Pond(sim=sim, type="Concrete_Pond")
        fish = Fish(sim=sim, pond_id=pond.id, **fish_params)

        eat_process = fish.excrete(excrete_weight)
        if excrete_weight:
            next(eat_process)
            next(eat_process)

        assert stomach_level == round(fish.containers['stomach'].level, 5)
        assert fish_weight == round(fish.containers['weight'].level, 5)

    @pytest.mark.parametrize("params", [
        [
            {
                "fish_params": {"id": "1", "type": "Catfish", "options": {"weight": 10, "stomach": 50}},
                "hunt_rate": 1.58,
                "rank": 0.36
            },
            {
                "fish_params": {"id": "2", "type": "Catfish", "options": {"weight": 10, "stomach": 10}},
                "hunt_rate": 2.85,
                "rank": 0.64
            }
        ],
        [
            {
                "fish_params": {"id": "1", "type": "Catfish", "options": {"weight": 90, "stomach": 90}},
                "hunt_rate": 0.95,
                "rank": 0.14
            },
            {
                "fish_params": {"id": "2", "type": "Catfish", "options": {"weight": 40, "stomach": 10}},
                "hunt_rate": 5.69,
                "rank": 0.86
            }
        ],
    ])
    def test_feeding_rank(self, params):  
        sim = Simulation()      
        pond = Pond(sim=sim, type="Concrete_Pond")
        for p in params:
            fish_params = p["fish_params"]
            f = Fish(sim=sim, pond_id=pond.id, **fish_params)

        total_rank = 0
        for p in params:
            fish_params = p["fish_params"]
            hunt_rate = p["hunt_rate"]
            rank = p["rank"]
            fish: Fish = sim.get_asset("Fish", fish_params["id"])

            f_hunt_rate = fish.get_hunt_rate()
            assert hunt_rate == round(f_hunt_rate, 2)

            f_rank = fish.get_feeding_rank()
            assert rank == round(f_rank, 2)

            total_rank += f_rank
        assert total_rank == 1

    @pytest.mark.parametrize("params", [
        {
            "fish_params": {"type": "Catfish", "options": {"weight": 10, "stomach": 50, "health": 100}},
            "pond_health": 50,
            "pond_health_effect": 75,
            "stomach_health_effect": 0.0,
        },
        {
            "fish_params": {"type": "Catfish", "options": {"weight": 1000, "stomach": 10, "health": 20}},
            "pond_health": 100,
            "pond_health_effect": 60,
            "stomach_health_effect": 0.0,
        },
        {
            "fish_params": {"type": "Catfish", "options": {"weight": 1000, "stomach": 10, "health": 20}},
            "pond_health": 50,
            "pond_health_effect": 35,
            "stomach_health_effect": 0.0,
        }
    ])
    def test_fish_health(self, params):
        fish_params = params['fish_params']
        pond_health = params['pond_health']
        pond_health_effect = params['pond_health_effect']
        stomach_health_effect = params['stomach_health_effect']

        sim = Simulation()
        pond = Pond(sim=sim, type="Concrete_Pond", options={"health": pond_health})
        fish = Fish(sim=sim, pond_id=pond.id, **fish_params)

        fish_pond_health_effect = round(fish.pond_health_effect(), 5)
        fish_stomach_health_effect = round(fish.stomach_health_effect(), 5)

        assert fish_pond_health_effect == pond_health_effect
        assert fish_stomach_health_effect == stomach_health_effect        

    @pytest.mark.parametrize("params", [
        {
            "fish_params": {"type": "Catfish", "options": {"weight": 10, "stomach": 50}},
            "cannibalize": False,
            "min_fish_weight": 1,
            "count": 10,
            "duration": 1
        }
    ])
    def test_cannibalism(self, params):
        fish_params = params['fish_params']
        cannibalize = params['cannibalize']
        min_fish_weight = params['min_fish_weight']
        count = params['count']
        duration = params['duration']

        sim = Simulation()
        pond = Pond(sim=sim, type="Concrete_Pond")
        fish = Fish(sim=sim, pond_id=pond.id, **fish_params, active=False)

        sim.env.process(fish.cannibalize())
        sim.run(duration)
