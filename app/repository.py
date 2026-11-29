from datetime import date
from decimal import Decimal, InvalidOperation
import pandas as pd
import streamlit as st

from app import auth
from app.db import (
    clear_read_cache,
    execute_write,
    fetch_df,
    get_connection,
    register_cache_clearer,
    run_query_file,
)


@st.cache_data(ttl=600, show_spinner=False)
def get_usuarios_demo() -> pd.DataFrame:
    return fetch_df(
        """
        SELECT id, nombre, email, auth_provider, es_demo, moneda_base, horas_semanales, hormiga_pct_tope
        FROM usuarios
        WHERE es_demo = TRUE
        ORDER BY id
        """
    )


@st.cache_data(ttl=120, show_spinner=False)
def get_usuario_por_id(usuario_id: int) -> dict | None:
    df = fetch_df(
        """
        SELECT id, nombre, email, auth_provider, es_demo, moneda_base, horas_semanales, hormiga_pct_tope
        FROM usuarios
        WHERE id = %s
        """,
        (usuario_id,),
    )
    if df.empty:
        return None
    return df.iloc[0].to_dict()


def get_usuario_por_email(email: str) -> dict | None:
    df = fetch_df(
        """
        SELECT id, nombre, email, auth_provider, es_demo, horas_semanales, hormiga_pct_tope
        FROM usuarios
        WHERE LOWER(email) = LOWER(%s)
        """,
        (email.strip(),),
    )
    if df.empty:
        return None
    return df.iloc[0].to_dict()


def authenticate_usuario(email: str, password: str) -> dict | None:
    df = fetch_df(
        """
        SELECT id, nombre, email, password_hash, auth_provider, es_demo, horas_semanales, hormiga_pct_tope
        FROM usuarios
        WHERE LOWER(email) = LOWER(%s) AND es_demo = FALSE
        """,
        (email.strip(),),
    )
    if df.empty:
        return None
    row = df.iloc[0].to_dict()
    if not auth.verify_password(password, row.get("password_hash")):
        return None
    row.pop("password_hash", None)
    return row


def update_password_usuario(usuario_id: int, password_actual: str, password_nueva: str) -> tuple[bool, str]:
    df = fetch_df("SELECT password_hash FROM usuarios WHERE id = %s AND es_demo = FALSE", (usuario_id,))
    if df.empty:
        return False, "No se encontró la cuenta."
    if not auth.verify_password(password_actual, df.iloc[0]["password_hash"]):
        return False, "La contraseña actual es incorrecta."
    nuevo_hash = auth.hash_password(password_nueva)
    execute_write("UPDATE usuarios SET password_hash = %s WHERE id = %s", (nuevo_hash, usuario_id))
    return True, "Contraseña actualizada."


