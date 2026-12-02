class Xorshift32:

    mask32 = 0xFFFFFFFF
    mask64 = 0xFFFFFFFFFFFFFFFF

    pow232 = 4294967296.0
    pow264 = 18446744073709551616.0

    def __init__(self, seed: int, a: int = 13, b: int = 17, c: int = 5):
        self.state = seed & self.mask32
        if self.state == 0:
            raise ValueError("Seed dla xorshift32 nie może wynosić 0.")
        self.a = a
        self.b = b
        self.c = c

    def next_int(self) -> int:
        x = self.state
        x ^= (x << self.a) & self.mask32
        x ^= (x >> self.b)
        x ^= (x << self.c) & self.mask32
        self.state = x
        return x

    def next_float(self) -> float:
        return self.next_int() / self.pow232


def xorshift32_random_gen(seed: int, count: int, max_value: int) -> list[int]:
    rng = Xorshift32(seed)
    return [rng.next_int() for _ in range(count)]