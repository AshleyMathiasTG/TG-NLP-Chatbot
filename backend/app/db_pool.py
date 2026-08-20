"""
Database connection pool for PostgreSQL.
"""
import logging
from contextlib import contextmanager
from typing import Any, Optional, Tuple

import psycopg2
from psycopg2 import pool
from psycopg2.extras import RealDictCursor

from app.config import db_config

logger = logging.getLogger(__name__)


class DatabasePool:
    """Singleton PostgreSQL connection pool."""

    _instance = None
    _pool: Optional[pool.ThreadedConnectionPool] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def initialize_pool(self, pool_size: int = 5):
        if self._pool is None:
            try:
                cfg = db_config.get_connection_config()
                self._pool = pool.ThreadedConnectionPool(
                    minconn=1,
                    maxconn=pool_size,
                    host=cfg["host"],
                    port=cfg["port"],
                    user=cfg["user"],
                    password=cfg["password"],
                    dbname=cfg["database"],
                    connect_timeout=10,
                )
                logger.info("PostgreSQL pool initialized (max %s connections)", pool_size)
            except Exception as e:
                logger.error("Failed to initialize PostgreSQL pool: %s", e)
                self._pool = None

    def get_connection(self):
        if self._pool is None:
            self.initialize_pool()
        if self._pool is None:
            raise RuntimeError("Database pool is not available")
        return self._pool.getconn()

    def put_connection(self, connection):
        if self._pool and connection:
            self._pool.putconn(connection)


db_pool = DatabasePool()


def get_db_connection():
    return db_pool.get_connection()


@contextmanager
def db_cursor(dict_cursor: bool = False):
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        factory = RealDictCursor if dict_cursor else None
        cursor = connection.cursor(cursor_factory=factory)
        yield cursor
        connection.commit()
    except Exception:
        if connection:
            connection.rollback()
        raise
    finally:
        if cursor:
            try:
                cursor.close()
            except Exception as e:
                logger.warning("Error closing cursor: %s", e)
        if connection:
            db_pool.put_connection(connection)


def safe_execute_query(sql: str, params: Optional[tuple] = None) -> Tuple[list, list, str]:
    """
    Execute a read query.

    Returns:
        (rows, columns, error_message)
    """
    try:
        with db_cursor() as cursor:
            if params:
                cursor.execute(sql, params)
            else:
                cursor.execute(sql)
            rows = cursor.fetchall()
            columns = [desc[0] for desc in cursor.description] if cursor.description else []
            return rows, columns, ""
    except Exception as e:
        logger.error("Database error executing query: %s", e)
        return [], [], str(e)


def safe_execute_schema_query(sql: str, params: Optional[tuple] = None) -> Tuple[list, str]:
    """Execute a schema introspection query."""
    try:
        with db_cursor() as cursor:
            if params:
                cursor.execute(sql, params)
            else:
                cursor.execute(sql)
            return cursor.fetchall(), ""
    except Exception as e:
        logger.error("Database error executing schema query: %s", e)
        return [], str(e)
