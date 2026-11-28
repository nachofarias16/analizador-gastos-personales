-- RF-14: Detección de gastos anómalos mediante z-score por categoría (AVG y STDDEV_SAMP como ventanas).

WITH params AS (
    SELECT
        COALESCE(NULLIF(current_setting('app.usuario_id', true), '')::INT, 1) AS usuario_id,
        COALESCE(NULLIF(current_setting('app.fecha_desde', true), '')::DATE, DATE '2026-06-01') AS fecha_desde,
        COALESCE(NULLIF(current_setting('app.fecha_hasta', true), '')::DATE, DATE '2026-11-30') AS fecha_hasta,
        COALESCE(NULLIF(current_setting('app.umbral_zscore', true), '')::NUMERIC, 2.0) AS umbral_z
),
estadisticas_por_categoria AS (
    SELECT
        g.id AS gasto_id,
        g.fecha,
        c.nombre AS categoria,
        mp.nombre AS medio_pago,
        g.descripcion,
        g.monto,
        COUNT(*) OVER (PARTITION BY g.categoria_id) AS muestras_categoria,
        ROUND(AVG(g.monto) OVER (PARTITION BY g.categoria_id), 2) AS promedio_categoria,
        ROUND(STDDEV_SAMP(g.monto) OVER (PARTITION BY g.categoria_id), 2) AS desvio_categoria
    FROM gastos g
    CROSS JOIN params p
    JOIN categorias c ON c.id = g.categoria_id
    JOIN medios_pago mp ON mp.id = g.medio_pago_id
    WHERE g.usuario_id = p.usuario_id
      AND g.fecha BETWEEN p.fecha_desde AND p.fecha_hasta
)
SELECT
    e.gasto_id,
    e.fecha,
    e.categoria,
    e.medio_pago,
    e.descripcion,
    e.monto,
    e.promedio_categoria,
    e.desvio_categoria,
    e.muestras_categoria,
    ROUND((e.monto - e.promedio_categoria) / e.desvio_categoria, 2) AS z_score
FROM estadisticas_por_categoria e
CROSS JOIN params p
WHERE e.muestras_categoria >= 3
  AND e.desvio_categoria > 0
  AND ((e.monto - e.promedio_categoria) / e.desvio_categoria) >= p.umbral_z
ORDER BY z_score DESC, e.fecha DESC;
