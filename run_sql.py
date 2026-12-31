
import sqlite3
import sys
from pathlib import Path

project = Path(__file__).parent

if len(sys.argv) != 2:
    print("Usage: python run_sql.py sql/query_file.sql")
    sys.exit(1)

sql_file = project / sys.argv[1]
database = project / "database" / "bookstore.db"

connection = sqlite3.connect(database)

try:
    query = sql_file.read_text(encoding="utf-8")
    cursor = connection.execute(query)

    columns = [description[0] for description in cursor.description]

    print(" | ".join(columns))
    print("-" * 70)

    for row in cursor.fetchall():
        print(" | ".join(str(value) for value in row))

finally:
    connection.close()
