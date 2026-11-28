-- RF-13 / v2: Proyección de gasto a fin de mes combinando fijos pagados, fijos recurrentes pendientes estimados y ritmo variable.

WITH params AS (
    SELECT
        COALESCE(NULLIF(current_setting('app.usuario_id', true), '')::INT, 1) AS usuario_id,
        NULLIF(current_setting('app.mes_analisis', true), '')::DATE AS mes_param
),
contexto_mes AS (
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
limites_mes AS (
    SELECT
        cm.usuario_id,
        cm.mes,
        (cm.mes + INTERVAL '1 month - 1 day')::DATE AS fin_mes,
        EXTRACT(DAY FROM (cm.mes + INTERVAL '1 month - 1 day'))::INT AS dias_del_mes,
        COALESCE(
            (
                SELECT MAX(g.fecha)
                FROM gastos g
                WHERE g.usuario_id = cm.usuario_id
                  AND g.fecha >= cm.mes
                  AND g.fecha < (cm.mes + INTERVAL '1 month')::DATE
            ),
            LEAST(CURRENT_DATE, (cm.mes + INTERVAL '1 month - 1 day')::DATE)
        ) AS fecha_corte
    FROM contexto_mes cm
),
limites_con_dias AS (
    SELECT
        usuario_id,
        mes,
        fin_mes,
        dias_del_mes,
        fecha_corte,
        GREATEST(EXTRACT(DAY FROM fecha_corte)::INT, 1) AS dias_transcurridos
    FROM limites_mes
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
serie_diaria_variable AS (
    SELECT
        lm.mes,
        g.fecha,
        SUM(g.monto) AS variable_dia,
        SUM(SUM(g.monto)) OVER (ORDER BY g.fecha) AS variable_acumulado
    FROM limites_con_dias lm
    JOIN gastos g
      ON g.usuario_id = lm.usuario_id
     AND g.fecha BETWEEN lm.mes AND lm.fecha_corte
    JOIN categorias c ON c.id = g.categoria_id
    WHERE c.tipo = 'variable'
    GROUP BY lm.mes, g.fecha
),
fijos_recurrentes_pendientes AS (
    SELECT
        lm.usuario_id,
        COALESCE(
            SUM(
                CASE
                    WHEN EXISTS (
                        SELECT 1
                        FROM gastos g_pag
                        WHERE g_pag.usuario_id = lm.usuario_id
                          AND g_pag.categoria_id = gfr.categoria_id
                          AND g_pag.fecha >= lm.mes
                          AND g_pag.fecha < (lm.mes + INTERVAL '1 month')::DATE
                    ) THEN 0
                    ELSE COALESCE(
                        (
                            SELECT ROUND(SUM(g_ant.monto) * fi.factor_mensual, 2)
                            FROM gastos g_ant
                            WHERE g_ant.usuario_id = lm.usuario_id
                              AND g_ant.categoria_id = gfr.categoria_id
                              AND DATE_TRUNC('month', g_ant.fecha)::DATE = (
                                  SELECT MAX(DATE_TRUNC('month', g_m.fecha)::DATE)
                                  FROM gastos g_m
                                  WHERE g_m.usuario_id = lm.usuario_id
                                    AND g_m.categoria_id = gfr.categoria_id
                                    AND g_m.fecha < lm.mes
                              )
                        ),
                        gfr.monto_estimado
                    )
                END
            ),
            0
        ) AS monto_pendiente,
        COUNT(gfr.id) AS cantidad_recurrentes
    FROM limites_con_dias lm
    CROSS JOIN factor_ipc_reciente fi
    LEFT JOIN gastos_fijos_recurrentes gfr
      ON gfr.usuario_id = lm.usuario_id
     AND gfr.activo = TRUE
    GROUP BY lm.usuario_id
),
resumen_gastos AS (
    SELECT
        lm.usuario_id,
        lm.mes,
        lm.fecha_corte,
        lm.dias_transcurridos,
        lm.dias_del_mes,
        COALESCE(SUM(g.monto) FILTER (WHERE c.tipo = 'fijo'), 0) AS fijos_pagados,
        COALESCE(SUM(g.monto) FILTER (WHERE c.tipo = 'variable'), 0) AS variable_acumulado,
        (
            SELECT COALESCE(SUM(g_ant.monto), 0)
            FROM gastos g_ant
            JOIN categorias c_ant ON c_ant.id = g_ant.categoria_id
            WHERE g_ant.usuario_id = lm.usuario_id
              AND c_ant.tipo = 'fijo'
              AND g_ant.fecha >= (lm.mes - INTERVAL '1 month')::DATE
              AND g_ant.fecha < lm.mes
        ) AS fijos_mes_anterior,
        (
            SELECT COALESCE(MAX(sdv.variable_acumulado), 0)
            FROM serie_diaria_variable sdv
        ) AS variable_acumulado_ventana
    FROM limites_con_dias lm
    LEFT JOIN gastos g
      ON g.usuario_id = lm.usuario_id
     AND g.fecha BETWEEN lm.mes AND lm.fecha_corte
    LEFT JOIN categorias c ON c.id = g.categoria_id
    GROUP BY lm.usuario_id, lm.mes, lm.fecha_corte, lm.dias_transcurridos, lm.dias_del_mes
),
ingreso_mes AS (
    SELECT
        lm.usuario_id,
        COALESCE(
            (
                SELECT SUM(i.monto)
                FROM ingresos i
                WHERE i.usuario_id = lm.usuario_id
                  AND i.fecha >= lm.mes
                  AND i.fecha < (lm.mes + INTERVAL '1 month')::DATE
            ),
            (
                SELECT SUM(i2.monto)
                FROM ingresos i2
                WHERE i2.usuario_id = lm.usuario_id
                  AND DATE_TRUNC('month', i2.fecha)::DATE = (
                      SELECT MAX(DATE_TRUNC('month', i3.fecha)::DATE)
                      FROM ingresos i3
                      WHERE i3.usuario_id = lm.usuario_id
                        AND DATE_TRUNC('month', i3.fecha)::DATE < lm.mes
                  )
            )
        ) AS ingreso_referencia,
        NOT EXISTS (
            SELECT 1
            FROM ingresos i
            WHERE i.usuario_id = lm.usuario_id
              AND i.fecha >= lm.mes
              AND i.fecha < (lm.mes + INTERVAL '1 month')::DATE
        ) AS ingreso_es_estimado
    FROM limites_con_dias lm
),
calculo AS (
    SELECT
        rg.mes,
        rg.fecha_corte,
        rg.dias_transcurridos,
        rg.dias_del_mes,
        im.ingreso_referencia,
        im.ingreso_es_estimado,
        rg.fijos_pagados,
        frp.monto_pendiente AS fijos_pendientes_estimados,
        CASE
            WHEN frp.cantidad_recurrentes > 0 THEN rg.fijos_pagados + frp.monto_pendiente
            ELSE GREATEST(rg.fijos_pagados, rg.fijos_mes_anterior)
        END AS fijos_proyectados,
        rg.variable_acumulado_ventana AS variable_acumulado,
        ROUND(rg.variable_acumulado_ventana / NULLIF(rg.dias_transcurridos, 0), 2) AS ritmo_diario_variable,
        ROUND(
            (rg.variable_acumulado_ventana / NULLIF(rg.dias_transcurridos, 0)) * rg.dias_del_mes,
            2
        ) AS variable_proyectado
    FROM resumen_gastos rg
    JOIN ingreso_mes im ON im.usuario_id = rg.usuario_id
    JOIN fijos_recurrentes_pendientes frp ON frp.usuario_id = rg.usuario_id
)
SELECT
    mes,
    fecha_corte,
    dias_transcurridos,
    dias_del_mes,
    ingreso_referencia,
    ingreso_es_estimado,
    fijos_pagados,
    fijos_pendientes_estimados,
    fijos_proyectados,
    variable_acumulado,
    ritmo_diario_variable,
    variable_proyectado,
    fijos_proyectados + variable_proyectado AS gasto_total_proyectado,
    ingreso_referencia - (fijos_proyectados + variable_proyectado) AS saldo_proyectado,
    CASE
        WHEN ingreso_referencia IS NULL THEN 'SIN_INGRESOS'
        WHEN (fijos_proyectados + variable_proyectado) > ingreso_referencia THEN 'DEFICIT_PROYECTADO'
        WHEN (ingreso_referencia - (fijos_proyectados + variable_proyectado)) < (ingreso_referencia * 0.10) THEN 'MARGEN_AJUSTADO'
        ELSE 'OK'
    END AS estado_alerta
FROM calculo;
