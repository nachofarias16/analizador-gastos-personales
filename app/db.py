from contextlib import contextmanager
from decimal import Decimal
import os
from pathlib import Path
import threading
from typing import Any

import pandas as pd
import psycopg


BASE_DIR = Path(__file__).resolve().parent.parent
QUERIES_DIR = BASE_DIR / "queries"
DB_DIR = BASE_DIR / "db"

_conn_lock = threading.RLock()
_shared_conn: psycopg.Connection | None = None
_sql_cache: dict[str, str] = {}
_cache_clearers: list = []


def register_cache_clearer(fn) -> None:
    if fn not in _cache_clearers:
        _cache_clearers.append(fn)


def _secrets_file_exists() -> bool:
    candidates = [
        Path.home() / ".streamlit" / "secrets.toml",
        BASE_DIR / ".streamlit" / "secrets.toml",
    ]
    return any(p.is_file() for p in candidates)


def _get_secret(key: str) -> str | None:
    env_val = os.getenv(key)
    if env_val:
        return env_val
    if not _secrets_file_exists():
        return None
    try:
        import streamlit as st

        if key in st.secrets:
            val = st.secrets[key]
            return str(val) if val else None
    except Exception:
        pass
    return None


def _get_conninfo() -> str:
    database_url = _get_secret("DATABASE_URL")
    if database_url:
        return database_url

    host = _get_secret("POSTGRES_HOST") or "localhost"
    port = _get_secret("POSTGRES_PORT") or "5432"
    dbname = _get_secret("POSTGRES_DB") or "gastos_personales"
    user = _get_secret("POSTGRES_USER") or "postgres"
    password = _get_secret("POSTGRES_PASSWORD") or "postgres"
    return (
        f"host={host} port={port} dbname={dbname} user={user} "
        f"password={password} connect_timeout=10"
    )


def _reset_shared_connection() -> None:
    global _shared_conn
    if _shared_conn is not None:
        try:
            _shared_conn.close()
        except Exception:
            pass
        _shared_conn = None


def _acquire_shared_connection() -> psycopg.Connection:
    global _shared_conn
    if _shared_conn is None or _shared_conn.closed:
        _shared_conn = psycopg.connect(_get_conninfo())
    return _shared_conn


@contextmanager
def get_connection():
    with _conn_lock:
        conn = _acquire_shared_connection()
        try:
            yield conn
        except (psycopg.OperationalError, psycopg.InterfaceError):
            _reset_shared_connection()
            raise
        except Exception:
            try:
                if not conn.closed:
                    conn.rollback()
            except Exception:
                _reset_shared_connection()
            raise


def clear_read_cache() -> None:
    if _cache_clearers:
        for fn in _cache_clearers:
            try:
                fn()
            except Exception:
                pass
        return
    try:
        import streamlit as st

        st.cache_data.clear()
    except Exception:
        pass


def ensure_database_initialized() -> bool:
    """Inicializa esquema, índices y seeds en bases vacías y aplica migraciones idempotentes."""
    with psycopg.connect(_get_conninfo(), autocommit=True) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT to_regclass('public.usuarios')")
            existe = cur.fetchone()[0] is not None
            if not existe:
                scripts = [
                    DB_DIR / "schema.sql",
                    DB_DIR / "indexes.sql",
                    DB_DIR / "seeds" / "01_ipc_mensual.sql",
                    DB_DIR / "seeds" / "02_datos_prueba.sql",
                ]
                for script in scripts:
                    cur.execute(script.read_text(encoding="utf-8"))
                return True

            migrations_dir = DB_DIR / "migrations"
            if migrations_dir.is_dir():
                for mig in sorted(migrations_dir.glob("*.sql")):
                    cur.execute(mig.read_text(encoding="utf-8"))
    return False


def _normalize_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    for col in df.columns:
        if df[col].dtype == "object":
            non_null = df[col].dropna()
            if not non_null.empty and isinstance(non_null.iloc[0], Decimal):
                df[col] = df[col].astype(float)
    return df


def _run_with_retry(fn):
    for attempt in range(2):
        try:
            return fn()
        except (psycopg.OperationalError, psycopg.InterfaceError):
            if attempt == 1:
                raise
            _reset_shared_connection()


def run_query_file(filename: str, app_params: dict[str, Any] | None = None) -> pd.DataFrame:
    sql = _sql_cache.get(filename)
    if sql is None:
        sql = (QUERIES_DIR / filename).read_text(encoding="utf-8")
        _sql_cache[filename] = sql

    keys: list[str] = []
    vals: list[str] = []
    if app_params:
        for key, value in app_params.items():
            if value is not None:
                keys.append(f"app.{key}")
                vals.append(str(value))

    def _op():
        with get_connection() as conn:
            with conn.cursor() as cur:
                if keys:
                    cur.execute(
                        "SELECT set_config(k, v, true) FROM unnest(%s::text[], %s::text[]) AS t(k, v)",
                        (keys, vals),
                    )
                cur.execute(sql)
                columns = [desc.name for desc in cur.description]
                rows = cur.fetchall()
            conn.commit()
        return _normalize_dataframe(pd.DataFrame(rows, columns=columns))

    return _run_with_retry(_op)


def fetch_df(sql: str, params: tuple[Any, ...] | None = None) -> pd.DataFrame:
    def _op():
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params or ())
                columns = [desc.name for desc in cur.description]
                rows = cur.fetchall()
            conn.commit()
        return _normalize_dataframe(pd.DataFrame(rows, columns=columns))

    return _run_with_retry(_op)


def execute_write(sql: str, params: tuple[Any, ...]) -> None:
    def _op():
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
            conn.commit()

    _run_with_retry(_op)
    clear_read_cache()
