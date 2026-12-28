# Kontrakt API

Bazowy adres lokalny: `http://127.0.0.1:8000`

Wszystkie endpointy przyjmuja i zwracaja `application/json`.

## 1. System i metadane

### `GET /helloworld`
Zwraca `"Hello, World!"`.

### `GET /health`
Sprawdza stan API i polaczenia z baza danych.

```json
{
  "status": "ok",
  "database": "ok"
}
```

### `GET /generators`
Zwraca liste wspieranych algorytmow oraz limity parametrow.

```json
{
  "generators": [
    {
      "id": "lcg",
      "name": "LCG (Linear Congruential Generator)",
      "short_name": "LCG",
      "description": "Liniowy generator kongruencyjny...",
      "endpoint": "/lcg",
      "supports_seed": true,
      "cryptographically_secure": false,
      "is_builtin": false,
      "is_external": false,
      "formula": "X_{n+1} = (a * X_n + c) mod m"
    }
  ],
  "limits": {
    "min_count": 1,
    "max_count": 10000,
    "min_max_value": 1,
    "max_max_value": 1000000
  }
}
```

## 2. Generowanie liczb

### `POST /lcg`, `POST /bbs`, `POST /baserandom`, `POST /xorshift32`, `POST /xorshift64`, `POST /randomorg`

Request body:
```json
{
  "seed": 1337,
  "noise": [0.12, -0.45, 0.88],
  "count": 10,
  "max_value": 100,
  "session_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

Zasady doboru ziarna:
- Jesli podano `seed` (int w zakresie 64-bitowym ze znakiem), ma pierwszenstwo (`seed_source: "manual"`).
- Jesli nie podano `seed`, ale podano `noise` (tablica liczb zmiennoprzecinkowych lub string), backend wyznacza 63-bitowy seed przez SHA-256 (`seed_source: "hardware"`). Surowy szum nie jest zapisywany w bazie.
- Jesli oba pola pominieto, uzywany jest zegar serwera `time.time_ns()` (`seed_source: "clock"`).
- Dla `/randomorg` ziarno jest ignorowane, zwracane jest `"seed": null` i `"seed_source": "external"`.

### `POST /generate`
Ujednolicony endpoint przyjmujacy to samo body co powyzej oraz wymagane pole `generator` (`lcg` | `bbs` | `baserandom` | `xorshift32` | `xorshift64` | `randomorg`).

Response body (HTTP 200):
```json
{
  "draw_id": 1,
  "generator": "lcg",
  "seed": 1337,
  "seed_source": "manual",
  "count": 10,
  "max_value": 100,
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "numbers": [42, 17, 88, 3, 91, 55, 12, 74, 60, 29]
}
```

Kody bledow:
- `422 Unprocessable Entity` - bledne parametry wejsciowe
- `503 Service Unavailable` - blad zapisu do bazy lub niedostepnosc `random.org`

## 3. Entropia sprzetowa

### `POST /entropy/seed`
Zamienia surowe probki szumu z mikrofonu lub kamery na 63-bitowe ziarno bez zapisywania danych na serwerze. Wymagane co najmniej jedno z pol: `samples` (lista float), `data_base64` (string base64) lub `text` (string).

Request body:
```json
{
  "samples": [0.12, -0.45, 0.88, 0.01]
}
```

Response body (HTTP 200):
```json
{
  "seed": 6123984712349871234,
  "source": "hardware",
  "samples_count": 4,
  "entropy_bits_per_byte": 3.5
}
```

## 4. Statystyki i porownanie algorytmow

### `GET /stats/global`
Parametry query:
- `generator` (opcjonalny) - filtr po nazwie generatora
- `bins` (opcjonalny, domyslnie `10`, zakres `1..100`) - liczba przedzialow histogramu
- `recent_limit` (opcjonalny, domyslnie `20`, zakres `1..100`) - liczba ostatnich losowan

### `GET /stats/session?session_id=<uuid>` oraz `GET /stats/session/{session_id}`
Parametry query takie same jak w `/stats/global`. Zwraca statystyki wylacznie dla wskazanej sesji.

Response body (HTTP 200):
```json
{
  "scope": "global",
  "session_id": null,
  "generator_filter": null,
  "draws_count": 2,
  "total_numbers": 100,
  "min_value": 1,
  "max_value": 198,
  "mean": 68.42,
  "median": 61.5,
  "variance": 2410.12,
  "std_dev": 49.093,
  "histogram": [
    {
      "bin_start": 1.0,
      "bin_end": 20.7,
      "label": "1-20.7",
      "count": 14,
      "percentage": 14.0
    }
  ],
  "normalized_histogram": [
    {
      "bin_start": 0.0,
      "bin_end": 10.0,
      "label": "0-10",
      "count": 10,
      "percentage": 10.0
    }
  ],
  "by_generator": [
    {
      "generator": "lcg",
      "draws_count": 1,
      "total_numbers": 40,
      "min_value": 2,
      "max_value": 98,
      "mean": 49.5,
      "std_dev": 28.1
    }
  ],
  "recent_draws": [
    {
      "id": 2,
      "session_id": "550e8400-e29b-41d4-a716-446655440000",
      "generator": "bbs",
      "seed": 200,
      "max_value": 200,
      "count": 60,
      "created_at": "2026-12-28T14:30:00"
    }
  ]
}
```

### `DELETE /stats/session/{session_id}`
Usuwa wszystkie losowania wskazanej sesji (kaskadowo usuwa powiazane `draw_numbers`).

```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "deleted_draws": 1
}
```

### `GET /stats/comparison`
Parametry query:
- `include_benchmark` (opcjonalny, domyslnie `true`) - dolacza lokalny pomiar czasu generowania 10 000 liczb (w ms) dla kazdego lokalnego algorytmu.

Zwraca statyczne wlasciwosci algorytmow (wzor, okres, szybkosc, bezpieczenstwo kryptograficzne) zestawione z wbudowanym `baserandom` oraz zaobserwowane statystyki z bazy danych.