def create_usuario_con_onboarding(
    nombre: str,
    email: str | None,
    sueldo_mensual: float,
    horas_semanales: float,
    hormiga_pct_tope: float,
    fijos_iniciales: list[dict] | None = None,
    password: str | None = None,
    auth_provider: str = "local",
) -> int:
    horas_mensuales = round(horas_semanales * 4.33, 2)
    email_limpio = email.strip().lower() if email and email.strip() else None
    pw_hash = auth.hash_password(password) if password else None
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO usuarios
                    (nombre, email, password_hash, auth_provider, es_demo, moneda_base, horas_semanales, hormiga_pct_tope)
                VALUES (%s, %s, %s, %s, FALSE, 'ARS', %s, %s)
                RETURNING id
                """,
                (nombre.strip(), email_limpio, pw_hash, auth_provider, horas_semanales, hormiga_pct_tope),
            )
            nuevo_id = int(cur.fetchone()[0])
            if sueldo_mensual > 0:
                cur.execute(
                    """
                    INSERT INTO ingresos (usuario_id, monto, fecha, horas_trabajadas, descripcion)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (
                        nuevo_id,
                        sueldo_mensual,
                        date.today().replace(day=1),
                        min(horas_mensuales, 744.0),
                        "Ingreso mensual inicial",
                    ),
                )

            if fijos_iniciales:
                cur.execute("SELECT id FROM medios_pago WHERE activo = TRUE ORDER BY id LIMIT 1")
                mp_default_row = cur.fetchone()
                mp_default_id = int(mp_default_row[0]) if mp_default_row else 1

                for item in fijos_iniciales:
                    cat_nombre = str(item["categoria"]).strip()
                    cur.execute("SELECT id FROM categorias WHERE LOWER(nombre) = LOWER(%s)", (cat_nombre,))
                    cat_row = cur.fetchone()
                    if cat_row:
                        cat_id = int(cat_row[0])
                    else:
                        cur.execute(
                            """
                            INSERT INTO categorias (nombre, tipo, prescindible, activa)
                            VALUES (%s, 'fijo', %s, TRUE)
                            RETURNING id
                            """,
                            (cat_nombre, bool(item.get("prescindible", False))),
                        )
                        cat_id = int(cur.fetchone()[0])

                    cur.execute(
                        """
                        INSERT INTO gastos_fijos_recurrentes
                            (usuario_id, categoria_id, medio_pago_id, nombre, monto_estimado, dia_vencimiento)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        ON CONFLICT (usuario_id, nombre) DO UPDATE SET
                            monto_estimado = EXCLUDED.monto_estimado,
                            dia_vencimiento = EXCLUDED.dia_vencimiento,
                            activo = TRUE
                        """,
                        (
                            nuevo_id,
                            cat_id,
                            int(item.get("medio_pago_id") or mp_default_id),
                            str(item["nombre"]).strip(),
                            float(item["monto"]),
                            int(item.get("dia_vencimiento", 10)),
                        ),
                    )
        conn.commit()
    clear_read_cache()
    return nuevo_id


@st.cache_data(ttl=120, show_spinner=False)
def get_fijos_recurrentes_mes(usuario_id: int, mes_analisis: date | None = None) -> pd.DataFrame:
    return run_query_file(
        "10_fijos_recurrentes_estimados.sql",
        {"usuario_id": usuario_id, "mes_analisis": mes_analisis},
    )


def insert_fijo_recurrente(
    usuario_id: int,
    categoria_id: int,
    medio_pago_id: int,
    nombre: str,
    monto_estimado: float,
    dia_vencimiento: int = 10,
) -> None:
    execute_write(
        """
        INSERT INTO gastos_fijos_recurrentes
            (usuario_id, categoria_id, medio_pago_id, nombre, monto_estimado, dia_vencimiento)
        VALUES (%s, %s, %s, %s, %s, %s)
        ON CONFLICT (usuario_id, nombre) DO UPDATE SET
            categoria_id = EXCLUDED.categoria_id,
            medio_pago_id = EXCLUDED.medio_pago_id,
            monto_estimado = EXCLUDED.monto_estimado,
            dia_vencimiento = EXCLUDED.dia_vencimiento,
            activo = TRUE
        """,
        (usuario_id, categoria_id, medio_pago_id, nombre.strip(), monto_estimado, dia_vencimiento),
    )


def toggle_fijo_recurrente(recurrente_id: int, activo: bool) -> None:
    execute_write(
        "UPDATE gastos_fijos_recurrentes SET activo = %s WHERE id = %s",
        (activo, recurrente_id),
    )


def update_fijo_recurrente(
    recurrente_id: int,
    nombre: str,
    categoria_id: int,
    medio_pago_id: int,
    monto_estimado: float,
    dia_vencimiento: int,
) -> None:
    execute_write(
        """
        UPDATE gastos_fijos_recurrentes
        SET nombre = %s,
            categoria_id = %s,
            medio_pago_id = %s,
            monto_estimado = %s,
            dia_vencimiento = %s
        WHERE id = %s
        """,
        (nombre.strip(), categoria_id, medio_pago_id, monto_estimado, dia_vencimiento, recurrente_id),
    )


