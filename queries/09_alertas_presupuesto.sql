-- RF-15: Control de presupuestos mensuales y alertas por categoría (>= 80% próximo, >= 100% excedido).

WITH params AS (
    SELECT
        COALESCE(NULLIF(current_setting('app.usuario_id', true), '')::INT, 1) AS usuario_id,
        COALESCE(NULLIF(current_setting('app.mes_presupuesto', true), '')::DATE, DATE '2026-11-01') AS mes
),
gasto_categoria_mes AS (
    SELECT
        g.categoria_id,
        SUM(g.monto) AS monto_gastado,
        COUNT(*) AS cantidad_gastos
    FROM gastos g
    CROSS JOIN params p
    WHERE g.usuario_id = p.usuario_id
      AND g.fecha >= p.mes
      AND g.fecha < (p.mes + INTERVAL '1 month')::DATE
    GROUP BY g.categoria_id
)
SELECT
    pr.mes,
    c.nombre AS categoria,
    pr.monto_tope,
    COALESCE(gcm.monto_gastado, 0) AS monto_gastado,
    COALESCE(gcm.cantidad_gastos, 0) AS cantidad_gastos,
    pr.monto_tope - COALESCE(gcm.monto_gastado, 0) AS monto_restante,
    ROUND((COALESCE(gcm.monto_gastado, 0) / pr.monto_tope) * 100, 2) AS pct_consumido,
    CASE
        WHEN COALESCE(gcm.monto_gastado, 0) >= pr.monto_tope THEN 'EXCEDIDO'
        WHEN COALESCE(gcm.monto_gastado, 0) >= pr.monto_tope * 0.80 THEN 'PROXIMO_AL_LIMITE'
        ELSE 'OK'
    END AS estado_alerta
FROM presupuestos pr
CROSS JOIN params p
JOIN categorias c ON c.id = pr.categoria_id
LEFT JOIN gasto_categoria_mes gcm ON gcm.categoria_id = pr.categoria_id
WHERE pr.usuario_id = p.usuario_id
  AND pr.mes = p.mes
ORDER BY pct_consumido DESC;
