import os
import sqlite3
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()

def connect(path):
    if DATABASE_URL:
        import psycopg
        return PostgresConnection(psycopg.connect(
            DATABASE_URL,
            connect_timeout=15
        ))
    return sqlite3.connect(path)

def backend():
    return "PostgreSQL" if DATABASE_URL else "SQLite"


class PostgresConnection:
    def __init__(self, connection):
        self.connection = connection

    def execute(self, sql, params=()):
        sql = sql.strip()

        if sql.upper() == "BEGIN IMMEDIATE":
            return self.connection.execute(
                "SELECT pg_advisory_xact_lock(8132026)"
            )

        if sql.startswith("INSERT OR REPLACE INTO otp"):
            sql = (
                "INSERT INTO otp VALUES(?,?,?,?,?,?) "
                "ON CONFLICT(email) DO UPDATE SET "
                "digest=EXCLUDED.digest, salt=EXCLUDED.salt, "
                "expires=EXCLUDED.expires, "
                "attempts=EXCLUDED.attempts, sent=EXCLUDED.sent"
            )

        elif sql.startswith("INSERT OR REPLACE INTO profiles"):
            sql = (
                "INSERT INTO profiles VALUES(?,?) "
                "ON CONFLICT(email) DO UPDATE SET data=EXCLUDED.data"
            )

        elif sql.startswith("INSERT OR REPLACE INTO user_holdings"):
            sql = (
                "INSERT INTO user_holdings VALUES(?,?,?,?) "
                "ON CONFLICT(owner,symbol) DO UPDATE SET "
                "quantity=EXCLUDED.quantity, cost=EXCLUDED.cost"
            )

        return self.connection.execute(
            sql.replace("?", "%s"), params
        )

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc_type:
            self.connection.rollback()
        else:
            self.connection.commit()
        return False

    def close(self):
        self.connection.close()
