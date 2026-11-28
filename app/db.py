from contextlib import contextmanager
from decimal import Decimal
import os
from pathlib import Path
from typing import Any

import pandas as pd
import psycopg


BASE_DIR = Path(__file__).resolve().parent.parent
QUERIES_DIR = BASE_DIR / "queries"
DB_DIR = BASE_DIR / "db"


def _get_secret(key: str) -> str | None:
    env_val = os.getenv(key)
    if env_val:
        return env_val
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


@contextmanager
def get_connection():
    with psycopg.connect(_get_conninfo()) as conn:
        yield conn


def ensure_database_initialized() -> bool:
    """Inicializa esquema, índices y datos demo si la base remota arranca vacía."""
    with psycopg.connect(_get_conninfo(), autocommit=True) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT to_regclass('public.usuarios')")
            existe = cur.fetchone()[0] is not None
            if existe:
                return False

            scripts = [
                DB_DIR / "schema.sql",
                DB_DIR / "indexes.sql",
                DB_DIR / "seeds" / "01_ipc_mensual.sql",
                DB_DIR / "seeds" / "02_datos_prueba.sql",
            ]
            for script in scripts:
                sql = script.read_text(encoding="utf-8")
                cur.execute(sql)
    return True


def _normalize_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    for col in df.columns:
        if df[col].dtype == "object":
            non_null = df[col].dropna()
            if not non_null.empty and isinstance(non_null.iloc[0], Decimal):
                df[col] = df[col].astype(float)
    return df


def run_query_file(filename: str, app_params: dict[str, Any] | None = None) -> pd.DataFrame:
    sql_path = QUERIES_DIR / filename
    sql = sql_path.read_text(encoding="utf-8")

    with get_connection() as conn:
        with conn.cursor() as cur:
            if app_params:
                for key, value in app_params.items():
                    if value is not None:
                        cur.execute("SELECT set_config(%s, %s, true)", (f"app.{key}", str(value)))
            cur.execute(sql)
            columns = [desc.name for desc in cur.description]
            rows = cur.fetchall()

    return _normalize_dataframe(pd.DataFrame(rows, columns=columns))


def fetch_df(sql: str, params: tuple[Any, ...] | None = None) -> pd.DataFrame:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params or ())
            columns = [desc.name for desc in cur.description]
            rows = cur.fetchall()
    return _normalize_dataframe(pd.DataFrame(rows, columns=columns))


def execute_write(sql: str, params: tuple[Any, ...]) -> None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
        conn.commit()
