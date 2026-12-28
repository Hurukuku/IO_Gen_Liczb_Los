# Raport z testowania oprogramowania (Backend i Baza danych)

Data wykonania raportu: 28.12.2026
Zakres: API backendowe (FastAPI), moduly generatorow i entropii, warstwa bazy danych SQLite oraz modul statystyk.
Narzedzia testowe: `pytest 9.2.0`, `fastapi.testclient.TestClient`, `httpx 0.29.0`, izolowana baza SQLite w pamieci (`sqlite:///:memory:`) oraz tymczasowe bazy plikowe (`tmp_path`).

## 1. Strategia testowania i dobor danych testowych

Testy zostaly zaprojektowane w podziale na cztery warstwy:
1. **Testy jednostkowe generatorow i entropii** (`backend/tests/test_generators_and_entropy.py`):
   - klasy rownowaznosci: generatory deterministyczne (`lcg`, `bbs`, `baserandom`, `xorshift32`, `xorshift64`),
   - wartosci brzegowe ziarna: `seed = 0`, `seed = -1`, `seed = -999999999`, `seed = 2^62`,
   - wejscie entropii sprzetowej: lista probek `float`, `data_base64`, `text`, dane puste, `NaN`, niepoprawne base64.
2. **Testy warstwy bazodanowej i migracji** (`backend/tests/test_database.py`):
   - baza plikowa SQLite: weryfikacja `PRAGMA journal_mode=WAL` oraz `PRAGMA foreign_keys=ON`,
   - idempotentnosc wersjonowanych migracji (`001_initial_schema`, `002_add_stats_indexes`) i istnienie indeksow,
   - naruszenia wiezow integralnosci `CHECK` (niepoprawna nazwa generatora, `max_value = 0`),
   - zapis paczkowy powyzej rozmiaru paczki (1250 liczb > 500) i zachowanie kolejnosci `position`,
   - kaskadowe usuwanie (`ON DELETE CASCADE`) po wyczyszczeniu sesji,
   - dzialanie flagi `SAVE_TO_DATABASE=false`.
3. **Testy jakosci statystyk, wartosci brzegowych i wydajnosci** (`backend/tests/test_statistics_and_performance.py`):
   - weryfikacja dokladnych wartosci metryk (`mean`, `median`, `variance`, `std_dev`, `min`, `max`) na znanym zbiorze `[10, 20, 30, 40, 50]`,
   - przypadek zdegenerowany histogramu (wszystkie wartosci identyczne: `[42, 42, 42]`),
   - weryfikacja rownomiernosci rozkladu dla 5 000 probek kazdego lokalnego generatora (srednia w przedziale `[45, 55]` oraz licznosc kazdego z 10 koszykow w granicach `[300, 750]`),
   - wartosci brzegowe API: `seed = -(2^63)`, `seed = 2^63 - 1`, `count = 1`, `count = 10000`, `max_value = 1`, `max_value = 1000000` oraz odrzucanie wartosci poza zakresem (HTTP 422),
   - weryfikacja naglowkow CORS (`OPTIONS /generate`) i czasu generowania 10 000 liczb (`GET /stats/comparison`).
4. **Testy integracyjne endpointow REST** (`backend/tests/test_api.py`):
   - pelne scenariusze HTTP dla `/helloworld`, `/health`, `/generators`, `/generate`, `/lcg`, `/bbs`, `/baserandom`, `/xorshift32`, `/xorshift64`, `/randomorg` (mock 200 i 503), `/entropy/seed`, `/stats/global`, `/stats/session`, `/stats/session/{session_id}` (GET i DELETE), `/stats/comparison`.

## 2. Podsumowanie wynikow wykonania testow

Komenda uruchomienia: `cd backend && .venv/bin/python -m pytest -v`

