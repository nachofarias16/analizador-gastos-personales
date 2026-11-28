from datetime import date
import json
import urllib.request

from app.db import clear_read_cache, get_connection


INDEC_IPC_URL = (
    "https://apis.datos.gob.ar/series/api/series/"
    "?ids=148.3_INIVELNAL_DICI_M_26&last=18&format=json"
)


def sync_ipc_desde_indec(timeout: int = 8) -> tuple[int, str]:
    """Descarga los últimos 18 meses del IPC Nivel General Nacional (INDEC) y actualiza ipc_mensual."""
    req = urllib.request.Request(INDEC_IPC_URL, headers={"User-Agent": "Platapp/2.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        return 0, f"No se pudo conectar con datos.gob.ar ({exc})"

    filas = payload.get("data", [])
    registros: list[tuple[date, float, str]] = []
    for item in filas:
        if not isinstance(item, list) or len(item) < 2 or item[1] is None:
            continue
        try:
            y, m, _ = str(item[0]).split("-")
            mes_dt = date(int(y), int(m), 1)
            indice_val = round(float(item[1]), 4)
            if indice_val > 0:
                registros.append((mes_dt, indice_val, "INDEC (datos.gob.ar)"))
        except Exception:
            continue

    if not registros:
        return 0, "La API oficial no devolvió datos válidos."

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM ipc_mensual WHERE fuente = 'INDEC (referencia)'")
            cur.executemany(
                """
                INSERT INTO ipc_mensual (mes, indice, fuente, actualizado_en)
                VALUES (%s, %s, %s, CURRENT_TIMESTAMP)
                ON CONFLICT (mes) DO UPDATE SET
                    indice = EXCLUDED.indice,
                    fuente = EXCLUDED.fuente,
                    actualizado_en = CURRENT_TIMESTAMP
                """,
                registros,
            )
        conn.commit()
    clear_read_cache()
    ultimo_mes = max(r[0] for r in registros).strftime("%m/%Y")
    return len(registros), f"Sincronizados {len(registros)} meses oficiales del INDEC (hasta {ultimo_mes})."
