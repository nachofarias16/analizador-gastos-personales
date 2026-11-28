-- RF-07: Gasto nominal vs. gasto real ajustado por IPC (en pesos del último mes con índice publicado).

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
ipc_ultimo AS (
    SELECT mes AS mes_base, indice AS indice_base
    FROM ipc_mensual
    ORDER BY mes DESC
    LIMIT 1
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
),
serie_ajustada AS (
    SELECT
        gm.mes,
        gm.cantidad_gastos,
        gm.gasto_nominal,
        COALESCE(i.indice, iu.indice_base) AS indice_mes,
        COALESCE(i.indice_base, iu.indice_base) AS indice_base,
        COALESCE(i.mes_base, iu.mes_base) AS mes_base,
        i.variacion_ipc_pct,
        ROUND(
            gm.gasto_nominal * (COALESCE(i.indice_base, iu.indice_base) / COALESCE(i.indice, iu.indice_base)),
            2
        ) AS gasto_real
    FROM gasto_mensual gm
    CROSS JOIN ipc_ultimo iu
    LEFT JOIN ipc_con_variacion i
      ON i.mes = gm.mes
)
SELECT
    mes,
    cantidad_gastos,
    gasto_nominal,
    gasto_real,
    mes_base,
    indice_mes,
    variacion_ipc_pct,
    ROUND(
        ((gasto_nominal / NULLIF(LAG(gasto_nominal) OVER (ORDER BY mes), 0)) - 1) * 100,
        2
    ) AS variacion_nominal_pct,
    ROUND(
        ((gasto_real / NULLIF(LAG(gasto_real) OVER (ORDER BY mes), 0)) - 1) * 100,
        2
    ) AS variacion_real_pct
FROM serie_ajustada
ORDER BY mes;
