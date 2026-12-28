# Backend (Python)

API serwisu do generowania liczb pseudolosowych i zbierania statystyk (FastAPI + SQLAlchemy + SQLite).

## Uruchomienie

Wymagany Python 3.11+. Z katalogu `backend/`:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

API: http://127.0.0.1:8000, dokumentacja Swagger: http://127.0.0.1:8000/docs

## Baza danych i konfiguracja

Backend korzysta domyslnie z lokalnej plikowej bazy SQLite (`backend/data/rng.db`), dzieki czemu nie wymaga konfiguracji zewnetrznego serwera ani regul firewalla.

Konfiguracja w `backend/.env` (wzor w `backend/.env.example`):
- `DATABASE_URL` - adres bazy SQLAlchemy (domyslnie `sqlite:///./data/rng.db`)
- `SAVE_TO_DATABASE` - wlacza lub wylacza zapis losowan do bazy (domyslnie `true`)
- `RANDOM_ORG_API_KEY` - klucz API dla endpointu `POST /randomorg` (bez klucza endpoint zwraca HTTP 503)
- `CORS_ORIGINS` - dodatkowe dozwolone originy CORS oddzielone przecinkiem

Migracje schematu uruchamiaja sie automatycznie przy starcie aplikacji (`lifespan`). Mozna je tez uruchomic recznie:

```bash
python scripts/migrate.py
```

## Testy automatyczne

Z katalogu `backend/`:

```bash
python -m pytest -v
```

Testy uruchamiaja sie na izolowanej bazie SQLite w pamieci (`sqlite:///:memory:`).

## Endpointy

| Metoda | Sciezka | Opis |
|--------|---------|------|
| GET | `/helloworld` | Prosty test dzialania API |
| GET | `/health` | Sprawdzenie statusu API i polaczenia z baza |
| GET | `/generators` | Lista dostepnych generatorow, opisow i limitow |
| POST | `/generate` | Ujednolicony endpoint generowania z wyborem pola `generator` |
| POST | `/baserandom` | Wbudowany generator Pythona (Mersenne Twister) |
| POST | `/lcg` | Liniowy generator kongruencyjny (LCG) |
| POST | `/bbs` | Generator Blum Blum Shub (BBS) |
| POST | `/xorshift32` | 32-bitowy generator Xorshift |
| POST | `/xorshift64` | 64-bitowy generator Xorshift |
| POST | `/randomorg` | Generator zewnetrzny RANDOM.ORG (`seed` zawsze `null`) |
| POST | `/entropy/seed` | Wyznaczenie 63-bitowego ziarna z szumu sprzetowego (SHA-256) |
| GET | `/stats/global` | Statystyki globalne ze wszystkich losowan |
| GET | `/stats/session` | Statystyki sesji (`?session_id=<uuid>`) |
| GET | `/stats/session/{session_id}` | Statystyki konkretnej sesji (parametr sciezki) |
| DELETE | `/stats/session/{session_id}` | Usuniecie losowan danej sesji |
| GET | `/stats/comparison` | Porownanie algorytmow z wbudowanym generatorem i benchmark |

Pelny kontrakt z przykladami JSON znajduje sie w [docs/API_Contract.md](./API_Contract.md).

## Struktura

```text
backend/
├── app/
│   ├── main.py
│   ├── config.py
│   ├── api/routes/
│   │   ├── hello.py
│   │   ├── generate.py
│   │   ├── entropy.py
│   │   └── stats.py
│   ├── schemas/
│   │   ├── generate.py
│   │   ├── entropy.py
│   │   └── stats.py
│   ├── db/
│   │   ├── database.py
│   │   ├── models.py
│   │   └── migrations.py
│   ├── generators/
│   │   ├── base.py
│   │   ├── lcg.py
│   │   ├── bbs.py
│   │   └── xorshift32_64.py
│   ├── entropy/
│   │   └── seed.py
│   └── services/
│       ├── generation.py
│       └── statistics.py
├── scripts/
│   └── migrate.py
└── tests/
    ├── conftest.py
    ├── test_api.py
    └── test_generators_and_entropy.py
```
