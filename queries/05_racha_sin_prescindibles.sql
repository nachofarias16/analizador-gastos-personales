-- RF-11: Racha actual y mejor racha histórica (se corta al acumular 3 gastos innecesarios en una ventana de 3 días).

WITH params AS (
    SELECT
        COALESCE(NULLIF(current_setting('app.usuario_id', true), '')::INT, 1) AS usuario_id,
        COALESCE(NULLIF(current_setting('app.fecha_desde', true), '')::DATE, DATE '2026-06-01') AS fecha_desde,
        COALESCE(NULLIF(current_setting('app.fecha_hasta', true), '')::DATE, DATE '2026-11-30') AS fecha_hasta
),
rango_efectivo AS (
    SELECT
        p.usuario_id,
        GREATEST(p.fecha_desde, MIN(g.fecha)) AS fecha_inicio,
        LEAST(p.fecha_hasta, MAX(g.fecha)) AS fecha_corte
    FROM params p
    JOIN gastos g
      ON g.usuario_id = p.usuario_id
     AND g.fecha BETWEEN p.fecha_desde AND p.fecha_hasta
    GROUP BY p.usuario_id, p.fecha_desde, p.fecha_hasta
),
calendario AS (
    SELECT
        r.usuario_id,
        r.fecha_corte,
        gs::DATE AS dia
    FROM rango_efectivo r
    CROSS JOIN LATERAL generate_series(r.fecha_inicio, r.fecha_corte, INTERVAL '1 day') AS gs
),
dias_quiebre AS (
    SELECT DISTINCT
        g1.fecha AS dia
    FROM gastos g1
    JOIN rango_efectivo r ON r.usuario_id = g1.usuario_id
    WHERE g1.es_innecesario = TRUE
      AND g1.fecha BETWEEN r.fecha_inicio AND r.fecha_corte
      AND (
          SELECT COUNT(*)
          FROM gastos g2
          WHERE g2.usuario_id = g1.usuario_id
            AND g2.es_innecesario = TRUE
            AND g2.fecha BETWEEN g1.fecha - INTERVAL '2 days' AND g1.fecha
      ) >= 3
),
dias_limpios AS (
    SELECT
        cal.dia,
        cal.fecha_corte,
        cal.dia - (ROW_NUMBER() OVER (ORDER BY cal.dia))::INT AS grupo_isla
    FROM calendario cal
    LEFT JOIN dias_quiebre dq ON dq.dia = cal.dia
    WHERE dq.dia IS NULL
),
rachas AS (
    SELECT
        MIN(dia) AS fecha_inicio,
        MAX(dia) AS fecha_fin,
        COUNT(*) AS duracion_dias,
        BOOL_OR(dia = fecha_corte) AS es_actual
    FROM dias_limpios
    GROUP BY grupo_isla
),
mejor_racha AS (
    SELECT fecha_inicio, fecha_fin, duracion_dias
    FROM rachas
    ORDER BY duracion_dias DESC, fecha_fin DESC
    LIMIT 1
),
racha_actual AS (
    SELECT fecha_inicio, fecha_fin, duracion_dias
    FROM rachas
    WHERE es_actual = TRUE
    LIMIT 1
),
conteo_reciente AS (
    SELECT COUNT(*)::INT AS innecesarios_ultimos_3d
    FROM gastos g
    JOIN rango_efectivo r ON r.usuario_id = g.usuario_id
    WHERE g.es_innecesario = TRUE
      AND g.fecha BETWEEN r.fecha_corte - INTERVAL '2 days' AND r.fecha_corte
)
SELECT
    r.fecha_corte,
    COALESCE(ra.duracion_dias, 0) AS racha_actual_dias,
    ra.fecha_inicio AS inicio_racha_actual,
    COALESCE(mr.duracion_dias, 0) AS mejor_racha_dias,
    mr.fecha_inicio AS inicio_mejor_racha,
    mr.fecha_fin AS fin_mejor_racha,
    (SELECT MAX(dia) FROM dias_quiebre) AS ultimo_gasto_prescindible,
    COALESCE(cr.innecesarios_ultimos_3d, 0) AS innecesarios_ultimos_3d
FROM rango_efectivo r
LEFT JOIN racha_actual ra ON TRUE
LEFT JOIN mejor_racha mr ON TRUE
LEFT JOIN conteo_reciente cr ON TRUE;
