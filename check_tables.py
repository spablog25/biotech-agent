import sqlite3
from pathlib import Path

db_path = Path("data/sqlite/biotech_agent.db")
print(f"Using DB at: {db_path.resolve()}")

con = sqlite3.connect(db_path)
rows = con.execute(
    "SELECT name FROM sqlite_master WHERE type='table'"
).fetchall()
print("Tables:")
for name, in rows:
    print(" -", name)
con.close()