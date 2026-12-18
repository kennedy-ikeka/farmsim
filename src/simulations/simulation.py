import os
from typing import Callable, Optional
from pydantic import Field
from pandas import DataFrame, read_csv
import json
from simpy.core import Environment

from src.models.feedstore import FeedBusinessModel
from src.models.farm import FarmBusinessModel
from src.simulations.feedstore import FeedStore
from src.models.calibration import Calibration
from src.models.stock import Phase, Stock
from src.models.asset import Asset
from src.simulations.batch import Batch
from src.simulations.cycle import Cycle
from src.simulations.feed import Feed
from src.simulations.fish import Fish
from src.simulations.pond import Pond
from src.models.simulation import SimulationModel
from src.simulations.farm import Farm
from src.utils.conversion import DAYS_IN_MONTHS, MONTHS_IN_YEAR

ASSET_TYPES: dict[str, type[Asset]] = {
    cls.__name__: cls 
    for cls in (Farm, Cycle, Batch, Fish, Pond, Feed, FeedStore)
}

class Simulation(SimulationModel):
    calibration: Calibration = Field(default_factory=lambda: Calibration(), description="The business models in the simulation")

    def model_post_init(self, __context) -> None:
        super().model_post_init(__context)
        self.initialize()

    def initialize(self):
        for name, business_model in self.calibration.farmers.items():
            self.spawn_farmer(name, business_model)

        for brand, business_model in self.calibration.feed_stores.items():
            self.spawn_feedstore(brand, business_model)

        self.processes["existence"] = self.env.process(self.exist())

    def exist(self):
        while self.active:
            yield self.env.timeout(self.checkpoint_interval)
            self.info(f"Simulation at: {self.get_age()}")

    def get_asset[T: Asset](self, asset_type: str, id: str) -> T:
        asset_collection = self.assets.get(asset_type, {})
        asset = asset_collection.get(id, None)
        if asset is None:
            raise ValueError("Asset not found")
        return asset
    
    def list_assets[T: Asset](self, asset_type: str, where: Optional[Callable[[T], bool]]=None) -> list[T]:
        collection = self.assets.get(asset_type, {})
        if not where:
            return list(collection.values())
        
        return [
            asset
            for asset in collection.values()
            if where(asset)
        ]

    def add_metric(self, domain: str, farm_id: str, data: dict):
        table = self.datasets.get(domain, None)
        if not table:
            self.datasets[domain] = []
            table = self.datasets[domain]

        table.append({"Time": self.env.now, "Farm Id": farm_id, **data})
        self.info(f"{domain}: {data}")

    def spawn_farmer(self, name: str, business_model = FarmBusinessModel()):
        self.info("Spawning Farm business")
        id = len(self.list_assets('Farm'))
        Farm(sim=self, id=str(id), name=name, business_model=business_model)
        self.calibration.farmers[name] = business_model

    def spawn_feedstore(self, brand: str, business_model = FeedBusinessModel()):
        self.info("Spawning Feed business")
        id = len(self.list_assets('FeedStore'))
        FeedStore(sim=self, id=str(id), brand=brand, business_model=business_model)

        business_model.brand = brand
        self.calibration.feed_stores[brand] = business_model

    def load(self, path: str):
        exists = os.path.isdir(path)
        if not exists:
            raise ValueError(f"Simulation in path: {path} not found")

        # Load datasets
        files = [f for f in os.listdir(path) if os.path.isfile(os.path.join(path, f))]
        csvs = filter(lambda x: x.endswith('.csv'), files)

        for f in csvs:
            file = f.split(".")[0]
            frame = read_csv(os.path.join(path, f))
            self.datasets[file] = frame.to_dict(orient="records")

        # Load settings
        with open(f'{path}/settings.json', "rb+") as s:
            settings = json.load(s)

            # Load config
            for k, v in settings['config'].items():
                if k != 'business_models':
                    setattr(self, k, v)
                else:
                    for name, model in v.items():
                        business = FarmBusinessModel(**model)
                        stocks = []
                        for s in model['stocks']:
                            phases = [Phase(**p) for p in s['phases']]
                            stock = Stock(**{**s, 'phases': phases})
                            stocks.append(stock)
                            
                        self.calibration.farmers[name] = business
                        self.calibration.farmers[name].stocks = stocks

    
            # Load assets
            for k, v in settings['assets'].items():
                for i, a in v.items():
                    ASSET_TYPES[k](**a, sim=self)

    def save(self):
        """Save simulation data"""

        # set the id of the simulation
        # create the path
        path = os.path.join(self.out_dir, f'simulations/{self.title}_{self.version}_{self.timestamp}')
        os.makedirs(path, exist_ok=True)

        # save each entities data collections as a single csv
        for table_name, table in self.datasets.items():
            frame = DataFrame(table).sort_values(by="Time").reset_index(names=['Id'])
            frame.to_csv(f"{path}/{table_name}.csv", index=False)

        assets = {
            t: {
                i: a.get_state()
                for i, a in d.items()
            }
            for t, d in self.assets.items()
        }
                
        config = self.get_state(exclude={'assets', 'datasets'})
        settings = {
            "config": config,
            "assets": assets
        }

        with open(f'{path}/settings.json', "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=2, ensure_ascii=False)

    def inflated_price(self, price: float, duration:Optional[float]=None):
        duration = duration if duration is not None else self.get_age()
        months = duration // DAYS_IN_MONTHS
        years = months / MONTHS_IN_YEAR
        return (1 + self.calibration.inflation_rate * years) * price

    def run(self, until: Optional[int]=None, seed: Optional[int] = None, advance=False, reset=False):
        if reset:
            self.version += 1

        if advance and (until is not None):
            duration = self.env.now + until
            self.version += 1
            super().run(until=duration)
            return

        self.seed = self.seed if seed is None else seed
        duration = self.env.now if until is None else until

        self.processes.clear()
        self.datasets.clear()
        self.assets.clear()

        self.env = Environment()
        self.info(f"Rerunning simulation with seed: {self.seed}")
        self.initialize()
        super().run(until=duration)
