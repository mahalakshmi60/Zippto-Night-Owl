
from pathlib import Path
import duckdb

# Project directory
BASE_DIR = Path(__file__).resolve().parent.parent

# SQL file location
SQL_FILE = BASE_DIR / "sql" / "12_business_questions.sql"

# Connect to DuckDB
connection = duckdb.connect()

# Read SQL queries
sql_content = SQL_FILE.read_text()

# Execute each SQL statement separately
statements = sql_content.split(";")

query_number = 0

print("\n========== ZIPPTO SQL VALIDATION ==========\n")

for statement in statements:

    statement = statement.strip()

    if not statement:
        continue

    result = connection.execute(statement)

    # Display results for SELECT queries
    if result.description is not None:
        query_number += 1

        print(f"\n========== SQL RESULT {query_number} ==========")

        print(result.fetchdf().to_string(index=False))

print("\n========== SQL EXECUTION COMPLETE ==========")

connection.close()
