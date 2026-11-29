from datetime import date
import json
import threading
import time
import urllib.request

from app.db import clear_read_cache, get_connection


INDEC_IPC_URL = (
    "https://apis.datos.gob.ar/series/api/series/"
    "?ids=148.3_INIVELNAL_DICI_M_26&last=18&format=json"
)

_sync_lock = threading.Lock()
_last_sync_ts: float = 0.0
_sync_running: bool = False


def sync_ipc_desde_indec(timeout: int = 8, clear_cache: bool = True) -> tuple[int, str]:
    """Descarga los últimos 18 meses del IPC Nivel General Nacional (INDEC) y actualiza ipc_mensual."""
    req = urllib.request.Request(INDEC_IPC_URL, headers={"User-Agent": "Platapp/3.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        return 0, f"No se pudo conectar con datos.gob.ar ({exc})"

    filas = payload.get("data", [])
    meses: list[date] = []
    indices: list[float] = []
    fuentes: list[str] = []
    for item in filas:
        if not isinstance(item, list) or len(item) < 2 or item[1] is None:
            continue
        try:
            y, m, _ = str(item[0]).split("-")
            mes_dt = date(int(y), int(m), 1)
            indice_val = round(float(item[1]), 4)
            if indice_val > 0:
                meses.append(mes_dt)
                indices.append(indice_val)
                fuentes.append("INDEC (datos.gob.ar)")
        except Exception:
            continue

    if not meses:
        return 0, "La API oficial no devolvió datos válidos."

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM ipc_mensual WHERE fuente = 'INDEC (referencia)'")
            cur.execute(
                """
                INSERT INTO ipc_mensual (mes, indice, fuente, actualizado_en)
                SELECT m, i, f, CURRENT_TIMESTAMP
                FROM unnest(%s::date[], %s::numeric[], %s::text[]) AS t(m, i, f)
                ON CONFLICT (mes) DO UPDATE SET
                    indice = EXCLUDED.indice,
                    fuente = EXCLUDED.fuente,
                    actualizado_en = CURRENT_TIMESTAMP
                """,
                (meses, indices, fuentes),
            )
        conn.commit()
    if clear_cache:
        clear_read_cache()
    ultimo_mes = max(meses).strftime("%m/%Y")
    return len(meses), f"Sincronizados {len(meses)} meses oficiales del INDEC (hasta {ultimo_mes})."


def start_background_ipc_sync(interval_sec: int = 86400) -> bool:
    """Lanza la sincronización del IPC en un hilo en segundo plano sin bloquear el render."""
    global _last_sync_ts, _sync_running
    now = time.time()
    with _sync_lock:
        if _sync_running or (now - _last_sync_ts) < interval_sec:
            return False
        _sync_running = True

    def _worker() -> None:
        global _last_sync_ts, _sync_running
        try:
            n, _ = sync_ipc_desde_indec(timeout=6, clear_cache=False)
            if n > 0:
                _last_sync_ts = time.time()
        except Exception:
            pass
        finally:
            with _sync_lock:
                _sync_running = False

    threading.Thread(target=_worker, name="platapp-ipc-sync", daemon=True).start()
    return True
