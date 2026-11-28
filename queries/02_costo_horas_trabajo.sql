-- RF-08 / ADR-005: Costo de cada gasto en horas de trabajo, con fallback al último mes con ingresos.

WITH params AS (
    SELECT
        COALESCE(NULLIF(current_setting('app.usuario_id', true), '')::INT, 1) AS usuario_id,
        COALESCE(NULLIF(current_setting('app.fecha_desde', true), '')::DATE, DATE '2026-06-01') AS fecha_desde,
        COALESCE(NULLIF(current_setting('app.fecha_hasta', true), '')::DATE, DATE '2026-11-30') AS fecha_hasta
),
valor_hora_mensual AS (
    SELECT
        i.usuario_id,
        DATE_TRUNC('month', i.fecha)::DATE AS mes,
        SUM(i.monto) AS ingreso_mes,
        SUM(i.horas_trabajadas) AS horas_mes,
        ROUND(SUM(i.monto) / SUM(i.horas_trabajadas), 2) AS valor_hora
    FROM ingresos i
    CROSS JOIN params p
    WHERE i.usuario_id = p.usuario_id
    GROUP BY i.usuario_id, DATE_TRUNC('month', i.fecha)::DATE
),
gastos_filtrados AS (
    SELECT
        g.id,
        g.usuario_id,
        g.fecha,
        DATE_TRUNC('month', g.fecha)::DATE AS mes,
        c.nombre AS categoria,
        mp.nombre AS medio_pago,
        g.descripcion,
        g.monto
    FROM gastos g
    CROSS JOIN params p
    JOIN categorias c ON c.id = g.categoria_id
    JOIN medios_pago mp ON mp.id = g.medio_pago_id
    WHERE g.usuario_id = p.usuario_id
      AND g.fecha BETWEEN p.fecha_desde AND p.fecha_hasta
)
SELECT
    gf.id AS gasto_id,
    gf.fecha,
    gf.categoria,
    gf.medio_pago,
    gf.descripcion,
    gf.monto,
    COALESCE(vh_actual.valor_hora, vh_fallback.valor_hora) AS valor_hora_aplicado,
    ROUND(
        gf.monto / NULLIF(COALESCE(vh_actual.valor_hora, vh_fallback.valor_hora), 0),
        2
    ) AS horas_trabajo,
    (vh_actual.valor_hora IS NULL AND vh_fallback.valor_hora IS NOT NULL) AS es_estimado,
    COALESCE(vh_actual.mes, vh_fallback.mes) AS mes_ingreso_referencia
FROM gastos_filtrados gf
LEFT JOIN valor_hora_mensual vh_actual
  ON vh_actual.usuario_id = gf.usuario_id
 AND vh_actual.mes = gf.mes
LEFT JOIN LATERAL (
    SELECT vh.valor_hora, vh.mes
    FROM valor_hora_mensual vh
    WHERE vh.usuario_id = gf.usuario_id
      AND vh.mes < gf.mes
    ORDER BY vh.mes DESC
    LIMIT 1
) vh_fallback
  ON vh_actual.valor_hora IS NULL
ORDER BY gf.fecha DESC, gf.id DESC;
