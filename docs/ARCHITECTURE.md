# Architektura systemu i dobor wzorcow projektowych

## 1. Schemat graficzny struktury systemu

```mermaid
flowchart LR
    FE["Frontend (Vue 3 / Pinia)"] -->|HTTP JSON / CORS| API["Warstwa API (FastAPI Routes)"]
    API --> SCH["Walidacja DTO (Pydantic Schemas)"]
    API --> GEN["Serwis Generowania (services/generation.py)"]
    API --> STAT["Serwis Statystyk (services/statistics.py)"]
    API --> ENT["Modul Entropii (entropy/seed.py)"]
    GEN --> ALG["Algorytmy (LCG, BBS, Xorshift32/64, BaseRandom, RandomOrg)"]
    GEN --> ENT
    GEN --> ORM["Warstwa Danych (SQLAlchemy ORM + Migrations)"]
    STAT --> ORM
    ORM --> DB[("SQLite File DB (backend/data/rng.db)")]
```

## 2. Zastosowane wzorce architektoniczne i projektowe

1. **Architektura warstwowa (Layered Architecture)**:
   - **Warstwa prezentacji / HTTP** (`app/api/routes/`): przyjmowanie zadan HTTP, obsluga kodow odpowiedzi (200, 422, 503), brak logiki biznesowej ani zapytan SQL.
   - **Warstwa kontraktow / DTO** (`app/schemas/`): deklaratywne modele Pydantic (`GenerateRequest`, `UnifiedGenerateRequest`, `GenerateResponse`, `EntropySeedRequest`, `StatsResponse`, `ComparisonResponse`) oddzielajace format sieciowy JSON od wewnetrznych modeli ORM.
   - **Warstwa logiki biznesowej** (`app/services/`): koordynacja doboru ziarna, uruchamiania generatorow, paczkowanego zapisu i obliczania statystyk.
   - **Warstwa dziedziny** (`app/generators/`, `app/entropy/`): czyste funkcje i klasy matematyczne niezalezne od frameworka webowego i bazy danych.
   - **Warstwa persystencji** (`app/db/`): konfiguracja silnika SQLAlchemy, modele relacyjne (`Draw`, `DrawNumber`, `SchemaMigration`) oraz mechanizm wersjonowanych migracji.

2. **Dependency Injection (Wstrzykiwanie zaleznosci)**:
   - Sesja bazy danych jest wstrzykiwana do endpointow przez `Depends(get_db)`. Pozwala to w testach automatycznych bezinwazyjnie podmienic plikowa baze SQLite na izolowana baze w pamieci (`sqlite:///:memory:`).

3. **Strategy / Unified Dispatcher dla generatorow**:
   - Wszystkie lokalne algorytmy implementuja wspolny kontrakt `(seed: int, count: int, max_value: int) -> list[int]`, a klasa `Xorshift` enkapsuluje konfiguracje wariantow 32- i 64-bitowych. Serwis `generation.py` wybiera strategie na podstawie identyfikatora `GeneratorName` i udostepnia metadane w katalogu `GENERATORS_CATALOG`.

4. **Unit of Work (SQLAlchemy Session)**:
   - Zapis losowania (wiersz w `draws` + paczki wierszy w `draw_numbers`) wykonuje sie w jednej transakcji z automatycznym wycofaniem (`rollback`) w przypadku bledu.

5. **Versioned Database Migrations + Application Lifespan**:
   - Zamiast recznego wykonywania skryptow DDL, schemat bazy jest zarzadzany przez idempotentne migracje zapisywane w tabeli `schema_migrations`, uruchamiane przy starcie aplikacji (`FastAPI lifespan`) oraz dostepne z linii polecen (`scripts/migrate.py`).

## 3. Zastosowane struktury danych

- **Relacyjna para tabel 1:N (`draws` -> `draw_numbers`)**: oddziela metadane pojedynczego losowania od tablicy wylosowanych liczb (z kluczem zlozonym `(draw_id, position)` zachowujacym kolejnosc i `ON DELETE CASCADE` dla szybkiego czyszczenia sesji).
- **Indeksy B-Tree**: `ix_draws_session_id`, `ix_draws_generator`, `ix_draws_created_at`, `ix_draw_numbers_value` optymalizuja filtrowanie statystyk lokalnych i globalnych.
- **Slowniki zliczajace i agregujace (`defaultdict`, `Counter`)**: wyznaczanie entropii Shannona w czasie O(n) oraz grupowanie statystyk per generator w jednym przebiegu po danych.
- **Kubełkowanie (Histogram binning)**: transformacja wartosci surowych oraz znormalizowanych do skali 0-100% (`(value / max_value) * 100`) na tablice przedzialow o zlozonosci O(n).
- **Buforowanie w `RandomOrgJSONRPC`**: kolejkowanie pobranych liczb z zewnetrznego API minimalizujace liczbe wywolan sieciowych.

## 4. Decyzja architektoniczna: SQLite zamiast Azure SQL

Poczatkowo baza byla uruchamiana w Azure SQL, co generowalo problemy z czasem wybudzania instancji (do 60 s), regulami firewalla dla zmiennych adresow IP czlonkow zespolu oraz kompilacja sterownika `pymssql`. Przejscie na lokalna plikowa baze SQLite w trybie WAL zachowuje pelny model SQL (te same tabele, ograniczenia `CHECK` i `FOREIGN KEY`), daje natychmiastowy czas odpowiedzi i zero zewnetrznych zaleznosci. Dzieki SQLAlchemy ewentualny powrot do serwera SQL w przyszlosci wymaga jedynie zmiany zmiennej `DATABASE_URL`.
