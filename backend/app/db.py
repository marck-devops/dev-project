"""PostgreSQL connection pool."""
import os

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

pool: ConnectionPool | None = None


def init_pool():
    global pool
    conninfo = (
        f"host={os.environ.get('DB_HOST', 'db')} "
        f"port={os.environ.get('DB_PORT', '5432')} "
        f"dbname={os.environ['DB_NAME']} "
        f"user={os.environ['DB_USER']} "
        f"password={os.environ['DB_PASSWORD']}"
    )
    pool = ConnectionPool(
        conninfo,
        min_size=1,
        max_size=10,
        kwargs={"row_factory": dict_row},
        open=True,
    )


def connection():
    """Use as `with db.connection() as conn:` — commits on success, rolls back on error."""
    return pool.connection()
