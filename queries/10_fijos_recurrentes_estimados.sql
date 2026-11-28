-- v2: Compromisos fijos recurrentes del mes con estimación automática basada en meses anteriores.

WITH params AS (
    SELECT
        COALESCE(NULLIF(current_setting('app.usuario_id', true), '')::INT, 1) AS usuario_id,
        NULLIF(current_setting('app.mes_analisis', true), '')::DATE AS mes_param
),
mes_objetivo AS (
    SELECT
        p.usuario_id,
        COALESCE(
            DATE_TRUNC('month', p.mes_param)::DATE,
            (
                SELECT DATE_TRUNC('month', MAX(g.fecha))::DATE
                FROM gastos g
                WHERE g.usuario_id = p.usuario_id
            ),
            DATE_TRUNC('month', CURRENT_DATE)::DATE
        ) AS mes
    FROM params p
),
factor_ipc_reciente AS (
    SELECT
        COALESCE(
            (
                SELECT indice / NULLIF(LAG(indice) OVER (ORDER BY mes), 0)
                FROM ipc_mensual
                ORDER BY mes DESC
                LIMIT 1
            ),
            1.0
        ) AS factor_mensual
),
pagos_mes_actual AS (
    SELECT
        g.categoria_id,
        SUM(g.monto) AS monto_pagado,
        COUNT(*) AS cantidad_pagos
    FROM gastos g
    JOIN mes_objetivo mo ON mo.usuario_id = g.usuario_id
    WHERE g.fecha >= mo.mes
      AND g.fecha < (mo.mes + INTERVAL '1 month')::DATE
    GROUP BY g.categoria_id
),
historial_reciente AS (
    SELECT
        sub.categoria_id,
        ROUND(AVG(sub.monto_mes), 2) AS promedio_ultimos_3m,
        MAX(sub.monto_mes) FILTER (WHERE sub.rn = 1) AS ultimo_mes_real
    FROM (
        SELECT
            g.categoria_id,
            DATE_TRUNC('month', g.fecha)::DATE AS mes_hist,
            SUM(g.monto) AS monto_mes,
            ROW_NUMBER() OVER (
                PARTITION BY g.categoria_id
                ORDER BY DATE_TRUNC('month', g.fecha)::DATE DESC
            ) AS rn
        FROM gastos g
        JOIN mes_objetivo mo ON mo.usuario_id = g.usuario_id
        WHERE g.fecha < mo.mes
        GROUP BY g.categoria_id, DATE_TRUNC('month', g.fecha)::DATE
    ) sub
    WHERE sub.rn <= 3
    GROUP BY sub.categoria_id
)
SELECT
    gfr.id AS recurrente_id,
    mo.mes,
    gfr.nombre,
    gfr.categoria_id,
    c.nombre AS categoria,
    gfr.medio_pago_id,
    mp.nombre AS medio_pago,
    gfr.dia_vencimiento,
    gfr.monto_estimado AS monto_declarado,
    COALESCE(pma.monto_pagado, 0) AS monto_pagado_mes,
    (COALESCE(pma.cantidad_pagos, 0) > 0) AS pagado,
    CASE
        WHEN COALESCE(pma.cantidad_pagos, 0) > 0 THEN pma.monto_pagado
        WHEN hr.ultimo_mes_real IS NOT NULL THEN ROUND(hr.ultimo_mes_real * fi.factor_mensual, 2)
        ELSE gfr.monto_estimado
    END AS monto_estimado_mes,
    CASE
        WHEN COALESCE(pma.cantidad_pagos, 0) > 0 THEN 'PAGADO'
        WHEN hr.ultimo_mes_real IS NOT NULL THEN 'HISTORIAL_REAL'
        ELSE 'DECLARADO_INICIAL'
    END AS origen_estimacion
FROM gastos_fijos_recurrentes gfr
JOIN mes_objetivo mo ON mo.usuario_id = gfr.usuario_id
JOIN categorias c ON c.id = gfr.categoria_id
JOIN medios_pago mp ON mp.id = gfr.medio_pago_id
CROSS JOIN factor_ipc_reciente fi
LEFT JOIN pagos_mes_actual pma ON pma.categoria_id = gfr.categoria_id
LEFT JOIN historial_reciente hr ON hr.categoria_id = gfr.categoria_id
WHERE gfr.activo = TRUE
ORDER BY pagado ASC, gfr.dia_vencimiento ASC, gfr.nombre ASC;
