# Generator liczb losowych

Serwis API + aplikacja webowa do losowania liczb. Udostępnia kilka metod losowania,
a jako ziarno może posłużyć szum z kamery lub mikrofonu komputera.

> Status: Endpointy zwracają wylosowane liczby

## Struktura

```
backend/    # API w Pythonie
frontend/   # aplikacja webowa
docs/       # kontrakt API i schemat bazy danych
```
## insomnia-export[...] plik do testów backendu -> tymczasowo

## Dokumentacja: 
    Backend: 
        Jak uruchomić:
            ```cd /{FILE_PATH}/IO_Gen_Liczb_Los/backend && source .venv/bin/activate && uvicorn app.main:app --reload```

        Stack:	
            Python + FastAPI (server Uvicorn)

        Endpoints:
            Test: http://127.0.0.1:8000/helloworld -> “Hello, World!”
            BaseGenerator: http://127.0.0.1:8000/baserandom
            LcgGenerator: http://127.0.0.1:8000/lcg
            BbsGenerator: http://127.0.0.1:8000/bbs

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

    Port: :8000
    
