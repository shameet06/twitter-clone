from pathlib import Path
import sqlite3
from contextlib import closing

def initialize_database(database_path="passwords.db"):
    database = Path(database_path)
    new = not database.exists()

    with closing(sqlite3.connect(database)) as db:
        if new:
            schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
            db.executescript(schema)

        db.execute("""
            CREATE TABLE IF NOT EXISTS replies (
                id INTEGER PRIMARY KEY,
                message_id INTEGER NOT NULL REFERENCES messages(id),
                sender_id INTEGER NOT NULL REFERENCES users(id),
                reply TEXT NOT NULL
            )
        """)

        db.commit()

if __name__ == "__main__":
    initialize_database()