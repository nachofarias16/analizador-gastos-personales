-- RF-10: Gasto por día de la semana y comparación entre semana post-cobro y última semana del mes.

WITH params AS (
    SELECT
        COALESCE(NULLIF(current_setting('app.usuario_id', true), '')::INT, 1) AS usuario_id,
        COALESCE(NULLIF(current_setting('app.fecha_desde', true), '')::DATE, DATE '2026-06-01') AS fecha_desde,
        COALESCE(NULLIF(current_setting('app.fecha_hasta', true), '')::DATE, DATE '2026-11-30') AS fecha_hasta
),
primer_cobro_mes AS (
    SELECT
        DATE_TRUNC('month', i.fecha)::DATE AS mes,
        MIN(i.fecha) AS fecha_cobro
    FROM ingresos i
    CROSS JOIN params p
    WHERE i.usuario_id = p.usuario_id
    GROUP BY DATE_TRUNC('month', i.fecha)::DATE
),
gastos_enriquecidos AS (
    SELECT
        g.fecha,
        g.monto,
        EXTRACT(ISODOW FROM g.fecha)::INT AS dow,
        DATE_TRUNC('month', g.fecha)::DATE AS mes,
        (DATE_TRUNC('month', g.fecha) + INTERVAL '1 month - 1 day')::DATE AS fin_mes,
        COALESCE(pc.fecha_cobro, DATE_TRUNC('month', g.fecha)::DATE) AS ref_cobro
    FROM gastos g
    CROSS JOIN params p
    JOIN categorias c ON c.id = g.categoria_id
    LEFT JOIN primer_cobro_mes pc
      ON pc.mes = DATE_TRUNC('month', g.fecha)::DATE
    WHERE g.usuario_id = p.usuario_id
      AND g.fecha BETWEEN p.fecha_desde AND p.fecha_hasta
      AND c.tipo = 'variable'
),
por_dia_semana AS (
    SELECT
        'dia_semana' AS dimension,
        dow AS orden,
        CASE dow
            WHEN 1 THEN 'Lunes'
            WHEN 2 THEN 'Martes'
            WHEN 3 THEN 'Miércoles'
            WHEN 4 THEN 'Jueves'
            WHEN 5 THEN 'Viernes'
            WHEN 6 THEN 'Sábado'
            WHEN 7 THEN 'Domingo'
        END AS etiqueta,
        COUNT(*) AS cantidad_gastos,
        COUNT(DISTINCT fecha) AS dias_con_gasto,
        SUM(monto) AS gasto_total,
        ROUND(AVG(monto), 2) AS ticket_promedio,
        ROUND(SUM(monto) / COUNT(DISTINCT fecha), 2) AS gasto_promedio_diario
    FROM gastos_enriquecidos
    GROUP BY dow
),
por_momento_mes AS (
    SELECT
        'momento_mes' AS dimension,
        CASE
            WHEN fecha BETWEEN ref_cobro AND ref_cobro + 6 THEN 1
            WHEN fecha >= fin_mes - 6 THEN 3
            ELSE 2
        END AS orden,
        CASE
            WHEN fecha BETWEEN ref_cobro AND ref_cobro + 6 THEN 'Semana posterior al cobro'
            WHEN fecha >= fin_mes - 6 THEN 'Última semana del mes'
            ELSE 'Resto del mes'
        END AS etiqueta,
        COUNT(*) AS cantidad_gastos,
        COUNT(DISTINCT fecha) AS dias_con_gasto,
        SUM(monto) AS gasto_total,
        ROUND(AVG(monto), 2) AS ticket_promedio,
        ROUND(SUM(monto) / COUNT(DISTINCT fecha), 2) AS gasto_promedio_diario
    FROM gastos_enriquecidos
    GROUP BY 1, 2, 3
)
SELECT * FROM por_dia_semana
UNION ALL
SELECT * FROM por_momento_mes
ORDER BY dimension, orden;
