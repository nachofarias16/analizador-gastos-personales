-- RF-07: Gasto nominal vs. gasto real ajustado por IPC (en pesos del último mes disponible).

WITH params AS (
    SELECT
        COALESCE(NULLIF(current_setting('app.usuario_id', true), '')::INT, 1) AS usuario_id,
        COALESCE(NULLIF(current_setting('app.fecha_desde', true), '')::DATE, DATE '2026-06-01') AS fecha_desde,
        COALESCE(NULLIF(current_setting('app.fecha_hasta', true), '')::DATE, DATE '2026-11-30') AS fecha_hasta
),
ipc_con_variacion AS (
    SELECT
        mes,
        indice,
        ROUND(
            ((indice / LAG(indice) OVER (ORDER BY mes)) - 1) * 100,
            2
        ) AS variacion_ipc_pct,
        FIRST_VALUE(indice) OVER (ORDER BY mes DESC) AS indice_base,
        FIRST_VALUE(mes) OVER (ORDER BY mes DESC) AS mes_base
    FROM ipc_mensual
),
gasto_mensual AS (
    SELECT
        DATE_TRUNC('month', g.fecha)::DATE AS mes,
        COUNT(*) AS cantidad_gastos,
        SUM(g.monto) AS gasto_nominal
    FROM gastos g
    CROSS JOIN params p
    WHERE g.usuario_id = p.usuario_id
      AND g.fecha BETWEEN p.fecha_desde AND p.fecha_hasta
    GROUP BY DATE_TRUNC('month', g.fecha)::DATE
)
SELECT
    gm.mes,
    gm.cantidad_gastos,
    gm.gasto_nominal,
    ROUND(gm.gasto_nominal * (i.indice_base / i.indice), 2) AS gasto_real,
    i.mes_base,
    i.indice AS indice_mes,
    i.variacion_ipc_pct,
    ROUND(
        ((gm.gasto_nominal / NULLIF(LAG(gm.gasto_nominal) OVER (ORDER BY gm.mes), 0)) - 1) * 100,
        2
    ) AS variacion_nominal_pct,
    ROUND(
        (
            (gm.gasto_nominal * (i.indice_base / i.indice))
            / NULLIF(LAG(gm.gasto_nominal * (i.indice_base / i.indice)) OVER (ORDER BY gm.mes), 0)
            - 1
        ) * 100,
        2
    ) AS variacion_real_pct
FROM gasto_mensual gm
JOIN ipc_con_variacion i
  ON i.mes = gm.mes
ORDER BY gm.mes;
