MODULUS = 2**32
A = 1664525
C = 1013904223


def lcg(seed: int, count: int, max_value: int) -> list[int]:
    x = seed % MODULUS
    numbers = []
    for _ in range(count):
        x = (A * x + C) % MODULUS
        numbers.append(x * (max_value + 1) // MODULUS)
    return numbers