@st.cache_data(ttl=120, show_spinner=False)
def get_todos_fijos_recurrentes(usuario_id: int) -> pd.DataFrame:
    return fetch_df(
        """
        SELECT
            gfr.id,
            gfr.nombre,
            gfr.categoria_id,
            c.nombre AS categoria,
            gfr.medio_pago_id,
            mp.nombre AS medio_pago,
            gfr.monto_estimado,
            gfr.dia_vencimiento,
            gfr.activo
        FROM gastos_fijos_recurrentes gfr
        JOIN categorias c ON c.id = gfr.categoria_id
        JOIN medios_pago mp ON mp.id = gfr.medio_pago_id
        WHERE gfr.usuario_id = %s
        ORDER BY gfr.activo DESC, gfr.dia_vencimiento ASC, gfr.nombre ASC
        """,
        (usuario_id,),
    )


@st.cache_data(ttl=120, show_spinner=False)
def get_historial_movimientos(usuario_id: int, limite: int = 100) -> pd.DataFrame:
    return fetch_df(
        """
        SELECT * FROM (
            SELECT
                g.fecha,
                'gasto' AS tipo_mov,
                c.nombre AS rubro,
                mp.nombre AS medio,
                COALESCE(g.descripcion, '') AS detalle,
                g.monto
            FROM gastos g
            JOIN categorias c ON c.id = g.categoria_id
            JOIN medios_pago mp ON mp.id = g.medio_pago_id
            WHERE g.usuario_id = %s
            UNION ALL
            SELECT
                i.fecha,
                'ingreso' AS tipo_mov,
                'Ingreso' AS rubro,
                ROUND(i.horas_trabajadas, 0)::TEXT || ' h trabajadas' AS medio,
                COALESCE(i.descripcion, 'Ingreso') AS detalle,
                i.monto
            FROM ingresos i
            WHERE i.usuario_id = %s
        ) movs
        ORDER BY fecha DESC
        LIMIT %s
        """,
        (usuario_id, usuario_id, limite),
    )


def update_preferencias_usuario(usuario_id: int, horas_semanales: float, hormiga_pct_tope: float) -> None:
    execute_write(
        """
        UPDATE usuarios
        SET horas_semanales = %s, hormiga_pct_tope = %s
        WHERE id = %s
        """,
        (horas_semanales, hormiga_pct_tope, usuario_id),
    )


@st.cache_data(ttl=120, show_spinner=False)
def get_ultimo_ingreso_mensual(usuario_id: int) -> float:
    df = fetch_df(
        """
        SELECT SUM(monto) AS ingreso_mes
        FROM ingresos
        WHERE usuario_id = %s
        GROUP BY DATE_TRUNC('month', fecha)::DATE
        ORDER BY DATE_TRUNC('month', fecha)::DATE DESC
        LIMIT 1
        """,
        (usuario_id,),
    )
    if df.empty or pd.isna(df.loc[0, "ingreso_mes"]):
        return 0.0
    return float(df.loc[0, "ingreso_mes"])


@st.cache_data(ttl=600, show_spinner=False)
def get_categorias(solo_activas: bool = False) -> pd.DataFrame:
    where = "WHERE activa = TRUE" if solo_activas else ""
    return fetch_df(
        f"SELECT id, nombre, tipo, prescindible, activa FROM categorias {where} ORDER BY activa DESC, nombre"
    )


@st.cache_data(ttl=600, show_spinner=False)
def get_medios_pago(solo_activos: bool = True) -> pd.DataFrame:
    where = "WHERE activo = TRUE" if solo_activos else ""
    return fetch_df(
        f"SELECT id, nombre, tipo, activo FROM medios_pago {where} ORDER BY nombre"
    )


