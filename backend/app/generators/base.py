import random


def base_random_gen(seed: int, count: int, max_value: int) -> list[int]:
    rng = random.Random(seed)
    return [rng.randint(0, max_value) for _ in range(count)]
