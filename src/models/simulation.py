from datetime import datetime
from typing import Callable, Generator, Optional
from typing_extensions import Literal
from numpy import random

from pydantic import BaseModel, Field, computed_field

from src.models.entity import Entity
from src.utils.config import DATA_DIR

class SimulationModel(Entity):
    title: str = Field(default="Random", description="The title of the simulation")
    speakers: list[Literal['Simulation', 'Assets']] = Field(default=['Simulation'], description="The log level")
    assets: dict[str, dict] = Field(default_factory=dict, description="The simulation assets")
    timestamp: str = Field(default=datetime.now().strftime("%Y_%m_%d_%H_%M_%S"), description="The time the simulation started")
    seed: int = Field(default=0, description="The simulation seed")
    datasets: dict[str, list[dict]] = Field(default_factory=dict, description="The tables for the entity")
    out_dir: str = Field(default=DATA_DIR, description="The directory to store dataset")
    checkpoint_interval: int = Field(default=1, description="Optional parameters")
    inflation_rate: float = Field(default=0.2, description="The rate of inflation in the simulation", gt=0, lt=1)
    version: int = Field(default=0, description="The simulation version")

    @computed_field
    @property
    def rng(self) -> random.Generator:
        return self._rng

    def model_post_init(self, __context):
        super().model_post_init(__context)
        self._rng = random.default_rng(self.seed)

    def load(self, path: str):
        ...

    def save(self, path: str):
        ...

    def spawn_farmer(self, name: str, business_model):
        ...

    def spawn_feedstore(self, brand: str, business_model):
        ...

    def exist(self) -> Generator:
        ...

    def add_metric(self, domain: str, id: str, data: dict):
        ...

    def get_asset[T](self, asset_type: str, id: str) -> T:
        ...

    def list_assets[T](self, asset_type: str, where: Optional[Callable[[T], bool]] = None) -> list[T]:
        ...

    def inflated_price(self, price: float, duration: Optional[float]=None) -> float:
        ...

    def rerun(self, seed: Optional[int] = None):
        ...