| Plik testowy | Liczba przypadkow | Zaliczone | Niezaliczone | Czas wykonania |
|---|---:|---:|---:|---:|
| `tests/test_api.py` | 6 | 6 | 0 | ~0.08 s |
| `tests/test_database.py` | 5 | 5 | 0 | ~0.05 s |
| `tests/test_generators_and_entropy.py` | 28 | 28 | 0 | ~0.04 s |
| `tests/test_statistics_and_performance.py` | 9 | 9 | 0 | ~0.20 s |
| **Razem** | **48** | **48 (100%)** | **0** | **0.37 s** |

## 3. Wyniki pomiarow wydajnosci (10 000 liczb, zakres 0-1000)

Pomiar uzyskany z endpointu `GET /stats/comparison` (Python 3.15.2, macOS):

| Algorytm | Kategoria | Czas dla 10 000 liczb (ms) | Bezpieczenstwo kryptograficzne |
|---|---|---:|---|
| `baserandom` (MT19937 w C) | wbudowany | 0.940 ms | Nie |
| `lcg` | wlasny | 1.348 ms | Nie |
| `bbs` | wlasny | 1.436 ms | Tak (CSPRNG) |
| `xorshift32` | wlasny | 2.810 ms | Nie |
| `xorshift64` | wlasny | 2.962 ms | Nie |
| `randomorg` | zewnetrzny | zalezny od sieci | Tak (TRNG) |

## 4. Statystyka znalezionych i naprawionych bledow

Podczas projektowania, migracji bazy oraz testowania wykryto i usunieto 6 defektow:

| ID | Kategoria | Priorytet | Opis znalezionego bledu | Sposob naprawy | Status |
|---|---|---|---|---|---|
| BUG-01 | Baza danych | Krytyczny | Azure SQL usypial instancje i odrzucal polaczenia z powodu regul firewalla IP oraz problemow sterownika `pymssql` | Migracja na lokalna plikowa baze SQLite w trybie WAL z automatycznym tworzeniem katalogu i konfiguracja przez `DATABASE_URL` | Naprawiony |
| BUG-02 | Baza danych / ORM | Wysoki | Typ `BIGINT` w SQLite nie wspiera automatycznej inkrementacji klucza glownego (`AUTOINCREMENT` wymaga `INTEGER PRIMARY KEY`) | Zastosowano `BigInteger().with_variant(Integer, "sqlite")` w `app/db/models.py` | Naprawiony |
| BUG-03 | Integralnosc danych | Wysoki | SQLite domyslnie wylacza obsluge kluczy obcych, przez co usuniecie sesji zostawialo osierocone wiersze w `draw_numbers` | Dodano listener SQLAlchemy wykonujacy `PRAGMA foreign_keys=ON` dla kazdego polaczenia | Naprawiony |
| BUG-04 | Generatory | Sredni | Przekazanie `seed = 0` lub wielokrotnosci `2^32` / `2^64` do `Xorshift` powodowalo wyjatek `ValueError` | Dodano normalizacje stanu `if state == 0: state = 1` oraz warstwe rozgrzewki `WARMUP_STEPS = 10` | Naprawiony |
| BUG-05 | Statystyki | Sredni | Dla zbioru samych identycznych wartosci (`min == max`) obliczanie szerokosci koszyka histogramu dzielilo przez zero | Dodano zabezpieczenie `if hi <= lo: hi = lo + 1.0` w `build_histogram` | Naprawiony |
| BUG-06 | Walidacja wejscia | Niski | Wartosci `NaN` i `Infinity` w probkach szumu mogly przejsc do pakowania binarnego bez jawnego bledu 422 | Dodano sprawdzanie `math.isfinite(numeric)` i limity rozmiaru payloadu w `app/entropy/seed.py` | Naprawiony |

Podsumowanie bledow wedlug priorytetu:
- Krytyczne: 1 (naprawiono: 1)
- Wysokie: 2 (naprawiono: 2)
- Srednie: 2 (naprawiono: 2)
- Niskie: 1 (naprawiono: 1)
- Lacznie wykrytych: 6, otwartych: 0 (100% zamknietych).
