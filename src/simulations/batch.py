import numpy as np
import pandas as pd
from pydantic import Field

from src.models.pond import PondModel
from src.models.fish import FISH_SIZE_DETAILS, FishModel
from src.models.batch import BatchModel
from src.models.farm import FarmModel
from src.simulations.feed import Feed
from src.utils.conversion import to_kilo, to_gram
from src.utils.helper import get_param

class Batch(BatchModel):
    farm_id: str = Field(..., description="The farm id for the batch")
    data: list = Field(default_factory=list, description="The data collected for the batch")

    def model_post_init(self, __context) -> None:
        super().model_post_init(__context)
        
        self.schedules["next_feeding"] = 1
        pond = self.get_pond()
        pond.fish_ids = self.fish_ids
        
        for fish_id in self.fish_ids:
            f = self.sim.get_asset("Fish", fish_id)
            f.batch_id = self.id
            f.pond_id = self.pond_id

        self.processes["existence"] = self.env.process(self.exist())

    def get_pond(self) -> PondModel:
        return self.sim.get_asset("Pond", self.pond_id)

    def get_fishes(self) -> list[FishModel]:
        return self.sim.list_assets("Fish", lambda x: x.id in self.fish_ids)

    def get_farm(self) -> FarmModel:
        return self.sim.get_asset("Farm", self.farm_id)

    def get_batch_weight(self):
        pond = self.get_pond()
        return np.median([f.containers['weight'].level for f in pond.get_fishes()]) if pond.fish_ids else 0

    def get_batch_size(self):
        weight = self.get_batch_weight()
        for key, value in FISH_SIZE_DETAILS.items():
            if value.max_size > weight:
                return key
        return list(FISH_SIZE_DETAILS.keys())[-1]

    def get_next_feeding_time(self):
        """Get the next time to feed the fishes based on feeding hours"""
        farm = self.get_farm()
        feeding_hours: list = get_param(list(farm.business_model.feeding_hours.items()), self.get_batch_weight())            

        # Get the current hour of the day
        now = self.env.now
        day = int(now)
        current_hour = round((now - day) * 24, 4)

        # Check the next feeding hour
        for hour in feeding_hours:
            if hour > current_hour:
                return round(day + (hour/24) - now, 6)

        # If all feeding hours have passed, return the first feeding hour of the next day
        return round(day + 1 + (feeding_hours[0]/24) - now, 6)

    def get_feed_size(self):
        """Get the appropriate feed size based on the median weight of the fishes"""
        all_sizes = list(FISH_SIZE_DETAILS.values())
        feed_size = all_sizes[-1].feed_size

        for fish_size in all_sizes:
            if fish_size.min_size <= self.get_batch_weight() < fish_size.max_size:
                return fish_size.feed_size

        return feed_size

    def feed_fishes(self):
        """Feed the fishes in the pond"""
        farm = self.get_farm()
        pond = self.get_pond()

        while self.active:
            self.info(f"Next feeding in {self.schedules["next_feeding"] * 24} hours")
            yield self.env.timeout(self.schedules["next_feeding"])

            # Get the feed to be consumed by each fish
            hunger_quench_rate: float = get_param(list(farm.business_model.hunger_quench_rate.items()), self.get_batch_weight()) 
            total_hunger = sum([f.get_hunger_weight() for f in pond.get_fishes()])
            # mean_hunger = total_hunger / len(pond.get_fishes()) if pond.get_fishes() else 0
            # self.data.append({"time": self.env.now, "mean_hunger": mean_hunger, "num_fishes": len(pond.get_fishes()), "total_hunger": total_hunger, "hunger_quench_rate": hunger_quench_rate, 'batch_id': self.id, 'pond_id': pond.id, 'farm_id': farm.id})
            feed_weight = total_hunger * hunger_quench_rate
            if feed_weight == 0:
                continue

            # select the appropriate feed
            yield self.env.process(farm.consume_feeds(self.get_feed_size(), feed_weight, self.get_batch_weight(), self.id))
            
            # Feed fishes and update their hunger
            self.info(f'Pour feed into pond')
            yield pond.containers['SUPPLIMENT_FEED'].put(feed_weight)

            self.info(f'Fishes hunt rush')
            yield self.env.all_of([self.env.process(f.hunt_feed('SUPPLIMENT_FEED')) for f in pond.get_fishes()]) 
            
            # Update the next feed time
            self.schedules["next_feeding"] = self.get_next_feeding_time()

    def maintain_pond(self, issolated=False):
        """Keep the pond healthy and secure for the fishes"""
        farm = self.get_farm()
        pond = self.get_pond()

        while self.active or issolated:
            contamination_rate = 1 - pond.containers['health'].level/pond.containers['health'].capacity
            pond_contamination_limit: float = get_param(list(farm.business_model.pond_contamination_limit.items()), self.get_batch_weight()) 
            dirty = contamination_rate >= pond_contamination_limit
            if dirty:
                self.info(f'Pond health is low, decontaminating')
                yield self.env.process(pond.decontaminate())

            yield self.env.process(self.remove_mortalities())
            yield self.env.timeout(1)

    def remove_mortalities(self):
        dead_fishes: list[FishModel] = self.sim.list_assets('Fish', lambda x: (getattr(x, 'id') in self.fish_ids) and (getattr(x, 'active') == False))
        dead_counts = {}
        for f in dead_fishes:
            dead_counts[f.mortality] = dead_counts.get(f.mortality, 0) + 1

        for k, v in dead_counts.items():
            # Log sampling data
            self.sim.add_metric("Mortalities", self.farm_id, {
                'Category': k,
                'Count': v,
                'Batch Id': self.id,
            })

        dead_ids = [f.id for f in dead_fishes]
        self.fish_ids = [id for id in self.fish_ids if id not in dead_ids]

        pond = self.get_pond()
        pond.fish_ids = self.fish_ids
        
        yield self.env.timeout(0)

    def expire(self, issolated=False):
        while self.active or issolated:
            yield self.env.timeout(1)
            age = self.get_age()
            if age >= self.duration:
                yield self.env.process(self.terminate())

    def sample_fishes(self, issolated=False):
        farm = self.get_farm()

        while self.active or issolated:
            # collect random sample
            sampling_size: int = get_param(list(farm.business_model.sampling_size.items()), self.get_batch_weight())
            sample_ids = self.sim.rng.choice(self.fish_ids, sampling_size)
            sample = self.sim.list_assets('Fish', lambda f: getattr(f, 'id') in sample_ids)

            # get the mean and std of the sample weights
            weights = pd.Series([s.containers['weight'].level for s in sample])
            summary = weights.describe()
            summary.index = summary.index.str.capitalize()

            # Log sampling data
            self.sim.add_metric("Samples", self.farm_id, {
                **summary,
                'Batch Id': self.id,
                'Sample Weight (g)': weights.sum()
            })

            # Wait till next sampling time
            sampling_interval: float = get_param(list(farm.business_model.sampling_interval.items()), self.get_batch_weight()) 
            yield self.env.timeout(sampling_interval)
        
    def exist(self):
        if self.active:
            self.env.process(self.schedule(self.duration, self.terminate))

            self.processes['fish_sampling'] = self.env.process(self.sample_fishes())
            self.processes['fish_feeding'] = self.env.process(self.feed_fishes())
            self.processes['pond_maintainance'] = self.env.process(self.maintain_pond())
            self.processes['expiry'] = self.env.process(self.expire())

        yield self.env.timeout(0)
                
    def terminate(self):
        pond = self.get_pond()
        pond.fish_ids = []
        self.active = False
        yield self.env.timeout(0)


        
