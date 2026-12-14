from typing import Optional

import numpy as np
from simpy import Container

from src.models.pond import POND_RENTAL_INTERVAL, PondModel

class Pond(PondModel):
    def model_post_init(self, __context):
        super().model_post_init(__context)

        self.containers["health"] = Container(env=self.sim.env, capacity=100, init=self.options.get("health", 100))
        self.containers["water"] = Container(env=self.sim.env, capacity=self.volume, init=self.options.get("water", self.volume))
        self.containers["SUPPLIMENT_FEED"] = Container(env=self.sim.env, init=0)
        self.containers["NATURAL_FEED"] = Container(env=self.sim.env, init=0)
        self.processes["existence"] = self.sim.env.process(self.exist())

    def get_cost(self, duration: Optional[int] = None) -> int:
        adjustment = 1.0
        if self.aerated:
            adjustment += 0.1 * self.density
        
        duration = duration if duration is not None else self.duration
        rent_rate = 1 if duration == 0 else duration * 0.1
        price = self.volume * self.sim.inflated_price(self.details.cost) * adjustment * rent_rate
        return int(price)

    def decontaminate(self):
        """Decontaminate the pond"""
    
        # Drain the water
        t_drain = self.drain_speed * self.containers['water'].level
        yield self.sim.env.timeout(t_drain)

        if self.containers['water'].level > 0:
            yield self.containers['water'].get(self.containers['water'].level)
            self.info("Drained pond water")

        if self.containers['SUPPLIMENT_FEED'].level > 0:
            yield self.containers['SUPPLIMENT_FEED'].get(self.containers['SUPPLIMENT_FEED'].level)

        if self.containers['NATURAL_FEED'].level > 0:
            yield self.containers['NATURAL_FEED'].get(self.containers['NATURAL_FEED'].level)

        # Fill the pond with clean water
        t_fill = self.drain_speed * self.volume
        yield self.sim.env.timeout(t_fill)

        yield self.containers['water'].put(self.volume)
        self.info("Filled pond with clean water")

        yield self.containers['health'].put(self.containers['health'].capacity - self.containers['health'].level)
        self.info(f"Decontaminated pond, Health at {self.containers['health'].level}")

    def contaminate(self, issolated=False):
        """Contaminate the water in the pond"""
        while self.active or issolated:
            yield self.sim.env.timeout(1)

            # Get the contermination rate based on the volumn of the pond
            base_rate = self.details.contamination_rate/self.volume

            # Get the effect of change in the pond health, min of 1 to avoid division by 0
            sick_effect = self.containers['health'].capacity / (max(1, self.containers['health'].level))

            # estimate the health lost
            health_lost = base_rate * sick_effect

            yield self.containers['health'].get(health_lost)
            self.info(f'Contaminated pond: Health at {self.containers['health'].level}')

    def spawn_feed(self, issolated=False):
        """Spawn feed in the pond"""
        while self.active or issolated:
            yield self.sim.env.timeout(1)

            # Make sure there is water in the pond
            if self.containers['water'].level == 0:
                continue

            # Get the weight of feed to spawn based on the water level
            feed_weight = self.details.feed_spawn_rate * self.containers['water'].level

            yield self.containers['NATURAL_FEED'].put(feed_weight)
            self.info(f"Spawned feed weighing {feed_weight:.2f} units")

    def seepage(self):
        ...
        # TODO

    def get_fishes(self) -> list:
        return self.sim.list_assets("Fish", lambda f: getattr(f, "id") in self.fish_ids)

    def exist(self):
        yield self.sim.env.timeout(0)
        
        if self.active:
            # Start the feed spawning process
            self.processes["spawn_feed"] = self.sim.env.process(self.spawn_feed())
    
            # Start the contamination process
            self.processes["contaminate"] = self.sim.env.process(self.contaminate())
