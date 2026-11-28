from contextlib import contextmanager
from decimal import Decimal
import os
from pathlib import Path
from typing import Any

import pandas as pd
import psycopg


BASE_DIR = Path(__file__).resolve().parent.parent
QUERIES_DIR = BASE_DIR / "queries"


def _get_conninfo() -> str:
    host = os.getenv("POSTGRES_HOST", "localhost")
    port = os.getenv("POSTGRES_PORT", "5432")
    dbname = os.getenv("POSTGRES_DB", "gastos_personales")
    user = os.getenv("POSTGRES_USER", "postgres")
    password = os.getenv("POSTGRES_PASSWORD", "postgres")
    return f"host={host} port={port} dbname={dbname} user={user} password={password}"


@contextmanager
def get_connection():
    with psycopg.connect(_get_conninfo()) as conn:
        yield conn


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
