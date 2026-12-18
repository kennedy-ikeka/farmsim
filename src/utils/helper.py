from typing import Any, Optional
from numba import jit

from src.utils.literals import FEED_SIZES
from src.utils.conversion import to_kobo

@jit
def speak(info: str, tag: str, message: str, now: str):
    print(f"[{info}] - @[{now}] -- {tag} -: {message}")

def get_param(params: list[tuple[float, Any]], value: float) -> tuple[float, Any]:
    params.sort(key=lambda x: x[0], reverse=True)
    for p in params:        
        if p[0] <= value:
            return p
        
    return params[0]

def get_neighbor(params: list[Any], key, distance=1):
    index = params.index(key)
    neighbor_index = index + distance
    neighbor_index = (
        index if index < len(params) 
        else neighbor_index if 0 < neighbor_index > len(params)
        else 0 if neighbor_index < 0
        else len(params)
    )

    return params[neighbor_index]
