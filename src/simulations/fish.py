from typing import Literal

from pydantic import Field, computed_field
from simpy import Container
import numpy as np

from src.models.animal import MORTALITY_TYPES
from src.models.fish import FishModel, FISH_SIZE_DETAILS
from src.models.pond import POND_FEED_TYPES, PondModel
from src.utils.conversion import EPS, to_kilo
from utils.helper import get_param

feeding_logs = []

class Fish(FishModel):
    """A fish entity in the the simulation"""

    def model_post_init(self, __context):
        super().model_post_init(__context)
        self.containers["weight"] = Container(self.env, init=self.options.get('weight', self.sim.rng.integers(0, 2000)))
        self.containers["stomach"] = Container(self.env, capacity=100, init=self.options.get('stomach', 100))
        self.containers["health"] = Container(self.env, capacity=100, init=self.options.get('health', 100))

        pond = self.get_pond()
        pond.fish_ids.append(self.id)

        self.set_stomach_weight()
        self.processes['existence'] = self.env.process(self.exist())

    def get_pond(self) -> PondModel:
        return self.sim.get_asset("Pond", self.pond_id)

    def set_stomach_weight(self):
        all_sizes = list(FISH_SIZE_DETAILS.values())
        feeding_ratio = all_sizes[-1].feeding_ratio
        # feeding_hours: list = get_param(farm.business_model.feeding_hours, self.get_batch_weight()) 

        for fish_size in all_sizes:
            if fish_size.min_size <= self.containers['weight'].level < fish_size.max_size:
                feeding_ratio = fish_size.feeding_ratio
                break

        self._stomach_weight = feeding_ratio * self.containers['weight'].level

    def get_hunger_rate(self):
        """Get the stomach level of the fish"""
        empty_stomach = self.containers['stomach'].capacity - self.containers['stomach'].level
        return empty_stomach / self.containers['stomach'].capacity

    def get_hunt_rate(self):
        """Get the hunt rate of the fish"""
        health_state = self.containers['health'].level / self.containers['health'].capacity
        return self.get_hunger_rate() * np.sqrt(self.containers['weight'].level) * health_state

    def get_feeding_rank(self) -> float:
        pond = self.get_pond()
        pond_rates = sum(f.get_hunt_rate() for f in pond.get_fishes())
        if pond_rates == 0:
            return 0

        hunt_rate = self.get_hunt_rate()
        return hunt_rate / pond_rates

    def get_hunger_weight(self):
        """Get the maximum weight of feed it can consume at the moment"""
        hunger_rate = self.get_hunger_rate() 
        return hunger_rate * self._stomach_weight        

    def get_waste_weight(self):
        """Get the maximum weight of waste it can produce at the moment"""
        waste_rate = 1 - self.get_hunger_rate() 
        return waste_rate * self._stomach_weight

    def eat(self, feed_weight, fcr: float):
        """Quench hunger by amount of feed"""
        if feed_weight <= 0:
            return

        hunger_level = self.containers['stomach'].capacity - self.containers['stomach'].level
        hunger_weight = self.get_hunger_weight()
        if hunger_weight <= 0:
            return

        quench_rate = feed_weight / hunger_weight
        quench_level = quench_rate * hunger_level

        yield self.containers['stomach'].put(quench_level) # Quench hunger
        self.info(f"Quenched {((quench_level * 100)/self.containers['stomach'].capacity):.2f}% of hunger")

        weight_gained = feed_weight/fcr
        yield self.containers['weight'].put(weight_gained) # Gain weight
        self.info(f"Gained weight by ({(weight_gained * 100)/self.containers['weight'].level:.2f}% )")
        self.feeding.append({ 
            "time": self.env.now,
            "hunger_level": round(hunger_level),
            "hunger_weight": round(hunger_weight, 2),
            "feed_weight": round(feed_weight, 2), 
            "quench_rate": round(quench_rate * 100),
            "stomach_level": round(self.containers['stomach'].level),
            "weight": round(self.containers['weight'].level)
        })

    def hunt(self, issolated=False):
        """Hunt for food in the pond"""
        while self.active or issolated:
            t_hunt = self.sim.rng.exponential(1/4)
            yield self.env.timeout(t_hunt)
            self.info(f"Hunting for food in the pond")     

            # yield self.env.process(self.hunt_feed('NATURAL_FEED'))            
            yield self.env.process(self.hunt_fish())                

    def hunt_feed(self, feed_type: POND_FEED_TYPES):
        pond = self.get_pond()
        if pond.containers[feed_type].level <= EPS:
           yield self.env.timeout(0)
           return

        feeding_rank = self.get_feeding_rank()   
        pond_feed = pond.containers[feed_type]
        allowed_feed_weight = feeding_rank * pond_feed.level

        feed_weight = min(allowed_feed_weight, self.get_hunger_weight())
        feed_weight = min([pond_feed.level, feed_weight]) # Can only eat as much as it is hungry

        if feed_weight <= EPS:
            yield self.env.timeout(0)
            return

        self.info(f"Eat {feed_type} weighing {feed_weight}")
        yield pond.containers[feed_type].get(feed_weight) # Update feed resource

        self.info(f"Caught {feed_type} weighing {feed_weight}")
        yield self.env.process(self.eat(feed_weight=feed_weight, fcr=1)) # Eat

    def hunt_fish(self):
        hunger_weight = self.get_hunger_weight()
        if hunger_weight == 0:
            yield self.env.timeout(0)
            return
                
        pond = self.get_pond()
        dead_fishes: list[FishModel] = self.sim.list_assets('Fish', lambda x: (getattr(x, 'id') in pond.fish_ids) and (getattr(x, 'active') == False))
        can_eat = [f.id for f in dead_fishes]
        if len(can_eat) == 0:
            fishes: list[Fish] = self.sim.list_assets('Fish', lambda x: (getattr(x, 'id') in pond.fish_ids) and getattr(x, 'id') != self.id)
            can_eat = [f.id for f in fishes if f.containers['weight'].level <= hunger_weight or f.containers['health'].level < self.containers['health'].level] # Can only eat smaller or weaker fishes
            if len(can_eat) == 0:
                yield self.env.timeout(0)
                return

        to_eat = self.sim.rng.choice(can_eat)
        fish: Fish = self.sim.get_asset('Fish', to_eat)
        fish_weight = fish.containers['weight'].level

        yield fish.containers['weight'].get(hunger_weight)
        self.info(f"Caught dead fish weighing {fish_weight}")
        yield self.env.process(self.eat(feed_weight=hunger_weight, fcr=1)) # Eat

        if fish.active:
            impact = hunger_weight/fish_weight
            if impact >= 0.5:
                yield self.env.process(fish.terminate('CANNIBALISM'))
                return

            health_reduction = fish.containers['health'].level * impact
            yield fish.containers['health'].get(health_reduction)

    def excrete(self, excrete_weight):
        """Excrete waste"""
        if excrete_weight == 0:
            return
        
        waste_weight = self.get_waste_weight() 
        can_waste = min(waste_weight, excrete_weight)
        excrete_rate = can_waste / waste_weight
        excrete_level = excrete_rate * self.containers['stomach'].level

        yield self.containers['stomach'].get(excrete_level) # become hungrier
        self.info(f"Excreted, gained {((excrete_level * 100)/self.containers['stomach'].capacity):.2f}% of hunger")

        weight_lost = can_waste * excrete_rate * 0.001
        yield self.containers['weight'].get(weight_lost) # Lose weight
        self.info(f"Lost weight by ({(weight_lost * 100)/self.containers['weight'].level:.2f}% )")

        pond = self.get_pond()
        contamination_rate = to_kilo(can_waste) / pond.volume
        health_lost = pond.containers['health'].level * contamination_rate
        if health_lost > EPS:
            yield pond.containers['health'].get(health_lost)
    
    def digest(self, issolated=False):
        """Release excrements after eating"""
        while self.active or issolated:
            t_excrete = self.sim.rng.exponential(1/12)
            yield self.env.timeout(t_excrete)

            digestion_rate = self.sim.rng.uniform(0.5, .8)
            waste_weight = self.get_waste_weight() 
            excrete_weight = waste_weight * digestion_rate

            yield self.env.process(self.excrete(excrete_weight=excrete_weight)) # Excrete
            self.set_stomach_weight()

    def pond_health_effect(self):
        pond = self.get_pond()
        return np.mean([pond.containers['health'].level, self.containers['health'].level])

    def get_starving_rate(self):
        starving_rate = 0
        if self.containers['stomach'].level <= 1:
            last_feed_at = self.feeding[-1]['time'] if len(self.feeding) else 0
            starving_rate = self.env.now - last_feed_at
        return starving_rate

    def get_overfeeding_rate(self):
        overfeeding_rate = 0
        overfeed_by = self.containers['stomach'].level - self.containers['stomach'].capacity
        if overfeed_by > 0:
            overfeeding_rate = (overfeed_by / self.containers['stomach'].capacity)
        return overfeeding_rate

    def stomach_health_effect(self):           
        overfeeding_rate = self.get_overfeeding_rate()
        starving_rate = self.get_starving_rate()

        rate = (starving_rate + overfeeding_rate) * 0.1
        return self.containers['health'].level * rate
    
    def health_check(self, issolated=False):        
        while self.active:
            t_health = self.sim.rng.exponential(1)
            yield self.env.timeout(t_health)
            health = round(self.containers['health'].level, 5)
            pond_effect = self.pond_health_effect()
            stomach_effect = self.stomach_health_effect()
            new_health = round(pond_effect - stomach_effect, 5)
            shift = round(new_health - health, 5)
    
            if shift == 0:
                yield self.env.timeout(0)
            elif shift > 0:    
                self.info(f"Health: {health}, gained: {shift}")
                yield self.containers['health'].put(shift) 
            else:
                loss = min(np.abs(shift), health)
                self.info(f"Health: {health}, lost: {loss}")
                yield self.containers['health'].get(loss)
    
            if self.containers['health'].level == 0:
                yield self.env.process(self.terminate("ENVIRONMENT")) 

    def exist(self):
        yield self.env.timeout(0)

        if self.active:
            self.processes['health'] = self.env.process(self.health_check())
            self.processes['hunt'] = self.env.process(self.hunt()) # hunt for feed
            self.processes['digest'] = self.env.process(self.digest()) # excrete waste

    def terminate(self, mortality:MORTALITY_TYPES='HARVEST'):
        yield self.env.timeout(0)
        self.active = False  
        self.mortality = mortality
