import math

P = 50023
Q = 65003
N = P * Q
WARMUP_STEPS = 10


def blum_blum_shub(seed: int, count: int, max_value: int) -> list[int]:
    x = seed % N
    if x < 2 or math.gcd(x, N) != 1:
        x = 2

    for _ in range(WARMUP_STEPS):
        x = (x * x) % N

    numbers = []
    for _ in range(count):
        x = (x * x) % N
        numbers.append(x * (max_value + 1) // N)
    return numbers
