"""Rebuild the database from data/: uv run -m backend.reset."""

from backend import db

if __name__ == "__main__":
    db.reset()
    print("The database is reset: every claim is waiting.")
