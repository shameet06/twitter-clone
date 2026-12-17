from pathlib import Path
import sqlite3
from contextlib import closing
from pwdlib import PasswordHash

passwords = PasswordHash.recommended()


def initialize_database(database_path="social.db"):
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

        rows = db.execute("""
            SELECT id, password FROM users
            WHERE password NOT LIKE '$argon2%'
        """).fetchall()

        for user_id, password in rows:
            db.execute("UPDATE users SET password = ? WHERE id = ?",
                       [passwords.hash(password), user_id])

        db.commit()


if __name__ == "__main__":
    initialize_database()