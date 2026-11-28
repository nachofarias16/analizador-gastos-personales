-- RF-09 / ADR-004: Detección de gasto hormiga (monto <= % del ingreso mensual y frecuencia mínima).

WITH params AS (
    SELECT
        COALESCE(NULLIF(current_setting('app.usuario_id', true), '')::INT, 1) AS usuario_id,
        COALESCE(NULLIF(current_setting('app.fecha_desde', true), '')::DATE, DATE '2026-06-01') AS fecha_desde,
        COALESCE(NULLIF(current_setting('app.fecha_hasta', true), '')::DATE, DATE '2026-11-30') AS fecha_hasta,
        COALESCE(NULLIF(current_setting('app.hormiga_pct_ingreso', true), '')::NUMERIC, 0.02) AS pct_tope_ingreso,
        COALESCE(NULLIF(current_setting('app.hormiga_min_freq', true), '')::INT, 4) AS min_frecuencia
),
ingresos_mensuales AS (
    SELECT
        DATE_TRUNC('month', i.fecha)::DATE AS mes,
        SUM(i.monto) AS ingreso_mes
    FROM ingresos i
    CROSS JOIN params p
    WHERE i.usuario_id = p.usuario_id
    GROUP BY DATE_TRUNC('month', i.fecha)::DATE
),
gastos_con_tope AS (
    SELECT
        DATE_TRUNC('month', g.fecha)::DATE AS mes,
        c.nombre AS categoria,
        g.monto,
        COALESCE(im.ingreso_mes, im_fb.ingreso_mes) AS ingreso_referencia,
        ROUND(COALESCE(im.ingreso_mes, im_fb.ingreso_mes) * p.pct_tope_ingreso, 2) AS tope_hormiga
    FROM gastos g
    CROSS JOIN params p
    JOIN categorias c ON c.id = g.categoria_id
    LEFT JOIN ingresos_mensuales im
      ON im.mes = DATE_TRUNC('month', g.fecha)::DATE
    LEFT JOIN LATERAL (
        SELECT ingreso_mes
        FROM ingresos_mensuales
        WHERE mes < DATE_TRUNC('month', g.fecha)::DATE
        ORDER BY mes DESC
        LIMIT 1
    ) im_fb
      ON im.ingreso_mes IS NULL
    WHERE g.usuario_id = p.usuario_id
      AND g.fecha BETWEEN p.fecha_desde AND p.fecha_hasta
      AND c.tipo = 'variable'
      AND c.prescindible = TRUE
),
hormiga_mensual AS (
    SELECT
        gct.mes,
        gct.categoria,
        MAX(gct.tope_hormiga) AS tope_aplicado,
        MAX(gct.ingreso_referencia) AS ingreso_referencia,
        COUNT(*) AS cantidad_compras,
        ROUND(AVG(gct.monto), 2) AS ticket_promedio,
        SUM(gct.monto) AS acumulado_mensual
    FROM gastos_con_tope gct
    CROSS JOIN params p
    WHERE gct.tope_hormiga IS NOT NULL
      AND gct.monto <= gct.tope_hormiga
    GROUP BY gct.mes, gct.categoria, p.min_frecuencia
    HAVING COUNT(*) >= p.min_frecuencia
)
SELECT
    mes,
    categoria,
    cantidad_compras,
    ticket_promedio,
    tope_aplicado,
    acumulado_mensual,
    ROUND((acumulado_mensual / NULLIF(ingreso_referencia, 0)) * 100, 2) AS pct_ingreso_mensual,
    ROUND(acumulado_mensual * 12, 2) AS proyeccion_anual,
    SUM(acumulado_mensual) OVER (PARTITION BY categoria) AS acumulado_periodo_categoria
FROM hormiga_mensual
ORDER BY mes DESC, acumulado_mensual DESC;
