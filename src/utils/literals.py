from typing import Literal


FEED_GRADE = Literal['High', 'Medium', 'Low']
FEED_SIZES = Literal['0.5', '0.6', '0.8', '1', '1.2', '1.5', '2', '4', '6', '8', '9', '12']
FEED_PACKS = Literal['1', '5', '15', '25', '40']

FISH_TYPES = Literal[
    "Catfish",
    "Tilapia"
]

FISH_SIZE_LABELS = Literal[
    "Hatched",
    "Fry",
    "Small_Fingerlin",
    "Medium_Fingerlin",
    "Large_Fingerlin",
    "Juveniles",
    "Small_Table",
    "Medium_Table",
    "Large_Table",
    "Jumbo"
]