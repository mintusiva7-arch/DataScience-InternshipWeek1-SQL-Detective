
import sqlite3
from pathlib import Path

project_folder = Path(__file__).parent

database_folder = project_folder / "database"
sql_file = project_folder / "sql" / "01_create_tables.sql"
database_file = database_folder / "bookstore.db"

database_folder.mkdir(exist_ok=True)

connection = sqlite3.connect(database_file)

try:
    with open(sql_file, "r", encoding="utf-8") as file:
        sql_script = file.read()

    connection.executescript(sql_script)

    print("Database created successfully!")

    tables = connection.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    ).fetchall()

    print("\nTables created:")

    for table in tables:
        print("-", table[0])

    print("\nRecord counts:")

    for table in ["customers", "books", "orders", "order_items"]:
        count = connection.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]

        print(f"{table}: {count}")

finally:
    connection.close()
