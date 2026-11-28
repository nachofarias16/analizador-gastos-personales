-- RF-13: Proyección de gasto a fin de mes (fijos + extrapolación del ritmo diario de gastos variables).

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
            DATE_TRUNC('month', MAX(g.fecha))::DATE
        ) AS mes
    FROM params p
    JOIN gastos g ON g.usuario_id = p.usuario_id
    GROUP BY p.usuario_id, p.mes_param
),
limites_mes AS (
    SELECT
        cm.usuario_id,
        cm.mes,
        (cm.mes + INTERVAL '1 month - 1 day')::DATE AS fin_mes,
        EXTRACT(DAY FROM (cm.mes + INTERVAL '1 month - 1 day'))::INT AS dias_del_mes,
        MAX(g.fecha) AS fecha_corte,
        EXTRACT(DAY FROM MAX(g.fecha))::INT AS dias_transcurridos
    FROM contexto_mes cm
    JOIN gastos g
      ON g.usuario_id = cm.usuario_id
     AND g.fecha >= cm.mes
     AND g.fecha < (cm.mes + INTERVAL '1 month')::DATE
    GROUP BY cm.usuario_id, cm.mes
),
serie_diaria_variable AS (
    SELECT
        lm.mes,
        g.fecha,
        SUM(g.monto) AS variable_dia,
        SUM(SUM(g.monto)) OVER (ORDER BY g.fecha) AS variable_acumulado
    FROM limites_mes lm
    JOIN gastos g
      ON g.usuario_id = lm.usuario_id
     AND g.fecha BETWEEN lm.mes AND lm.fecha_corte
    JOIN categorias c ON c.id = g.categoria_id
    WHERE c.tipo = 'variable'
    GROUP BY lm.mes, g.fecha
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
            SELECT MAX(sdv.variable_acumulado)
            FROM serie_diaria_variable sdv
        ) AS variable_acumulado_ventana
    FROM limites_mes lm
    JOIN gastos g
      ON g.usuario_id = lm.usuario_id
     AND g.fecha BETWEEN lm.mes AND lm.fecha_corte
    JOIN categorias c ON c.id = g.categoria_id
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
    FROM limites_mes lm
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
        GREATEST(rg.fijos_pagados, rg.fijos_mes_anterior) AS fijos_proyectados,
        COALESCE(rg.variable_acumulado_ventana, 0) AS variable_acumulado,
        ROUND(COALESCE(rg.variable_acumulado_ventana, 0) / NULLIF(rg.dias_transcurridos, 0), 2) AS ritmo_diario_variable,
        ROUND(
            (COALESCE(rg.variable_acumulado_ventana, 0) / NULLIF(rg.dias_transcurridos, 0)) * rg.dias_del_mes,
            2
        ) AS variable_proyectado
    FROM resumen_gastos rg
    JOIN ingreso_mes im ON im.usuario_id = rg.usuario_id
)
SELECT
    mes,
    fecha_corte,
    dias_transcurridos,
    dias_del_mes,
    ingreso_referencia,
    ingreso_es_estimado,
    fijos_pagados,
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
