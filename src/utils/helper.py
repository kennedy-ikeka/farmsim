from typing import Any
from numba import jit

@jit
def speak(info: str, tag: str, message: str, now: float):
    print(f"[{info}] - @[{now}] -- {tag} -: {message}")

def get_param(params: list[tuple[int, Any]], value: float) -> Any:
    params.sort(key=lambda x: x[0], reverse=True)
    for p in params:
        if p[0] <= value:
            return p[1]

    return params[0][1]