@st.cache_data(ttl=600, show_spinner=False)
def get_ipc_mensual() -> pd.DataFrame:
    return fetch_df(
        """
        SELECT
            mes,
            indice,
            ROUND(((indice / LAG(indice) OVER (ORDER BY mes)) - 1) * 100, 2) AS variacion_mensual_pct,
            fuente
        FROM ipc_mensual
        ORDER BY mes DESC
        """
    )


@st.cache_data(ttl=120, show_spinner=False)
def get_rango_fechas_usuario(usuario_id: int) -> tuple[date, date]:
    df = fetch_df(
        "SELECT MIN(fecha) AS min_f, MAX(fecha) AS max_f FROM gastos WHERE usuario_id = %s",
        (usuario_id,),
    )
    if df.empty or pd.isna(df.loc[0, "min_f"]):
        hoy = date.today()
        return date(hoy.year, 1, 1), hoy
    return df.loc[0, "min_f"], df.loc[0, "max_f"]


@st.cache_data(ttl=120, show_spinner=False)
def get_meses_disponibles(usuario_id: int) -> list[date]:
    df = fetch_df(
        """
        SELECT DISTINCT DATE_TRUNC('month', fecha)::DATE AS mes
        FROM gastos
        WHERE usuario_id = %s
        ORDER BY mes DESC
        """,
        (usuario_id,),
    )
    return list(df["mes"])


@st.cache_data(ttl=120, show_spinner=False)
def get_gasto_real_vs_nominal(usuario_id: int, fecha_desde: date, fecha_hasta: date) -> pd.DataFrame:
    return run_query_file(
        "01_gasto_real_vs_nominal.sql",
        {"usuario_id": usuario_id, "fecha_desde": fecha_desde, "fecha_hasta": fecha_hasta},
    )


@st.cache_data(ttl=120, show_spinner=False)
def get_costo_horas_trabajo(usuario_id: int, fecha_desde: date, fecha_hasta: date) -> pd.DataFrame:
    return run_query_file(
        "02_costo_horas_trabajo.sql",
        {"usuario_id": usuario_id, "fecha_desde": fecha_desde, "fecha_hasta": fecha_hasta},
    )


@st.cache_data(ttl=120, show_spinner=False)
def get_gasto_hormiga(
    usuario_id: int,
    fecha_desde: date,
    fecha_hasta: date,
    pct_ingreso: float = 0.02,
    min_freq: int = 4,
) -> pd.DataFrame:
    return run_query_file(
        "03_gasto_hormiga.sql",
        {
            "usuario_id": usuario_id,
            "fecha_desde": fecha_desde,
            "fecha_hasta": fecha_hasta,
            "hormiga_pct_ingreso": pct_ingreso,
            "hormiga_min_freq": min_freq,
        },
    )


@st.cache_data(ttl=120, show_spinner=False)
def get_estacionalidad(usuario_id: int, fecha_desde: date, fecha_hasta: date) -> pd.DataFrame:
    return run_query_file(
        "04_dia_semana_y_momento_mes.sql",
        {"usuario_id": usuario_id, "fecha_desde": fecha_desde, "fecha_hasta": fecha_hasta},
    )


@st.cache_data(ttl=120, show_spinner=False)
def get_rachas(usuario_id: int, fecha_desde: date, fecha_hasta: date) -> pd.DataFrame:
    return run_query_file(
        "05_racha_sin_prescindibles.sql",
        {"usuario_id": usuario_id, "fecha_desde": fecha_desde, "fecha_hasta": fecha_hasta},
    )


@st.cache_data(ttl=120, show_spinner=False)
def get_fijos_vs_variables(usuario_id: int, fecha_desde: date, fecha_hasta: date) -> pd.DataFrame:
    return run_query_file(
        "06_fijos_vs_variables.sql",
        {"usuario_id": usuario_id, "fecha_desde": fecha_desde, "fecha_hasta": fecha_hasta},
    )


