# Database (SQLite)

Baza danych zostala zmigrowana z uslugi chmurowej Azure SQL na lokalna relacyjna baze plikowa SQLite (`backend/data/rng.db`) zarzadzana przez SQLAlchemy. Rozwiazanie zachowuje ten sam schemat relacyjny, eliminuje problemy z usypianiem instancji chmurowej i regulami sieciowymi, oraz pozwala na natychmiastowe uruchomienie projektu lokalnie.

## Diagram relacji

![Diagram bazy danych](https://raw.githubusercontent.com/Hurukuku/IO_Gen_Liczb_Los/refs/heads/main/docs/database.png)

## Tabele

### `draws`
Przechowuje metadane kazdego pojedynczego losowania:
- `id` (`INTEGER PRIMARY KEY AUTOINCREMENT`) - identyfikator losowania
- `session_id` (`CHAR(32) NULL`) - opcjonalny UUID sesji uzytkownika do statystyk lokalnych
- `generator` (`VARCHAR(20) NOT NULL`) - nazwa generatora (`lcg`, `bbs`, `baserandom`, `xorshift32`, `xorshift64`, `randomorg`)
- `seed` (`BIGINT NULL`) - uzyte ziarno (`NULL` dla `randomorg`)
- `max_value` (`INTEGER NOT NULL`, `>= 1`) - gorny zakres losowania (`0..max_value`)
- `created_at` (`DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP`) - czas utworzenia losowania (UTC)

### `draw_numbers`
Przechowuje wylosowane wartosci powiazane z tabela `draws`:
- `draw_id` (`INTEGER NOT NULL`, FK -> `draws.id ON DELETE CASCADE`)
- `position` (`INTEGER NOT NULL`) - indeks liczby w danym losowaniu (od 0)
- `value` (`INTEGER NOT NULL`) - wylosowana wartosc
- Klucz glowny zlozony: `(draw_id, position)`

### `schema_migrations`
Tabela techniczna przechowujaca zastosowane wersje migracji:
- `version` (`VARCHAR(64) PRIMARY KEY`)
- `applied_at` (`DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP`)

## Indeksy i ustawienia SQLite

Przy nawiazywaniu polaczenia w `backend/app/db/database.py` automatycznie wlaczane sa:
- `PRAGMA foreign_keys=ON` (wymuszenie integralnosci referencyjnej i `ON DELETE CASCADE`)
- `PRAGMA journal_mode=WAL` (bezpieczny rownolegly odczyt i zapis dla bazy plikowej)
- `PRAGMA busy_timeout=5000`

Utworzone indeksy:
- `ix_draws_session_id` na `draws(session_id)`
- `ix_draws_generator` na `draws(generator)`
- `ix_draws_created_at` na `draws(created_at)`
- `ix_draw_numbers_value` na `draw_numbers(value)`

## Migracje

Migracje znajduja sie w `backend/app/db/migrations.py`:
1. `001_initial_schema` - utworzenie tabel `draws` i `draw_numbers` wraz z ograniczeniami `CHECK` i `FOREIGN KEY`
2. `002_add_stats_indexes` - utworzenie indeksow przyspieszajacych zapytania statystyczne

Migracje wykonuja sie automatycznie przy starcie FastAPI oraz recznie przez:

```bash
cd backend
python scripts/migrate.py
```

Plik bazy (`*.db`, `*.db-wal`, `*.db-shm`) jest ignorowany w `.gitignore`.
