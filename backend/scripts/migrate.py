import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import get_database_url
from app.db.migrations import get_applied_migrations, run_migrations


def main() -> None:
    newly_applied = run_migrations()
    all_applied = get_applied_migrations()
    print(f"Baza danych: {get_database_url()}")
    if newly_applied:
        print(f"Zastosowane migracje: {', '.join(newly_applied)}")
    else:
        print("Schemat bazy danych jest juz aktualny.")
    print(f"Wszystkie migracje ({len(all_applied)}): {', '.join(all_applied)}")


if __name__ == "__main__":
    main()