@st.cache_data(ttl=120, show_spinner=False)
def get_proyeccion_fin_de_mes(usuario_id: int, mes_analisis: date | None = None) -> pd.DataFrame:
    return run_query_file(
        "07_proyeccion_fin_de_mes.sql",
        {"usuario_id": usuario_id, "mes_analisis": mes_analisis},
    )


@st.cache_data(ttl=120, show_spinner=False)
def get_gastos_anomalos(
    usuario_id: int,
    fecha_desde: date,
    fecha_hasta: date,
    umbral_z: float = 2.0,
) -> pd.DataFrame:
    return run_query_file(
        "08_gastos_anomalos.sql",
        {
            "usuario_id": usuario_id,
            "fecha_desde": fecha_desde,
            "fecha_hasta": fecha_hasta,
            "umbral_zscore": umbral_z,
        },
    )


@st.cache_data(ttl=120, show_spinner=False)
def get_alertas_presupuesto(usuario_id: int, mes: date) -> pd.DataFrame:
    return run_query_file(
        "09_alertas_presupuesto.sql",
        {"usuario_id": usuario_id, "mes_presupuesto": mes},
    )


def insert_gasto(
    usuario_id: int,
    categoria_id: int,
    medio_pago_id: int,
    monto: float,
    fecha: date,
    descripcion: str | None,
    es_innecesario: bool = False,
) -> int:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO gastos (usuario_id, categoria_id, medio_pago_id, monto, fecha, descripcion, es_innecesario)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                RETURNING id
                """,
                (usuario_id, categoria_id, medio_pago_id, monto, fecha, descripcion or None, bool(es_innecesario)),
            )
            gasto_id = int(cur.fetchone()[0])
        conn.commit()
    clear_read_cache()
    return gasto_id


def marcar_gasto_innecesario(gasto_id: int, es_innecesario: bool) -> None:
    execute_write(
        "UPDATE gastos SET es_innecesario = %s WHERE id = %s",
        (bool(es_innecesario), int(gasto_id)),
    )


def count_innecesarios_ventana_3d(usuario_id: int, fecha_ref: date) -> int:
    df = fetch_df(
        """
        SELECT COUNT(*)::INT AS total
        FROM gastos
        WHERE usuario_id = %s
          AND es_innecesario = TRUE
          AND fecha BETWEEN (%s::DATE - INTERVAL '2 days') AND %s::DATE
        """,
        (int(usuario_id), fecha_ref, fecha_ref),
    )
    if df.empty:
        return 0
    return int(df.iloc[0]["total"])


def insert_ingreso(
    usuario_id: int,
    monto: float,
    fecha: date,
    horas_trabajadas: float,
    descripcion: str | None,
) -> None:
    execute_write(
        """
        INSERT INTO ingresos (usuario_id, monto, fecha, horas_trabajadas, descripcion)
        VALUES (%s, %s, %s, %s, %s)
        """,
        (usuario_id, monto, fecha, horas_trabajadas, descripcion or None),
    )


def create_categoria(nombre: str, tipo: str, prescindible: bool) -> None:
    execute_write(
        """
        INSERT INTO categorias (nombre, tipo, prescindible)
        VALUES (%s, %s, %s)
        """,
        (nombre.strip(), tipo, prescindible),
    )
    get_categorias.clear()


def toggle_categoria(categoria_id: int, activa: bool) -> None:
    execute_write(
        "UPDATE categorias SET activa = %s WHERE id = %s",
        (activa, categoria_id),
    )
    get_categorias.clear()


def upsert_ipc(mes: date, indice: float, fuente: str = "INDEC") -> None:
    primer_dia = date(mes.year, mes.month, 1)
    execute_write(
        """
        INSERT INTO ipc_mensual (mes, indice, fuente)
        VALUES (%s, %s, %s)
        ON CONFLICT (mes) DO UPDATE SET
            indice = EXCLUDED.indice,
            fuente = EXCLUDED.fuente,
            actualizado_en = CURRENT_TIMESTAMP
        """,
        (primer_dia, indice, fuente.strip() or "INDEC"),
    )
    get_ipc_mensual.clear()


def upsert_presupuesto(usuario_id: int, categoria_id: int, mes: date, monto_tope: float) -> None:
    primer_dia = date(mes.year, mes.month, 1)
    execute_write(
        """
        INSERT INTO presupuestos (usuario_id, categoria_id, mes, monto_tope)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (usuario_id, categoria_id, mes) DO UPDATE SET
            monto_tope = EXCLUDED.monto_tope
        """,
        (usuario_id, categoria_id, primer_dia, monto_tope),
    )


def importar_gastos_csv(usuario_id: int, df_csv: pd.DataFrame) -> tuple[int, list[str]]:
    columnas_requeridas = {"fecha", "categoria", "medio_pago", "monto"}
    faltantes = columnas_requeridas - set(df_csv.columns.str.strip().str.lower())
    if faltantes:
        return 0, [f"Faltan columnas obligatorias: {', '.join(sorted(faltantes))}"]

    df_norm = df_csv.copy()
    df_norm.columns = df_norm.columns.str.strip().str.lower()

    cats_df = get_categorias(solo_activas=True)
    mps_df = get_medios_pago(solo_activos=True)
    cat_map = {str(r["nombre"]).strip().lower(): int(r["id"]) for _, r in cats_df.iterrows()}
    mp_map = {str(r["nombre"]).strip().lower(): int(r["id"]) for _, r in mps_df.iterrows()}

    filas_validas: list[tuple] = []
    errores: list[str] = []

    for idx, row in df_norm.iterrows():
        nro_fila = idx + 2
        try:
            fecha_val = pd.to_datetime(row["fecha"]).date()
        except Exception:
            errores.append(f"Fila {nro_fila}: fecha inválida ({row['fecha']}).")
            continue

        cat_key = str(row["categoria"]).strip().lower()
        if cat_key not in cat_map:
            errores.append(f"Fila {nro_fila}: categoría inexistente o inactiva ('{row['categoria']}').")
            continue

        mp_key = str(row["medio_pago"]).strip().lower()
        if mp_key not in mp_map:
            errores.append(f"Fila {nro_fila}: medio de pago inexistente o inactivo ('{row['medio_pago']}').")
            continue

        try:
            monto_val = Decimal(str(row["monto"]).strip().replace(",", "."))
            if monto_val <= 0:
                raise InvalidOperation()
        except InvalidOperation:
            errores.append(f"Fila {nro_fila}: monto debe ser un número positivo ({row['monto']}).")
            continue

        desc_val = None
        if "descripcion" in df_norm.columns and pd.notna(row["descripcion"]):
            desc_val = str(row["descripcion"]).strip() or None

        filas_validas.append(
            (usuario_id, cat_map[cat_key], mp_map[mp_key], monto_val, fecha_val, desc_val)
        )

    if filas_validas:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.executemany(
                    """
                    INSERT INTO gastos (usuario_id, categoria_id, medio_pago_id, monto, fecha, descripcion)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    filas_validas,
                )
            conn.commit()
        clear_read_cache()

    return len(filas_validas), errores


def _clear_user_read_caches() -> None:
    for fn in (
        get_usuario_por_id,
        get_fijos_recurrentes_mes,
        get_todos_fijos_recurrentes,
        get_historial_movimientos,
        get_ultimo_ingreso_mensual,
        get_rango_fechas_usuario,
        get_meses_disponibles,
        get_gasto_real_vs_nominal,
        get_costo_horas_trabajo,
        get_gasto_hormiga,
        get_estacionalidad,
        get_rachas,
        get_fijos_vs_variables,
        get_proyeccion_fin_de_mes,
        get_gastos_anomalos,
        get_alertas_presupuesto,
    ):
        fn.clear()


register_cache_clearer(_clear_user_read_caches)
