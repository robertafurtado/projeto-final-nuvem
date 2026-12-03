"""Acesso ao PostgreSQL. Nao existe fallback para SQLite."""

import os


def connect():
    import psycopg
    from psycopg.rows import dict_row

    sslmode = os.environ.get("DB_SSLMODE", "verify-full")
    config = {
        "host": os.environ["DB_HOST"],
        "port": 5432,
        "dbname": os.environ["DB_NAME"],
        "user": os.environ["DB_USER"],
        "password": os.environ["DB_PASSWORD"],
        "sslmode": sslmode,
        "connect_timeout": 5,
        "row_factory": dict_row,
    }
    if sslmode == "verify-full":
        config["sslrootcert"] = "/app/certs/rds-ca.pem"
    return psycopg.connect(**config)


def initialize():
    with connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                title VARCHAR(120) NOT NULL,
                done BOOLEAN NOT NULL DEFAULT FALSE,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)


def ping():
    with connect() as conn:
        conn.execute("SELECT 1").fetchone()


def list_tasks():
    with connect() as conn:
        return conn.execute(
            "SELECT id, title, done FROM tasks ORDER BY id DESC"
        ).fetchall()


def create_task(title):
    with connect() as conn:
        return conn.execute(
            "INSERT INTO tasks (title) VALUES (%s) RETURNING id, title, done",
            (title,),
        ).fetchone()


def update_task(task_id, done):
    with connect() as conn:
        return conn.execute(
            "UPDATE tasks SET done = %s WHERE id = %s RETURNING id, title, done",
            (done, task_id),
        ).fetchone()


def delete_task(task_id):
    with connect() as conn:
        return conn.execute(
            "DELETE FROM tasks WHERE id = %s RETURNING id", (task_id,)
        ).fetchone()
