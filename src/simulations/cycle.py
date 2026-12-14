from pydantic import Field
import numpy as np

from src.models.batch import BatchModel
from src.simulations.batch import Batch
from src.simulations.fish import Fish
from src.models.farm import FarmModel
from src.models.cycle import CycleModel, Phase
from src.models.fish import FISH_SIZE_DETAILS, FishModel
from src.utils.conversion import to_kilo, to_kobo, to_naira
from utils.helper import get_neighbor, get_param

class Cycle(CycleModel):
    fish_ids: list[str] = Field(default_factory=list, description="The fishes for the cycle")
    
    """A full farming circle, from stocking to harvest"""
    def model_post_init(self, __context) -> None:
        super().model_post_init(__context)
        self.processes['existence'] = self.sim.env.process(self.exist())

    def get_farm(self) -> FarmModel:
        return self.sim.get_asset("Farm", self.farm_id)

    def get_fishes(self) -> list[FishModel]:
        fishes: list[FishModel] = self.sim.list_assets("Fish", lambda x: x.id in self.fish_ids and x.active == True)
        self.fish_ids = [f.id for f in fishes]
        return fishes

    def get_batches(self) -> list[list[BatchModel]]:
        return [
            self.sim.list_assets("Batch", lambda x: x.id in phase_batches)
            for phase_batches in self.batch_ids
        ]

    def split_phase(self, phase: Phase):
        batches: list[list[FishModel]] = []
        fishes = self.get_fishes()
        n_fishes = len(fishes)

        cursor = int(0)
        fishes: list[FishModel] = sorted(fishes, key=lambda f: f.containers['weight'].level)

        for i in phase.fractions:
            stop = int(i * n_fishes) + cursor
            batches.append(fishes[cursor:stop])
            cursor = stop
        return batches

    def run_next_phase(self, issolated = False):
        farm = self.get_farm()

        while self.active or issolated:
            batches = self.get_batches()
            next_phase = len(batches)
            phase = self.stock.phases[next_phase]
            fish_batches = self.split_phase(phase)
            phase_batches: list[str] = []

            for b in fish_batches:
                pond = farm.generate_appropriate_pond(phase.target_size, len(b), phase.duration)
                avaliable_pond = farm.get_available_pond(pond.volume)

                if avaliable_pond != None:
                    pond = avaliable_pond
                else:
                    yield self.sim.env.process(farm.acquire_pond(pond))

                cycles: list[Cycle] = self.sim.list_assets("Cycle", lambda c: getattr(c, 'id') in farm.cycle_ids)
                all_batches = [b for c in cycles for b in c.get_batches()]
                batch_id = len(all_batches) + len(phase_batches)
                fish_ids = [f.id for f in b]
                batch = Batch(
                    sim=self.sim,
                    id=str(batch_id), 
                    farm_id=self.farm_id, 
                    pond_id=pond.id, 
                    fish_ids=fish_ids, 
                    duration=phase.duration, 
                    cycle_id=self.id
                )
                phase_batches.append(batch.id)
                self.sim.add_metric("Batches", self.farm_id, {
                    "Pond Id": pond.id,
                    "Quantity": len(fish_ids),
                    "Size":  batch.get_batch_size(),
                    "Cycle Id": self.id
                })

            self.batch_ids.append(phase_batches)
            yield self.sim.env.timeout(phase.duration)
            yield self.sim.env.process(self.harvest_fishes(phase.harvest))

            n_phases = len(self.stock.phases)
            n_batches = len(batches)
            if n_phases == n_batches:
                yield self.sim.env.process(self.terminate())

    def stock_fishes(self):
        """Buy the fishes for the circle"""
        num_fishes = self.stock.count

        # Buy the fishes and pay for them
        size_list = list(FISH_SIZE_DETAILS)
        fish_details = FISH_SIZE_DETAILS[self.stock.size]
        next_size = get_neighbor(size_list, self.stock.size, 1)
        next_size_weight = FISH_SIZE_DETAILS[next_size].min_size

        fish_size = (fish_details.min_size + next_size_weight) / 2
        total_price = to_naira(num_fishes * self.sim.inflated_price(fish_details.default_price))
        total_price_kobo = to_kobo(total_price)

        farm = self.get_farm()
        yield self.sim.env.process(farm.transact("debit", total_price_kobo, "fishes", self.tag, num_fishes))

        # Create the fishes and stock them in the pond
        deviation = fish_size * self.stock.std
        for _ in range(num_fishes):            
            weight = min([max([self.sim.rng.normal(fish_size, deviation), fish_details.min_size]), next_size_weight])
            fish = Fish(
                sim=self.sim,
                pond_id=farm.stocking_pond_id, 
                type='Catfish', 
                cycle_id=self.id, 
                farm_id=farm.id,
                options={"weight": weight}
            )
            self.fish_ids.append(fish.id)

        self.sim.add_metric("Cycles", self.farm_id, {
            "Quantity": self.stock.count,
            "Price": total_price_kobo,
            "Size": self.stock.size,
            "Cycle Id": self.id,
        })

    def get_harvest_price(self, to_harvest: list):
        median_weight = np.median([f.containers['weight'].level for f in to_harvest])
        size_list = [(v.min_size, v.default_price) for k, v in FISH_SIZE_DETAILS.items()]
        kilo_price = get_param(size_list, median_weight)[1]

        total_weight = sum(f.containers['weight'].level for f in to_harvest)
        total_price = to_naira(self.sim.inflated_price(kilo_price) * to_kilo(total_weight))
        return to_kobo(total_price)


    def harvest_fishes(self, fraction = 1.0):
        """Harvest and sell the fishes to a buyer"""

        c_fishes = self.get_fishes()
        fishes = sorted(c_fishes, key=lambda f: f.containers['weight'].level)
        num_harvest = int(fraction * len(c_fishes))
        if num_harvest == 0:
            yield self.sim.env.timeout(0)
            return

        to_harvest = fishes[:num_harvest]
        total_weight = sum(f.containers['weight'].level for f in to_harvest)
        total_cost = self.get_harvest_price(to_harvest)

        farm = self.get_farm()
        yield self.sim.env.process(farm.transact("credit", total_cost, "fishes", self.tag, len(to_harvest)))
        self.sim.add_metric("Harvests", self.farm_id, {
            "Total Weight (g)": round(total_weight, 2),
            "Quantity": num_harvest,
            "Price": total_cost,
            "Cycle Id": self.id,
        })

        for fish in to_harvest:
            yield self.sim.env.process(fish.terminate())
        self.fish_ids = [f.id for f in fishes[num_harvest:]]

    def exist(self):
        self.start_time = self.sim.env.now

        if self.active:
            self.sim.env.process(self.schedule(self.stock.duration, self.terminate))
            yield self.sim.env.process(self.stock_fishes())
            self.processes["run_phases"] = self.sim.env.process(self.run_next_phase())  
    
        yield self.sim.env.timeout(0)

    def terminate(self):
        self.info("Terminating cycle")
        self.active = False

        batches = self.get_batches()
        last_phase = batches[-1]   
        for b in last_phase:
            yield self.sim.env.process(b.terminate())
