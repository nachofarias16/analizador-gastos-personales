-- Genera 50.000 gastos sintéticos (10 usuarios x 5.000 gastos en 24 meses) para validar RNF-03.
-- Advertencia: trunca las tablas de prueba; recargar db/seeds/ al finalizar el benchmark.

BEGIN;

TRUNCATE TABLE presupuestos, gastos, ingresos, medios_pago, categorias, usuarios, ipc_mensual
    RESTART IDENTITY CASCADE;

INSERT INTO ipc_mensual (mes, indice, fuente)
SELECT
    gs::DATE AS mes,
    ROUND((4800 * POWER(1.028, ROW_NUMBER() OVER (ORDER BY gs) - 1))::NUMERIC, 4) AS indice,
    'Serie sintética benchmark'
FROM generate_series(DATE '2024-12-01', DATE '2026-11-01', INTERVAL '1 month') AS gs;

INSERT INTO usuarios (nombre, email, moneda_base, horas_semanales, hormiga_pct_tope)
SELECT
    'Usuario Benchmark ' || i,
    'bench' || i || '@demo.local',
    'ARS',
    40.00,
    2.00
FROM generate_series(1, 10) AS i;

INSERT INTO categorias (nombre, tipo, prescindible, activa) VALUES
    ('Alquiler',                  'fijo',     FALSE, TRUE),
    ('Expensas y servicios',      'fijo',     FALSE, TRUE),
    ('Internet y celular',        'fijo',     FALSE, TRUE),
    ('Transporte',                'variable', FALSE, TRUE),
    ('Supermercado',              'variable', FALSE, TRUE),
    ('Salud y farmacia',          'variable', FALSE, TRUE),
    ('Streaming y suscripciones', 'fijo',     TRUE,  TRUE),
    ('Gimnasio',                  'fijo',     TRUE,  TRUE),
    ('Café y kiosco',             'variable', TRUE,  TRUE),
    ('Delivery',                  'variable', TRUE,  TRUE),
    ('Salidas y restaurantes',    'variable', TRUE,  TRUE),
    ('Indumentaria',              'variable', TRUE,  TRUE);

INSERT INTO medios_pago (nombre, tipo, activo) VALUES
    ('Efectivo',               'efectivo',      TRUE),
    ('Débito Banco Galicia',   'debito',        TRUE),
    ('Crédito Visa',           'credito',       TRUE),
    ('Mercado Pago',           'billetera',     TRUE),
    ('MODO',                   'billetera',     TRUE),
    ('Transferencia bancaria', 'transferencia', TRUE);

INSERT INTO ingresos (usuario_id, monto, fecha, horas_trabajadas, descripcion)
SELECT
    u.id,
    ROUND((1200000 + (u.id * 45000) + (EXTRACT(MONTH FROM m)::INT * 12000))::NUMERIC, 2),
    (m::DATE + 2),
    160.00,
    'Sueldo mensual'
FROM usuarios u
CROSS JOIN generate_series(DATE '2025-01-01', DATE '2026-11-01', INTERVAL '1 month') AS m;

INSERT INTO presupuestos (usuario_id, categoria_id, mes, monto_tope)
SELECT
    u.id,
    c.id,
    DATE '2026-11-01',
    180000.00
FROM usuarios u
CROSS JOIN categorias c
WHERE c.id IN (4, 5, 9, 10, 11);

SELECT setseed(0.42);

INSERT INTO gastos (usuario_id, categoria_id, medio_pago_id, monto, fecha, descripcion)
SELECT
    ((g - 1) % 10) + 1 AS usuario_id,
    ((g - 1) % 12) + 1 AS categoria_id,
    ((g - 1) % 6) + 1 AS medio_pago_id,
    ROUND((3500 + random() * 95000)::NUMERIC, 2) AS monto,
    DATE '2025-01-01' + ((random() * 696)::INT) AS fecha,
    'Gasto benchmark #' || g
FROM generate_series(1, 50000) AS g;

COMMIT;

ANALYZE;
