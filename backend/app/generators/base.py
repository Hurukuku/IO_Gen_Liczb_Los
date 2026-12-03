import random
import json
import urllib.request
import os
from dotenv import load_dotenv

load_dotenv()

class RandomOrgJSONRPC:
    API_URL = "https://api.random.org/json-rpc/4/invoke"

    def __init__(self, min_val: int = 0, max_val: int = 1_000_000_000, batch_size: int = 100):
        self.api_key = os.getenv("RANDOM_ORG_API_KEY")
        self.min_val = min_val
        self.max_val = max_val
        self.batch_size = batch_size
        self._buffer: list[int] = []
        self._req_id = 0

    def _fetch_batch(self) -> None:
        self._req_id += 1
        payload = {
            "jsonrpc": "2.0",
            "method": "generateIntegers",
            "params": {
                "apiKey": self.api_key,
                "n": self.batch_size,
                "min": self.min_val,
                "max": self.max_val,
                "replacement": True,  # True = losowanie ze zwracaniem
            },
            "id": self._req_id,
        }

        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            self.API_URL,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        with urllib.request.urlopen(req, timeout=10) as response:
            result = json.loads(response.read().decode("utf-8"))

        if "error" in result:
            err = result["error"]
            raise RuntimeError(f"Błąd API random.org [{err.get('code')}]: {err.get('message')}")

        self._buffer = result["result"]["random"]["data"]

    def next_int(self) -> int:
        if not self._buffer:
            self._fetch_batch()
        return self._buffer.pop()


def random_org_gen(min_val: int = 1, max_val: int = 1000, batch_size: int = 20) -> list[int]:
    rng = RandomOrgJSONRPC(min_val, max_val, batch_size)
    return [rng.next_int() for _ in range(batch_size)]

def base_random_gen(seed: int, count: int, max_value: int) -> list[int]:
    rng = random.Random(seed)
    return [rng.randint(0, max_value) for _ in range(count)]