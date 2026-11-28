-- RF-12: Proporción mensual de gastos fijos, variables y prescindibles sobre el ingreso.

WITH params AS (
    SELECT
        COALESCE(NULLIF(current_setting('app.usuario_id', true), '')::INT, 1) AS usuario_id,
        COALESCE(NULLIF(current_setting('app.fecha_desde', true), '')::DATE, DATE '2026-06-01') AS fecha_desde,
        COALESCE(NULLIF(current_setting('app.fecha_hasta', true), '')::DATE, DATE '2026-11-30') AS fecha_hasta
),
ingresos_mes AS (
    SELECT
        DATE_TRUNC('month', i.fecha)::DATE AS mes,
        SUM(i.monto) AS ingreso_total
    FROM ingresos i
    CROSS JOIN params p
    WHERE i.usuario_id = p.usuario_id
      AND i.fecha BETWEEN p.fecha_desde AND p.fecha_hasta
    GROUP BY DATE_TRUNC('month', i.fecha)::DATE
),
gastos_mes AS (
    SELECT
        DATE_TRUNC('month', g.fecha)::DATE AS mes,
        COALESCE(SUM(g.monto) FILTER (WHERE c.tipo = 'fijo'), 0) AS gasto_fijo,
        COALESCE(SUM(g.monto) FILTER (WHERE c.tipo = 'variable'), 0) AS gasto_variable,
        COALESCE(SUM(g.monto) FILTER (WHERE c.prescindible = TRUE), 0) AS gasto_prescindible,
        COALESCE(SUM(g.monto) FILTER (WHERE c.prescindible = FALSE), 0) AS gasto_esencial,
        SUM(g.monto) AS gasto_total
    FROM gastos g
    CROSS JOIN params p
    JOIN categorias c ON c.id = g.categoria_id
    WHERE g.usuario_id = p.usuario_id
      AND g.fecha BETWEEN p.fecha_desde AND p.fecha_hasta
    GROUP BY DATE_TRUNC('month', g.fecha)::DATE
)
SELECT
    COALESCE(gm.mes, im.mes) AS mes,
    COALESCE(im.ingreso_total, 0) AS ingreso_total,
    COALESCE(gm.gasto_fijo, 0) AS gasto_fijo,
    COALESCE(gm.gasto_variable, 0) AS gasto_variable,
    COALESCE(gm.gasto_prescindible, 0) AS gasto_prescindible,
    COALESCE(gm.gasto_total, 0) AS gasto_total,
    COALESCE(im.ingreso_total, 0) - COALESCE(gm.gasto_total, 0) AS saldo_neto,
    ROUND((COALESCE(gm.gasto_fijo, 0) / NULLIF(im.ingreso_total, 0)) * 100, 2) AS pct_fijos_ingreso,
    ROUND((COALESCE(gm.gasto_variable, 0) / NULLIF(im.ingreso_total, 0)) * 100, 2) AS pct_variables_ingreso,
    ROUND((COALESCE(gm.gasto_total, 0) / NULLIF(im.ingreso_total, 0)) * 100, 2) AS pct_total_comprometido
FROM gastos_mes gm
FULL OUTER JOIN ingresos_mes im ON im.mes = gm.mes
ORDER BY mes;
