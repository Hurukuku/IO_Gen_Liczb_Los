# Backend (Python)

API serwisu do losowania liczb (FastAPI).

## Uruchomienie

Wymagany Python 3.11+. Z katalogu `backend/`:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

API: http://127.0.0.1:8000, dokumentacja (Swagger): http://127.0.0.1:8000/docs

## Endpointy

| Metoda | Ścieżka       | Opis                               |
|--------|---------------|------------------------------------|
| GET    | `/helloworld` | test działania API                 |
| POST   | `/baserandom` | Zwrot tablicy wylosowanych liczb.  |
| POST   | `/lcg`        | Zwrot tablicy wylosowanych liczb.  |
| POST   | `/bbs`        | Zwrot tablicy wylosowanych liczb.  |

```json
Request body:
    {
        "seed": int, //Generowany na podstawie zegara serwera jezeli nie podany
        "count": int, //ile liczb ma być wylosowane // MIN: 1, MAX 10_000
        "max_value": int //MIN: 1, MAX: 1_000_000
    }

Response body:
    {
        "seed": int, //Jaki seed wykorzystany do wygenerowania, zwrotka tymczasowa
        "numbers": list[] //Lista ze wszystkimi wygenerowanymi liczbami
    }

```    
## Struktura


app/
├── main.py            # punkt wejścia aplikacji
├── config.py          # konfiguracja (zmienne środowiskowe)
├── api/routes/        # endpointy HTTP (hello, generate, stats)
├── schemas/           # modele żądań i odpowiedzi (kontrakt API)
├── db/                # połączenie z bazą SQL i modele tabel
├── generators/        # algorytmy losowania (wspólny interfejs w base.py)
├── entropy/           # zamiana szumu z kamery/mikrofonu na ziarno
└── services/          # logika: generowanie z zapisem, statystyki
```
