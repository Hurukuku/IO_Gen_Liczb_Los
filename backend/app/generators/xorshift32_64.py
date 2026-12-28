from typing import Literal

class Xorshift:
    _CONFIGS = {
        32: {
            "mask": 0xFFFFFFFF,
            "default_shifts": (13, 17, 5),
            "max_shift": 31,
        },
        64: {
            "mask": 0xFFFFFFFFFFFFFFFF,
            "default_shifts": (13, 7, 17),
            "max_shift": 63,
        },
    }

    def __init__(
            self,
            seed: int,
            bits: Literal[32, 64] = 32,
            shifts: tuple[int, int, int] | None = None,
    ):
        if bits not in self._CONFIGS:
            raise ValueError("Obsługiwane rozmiary bitowe to wyłącznie 32 lub 64.")

        cfg = self._CONFIGS[bits]
        self.bits = bits
        self.mask = cfg["mask"]
        self._max_val = float(1 << bits)

        self.state = seed & self.mask
        if self.state == 0:
            raise ValueError(f"Seed dla xorshift{bits} nie może wynosić 0.")

        chosen_shifts = shifts if shifts is not None else cfg["default_shifts"]
        max_s = cfg["max_shift"]

        if len(chosen_shifts) != 3 or not all(1 <= s <= max_s for s in chosen_shifts):
            raise ValueError(
                f"Dla wariantu {bits}-bitowego przesunięcia muszą być trójką liczb z zakresu 1-{max_s}."
            )

        self.a, self.b, self.c = chosen_shifts

    def next_int(self) -> int:
        x = self.state
        x ^= (x << self.a) & self.mask
        x ^= (x >> self.b)
        x ^= (x << self.c) & self.mask
        self.state = x
        return x

    def next_float(self) -> float:
        return self.next_int() / self._max_val


WARMUP_STEPS = 10


def _xorshift_gen(seed: int, count: int, max_value: int, bits: Literal[32, 64]) -> list[int]:
    state = seed % 2**bits
    if state == 0:
        state = 1

    rng = Xorshift(state, bits)
    for _ in range(WARMUP_STEPS):
        rng.next_int()

    return [rng.next_int() * (max_value + 1) // 2**bits for _ in range(count)]


def xorshift32_random_gen(seed: int, count: int, max_value: int) -> list[int]:
    return _xorshift_gen(seed, count, max_value, 32)


def xorshift64_random_gen(seed: int, count: int, max_value: int) -> list[int]:
    return _xorshift_gen(seed, count, max_value, 64)
