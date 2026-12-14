from dataclasses import dataclass

from pydantic import Field
from typing_extensions import Literal

from src.utils.literals import FEED_SIZES, FISH_TYPES
from src.models.animal import AnimalModel
from utils.conversion import EPS

@dataclass
class FishSize:
    min_size: float
    feed_size: FEED_SIZES
    feeding_ratio: float
    default_price: float


FISH_SIZE_DETAILS = {
    "Hatched": FishSize(EPS, '0.5', 0.05, 2_00),
    "Fry": FishSize(1, '0.6', 0.045, 10_00),
    "Small_Fingerlin": FishSize(5, '0.8', 0.04, 25_00),
    "Medium_Fingerlin": FishSize(10, '1.2', 0.04, 40_00),
    "Large_Fingerlin": FishSize(20, '1.5', 0.035, 70_00),
    "Juveniles": FishSize(50, '2', 0.03, 150_00),
    "Small_Table": FishSize(100, '2', 0.025, 550_00),
    "Medium_Table": FishSize(250, '4', 0.02, 1500_00),
    "Large_Table": FishSize(500, '6', 0.015, 3000_00),
    "Small_Jumbo": FishSize(1000, '6', 0.01, 4500_00),
    "Medium_Jumbo": FishSize(2000, '6', 0.01, 4500_00),
    "Large_Jumbo": FishSize(5000, '6', 0.01, 4500_00),
}

class FishModel(AnimalModel):
    pond_id: str = Field(..., description="The id of the fish pond")
    type: FISH_TYPES = Field(..., description="The type of fish")
