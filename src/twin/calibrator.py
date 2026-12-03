from os.path import join, isdir, isfile
from os import listdir
from pandas import read_csv, DataFrame
from pydantic import BaseModel, ConfigDict, Field

from src.models.simulation import SimulationModel
from src.simulations.feed import Feed
from src.utils.config import DATA_DIR
from src.utils.injest import load_observation, iter_rows


class Calibrator(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    sim: SimulationModel = Field(default_factory=lambda: SimulationModel(), description="The simulation")
    datasets: dict[str, DataFrame] = Field(default_factory=dict, description="The calibration datasets")

    def model_postinit(self,) -> None:
        ...

    def injest_observations(self):
        path = join(DATA_DIR, f'observations')
        exists = isdir(path)
        if not exists:
            raise ValueError(f"Observation in path: {path} not found")

        # Load datasets
        files = [f for f in listdir(path) if isfile(join(path, f))]
        csvs = filter(lambda x: x.endswith('.csv'), files)

        for f in csvs:
            file_path = f"{path}/{f}"
            self.datasets[f.replace('.csv', '')] = load_observation(file_path)

    def calibrate_feeds(self):
        feeds_df = self.datasets['Feeds']
        feedings_df = self.datasets['Feeding']

        for row in iter_rows(feeds_df, len(feeds_df)):
            Feed(sim=self.sim, size=row['Size (mm)'], name=row['Brand'])

    def calibrate_ponds(self):
        ...

    def calibrate_fishes(self):
        ...

    def calibrate_batches(self):
        ...

    def calibrate_cycles(self):
        ...

    def calibrate_farm(self):
        ...