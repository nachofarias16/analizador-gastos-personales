-- Datos ficticios reproducibles para 6 meses (junio a noviembre 2026).
-- Pensados para ejercitar las 8 métricas analíticas, alertas y casos borde.

BEGIN;

-- Limpieza controlada para permitir re-ejecución determinística del seed.
TRUNCATE TABLE gastos_fijos_recurrentes, presupuestos, gastos, ingresos, medios_pago, categorias, usuarios
    RESTART IDENTITY CASCADE;

INSERT INTO usuarios (nombre, email, auth_provider, es_demo, moneda_base, horas_semanales, hormiga_pct_tope) VALUES
    ('Martín Gómez', 'martin@demo.local', 'demo', TRUE, 'ARS', 40.00, 2.00),
    ('Lucía Fernández', 'lucia@demo.local', 'demo', TRUE, 'ARS', 40.00, 2.00);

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
    ('Indumentaria',              'variable', TRUE,  TRUE),
    ('TV por cable',              'fijo',     TRUE,  FALSE);

INSERT INTO medios_pago (nombre, tipo, activo) VALUES
    ('Efectivo',               'efectivo',      TRUE),
    ('Débito Banco Galicia',   'debito',        TRUE),
    ('Crédito Visa',           'credito',       TRUE),
    ('Mercado Pago',           'billetera',     TRUE),
    ('MODO',                   'billetera',     TRUE),
    ('Transferencia bancaria', 'transferencia', TRUE);

-- Ingresos de Martín (junio a noviembre 2026, con ajuste salarial progresivo e ingresos freelance).
INSERT INTO ingresos (usuario_id, monto, fecha, horas_trabajadas, descripcion) VALUES
    (1, 1350000.00, '2026-06-03', 160.00, 'Sueldo mensual'),
    (1,  180000.00, '2026-06-18',  20.00, 'Consultoría freelance'),
    (1, 1390000.00, '2026-07-03', 160.00, 'Sueldo mensual'),
    (1, 1430000.00, '2026-08-03', 160.00, 'Sueldo mensual'),
    (1,  220000.00, '2026-08-21',  22.00, 'Soporte técnico extra'),
    (1, 1470000.00, '2026-09-03', 160.00, 'Sueldo mensual'),
    (1, 1510000.00, '2026-10-02', 160.00, 'Sueldo mensual'),
    (1, 1550000.00, '2026-11-03', 160.00, 'Sueldo mensual');

-- Ingresos de Lucía (junio a octubre 2026; noviembre queda sin ingreso para probar fallback estimado).
INSERT INTO ingresos (usuario_id, monto, fecha, horas_trabajadas, descripcion) VALUES
    (2, 1100000.00, '2026-06-04', 160.00, 'Sueldo mensual'),
    (2, 1135000.00, '2026-07-03', 160.00, 'Sueldo mensual'),
    (2, 1165000.00, '2026-08-04', 160.00, 'Sueldo mensual'),
    (2, 1200000.00, '2026-09-04', 160.00, 'Sueldo mensual'),
    (2, 1230000.00, '2026-10-05', 160.00, 'Sueldo mensual');

-- Generación determinística de gastos para Martín (6 meses).
DO $$
DECLARE
    v_mes DATE;
    v_idx INT := 0;
    v_factor NUMERIC;
    v_dia DATE;
    v_dow INT;
    v_dom INT;
    v_en_racha BOOLEAN;
    v_cat_alquiler INT;
    v_cat_expensas INT;
    v_cat_internet INT;
    v_cat_transporte INT;
    v_cat_super INT;
    v_cat_salud INT;
    v_cat_streaming INT;
    v_cat_gimnasio INT;
    v_cat_cafe INT;
    v_cat_delivery INT;
    v_cat_salidas INT;
    v_cat_indumentaria INT;
    v_cat_cable INT;
    v_mp_efectivo INT;
    v_mp_debito INT;
    v_mp_credito INT;
    v_mp_mp INT;
    v_mp_modo INT;
    v_mp_transf INT;
BEGIN
    PERFORM setseed(0.42);

    SELECT id INTO v_cat_alquiler     FROM categorias WHERE nombre = 'Alquiler';
    SELECT id INTO v_cat_expensas     FROM categorias WHERE nombre = 'Expensas y servicios';
    SELECT id INTO v_cat_internet     FROM categorias WHERE nombre = 'Internet y celular';
    SELECT id INTO v_cat_transporte   FROM categorias WHERE nombre = 'Transporte';
    SELECT id INTO v_cat_super        FROM categorias WHERE nombre = 'Supermercado';
    SELECT id INTO v_cat_salud        FROM categorias WHERE nombre = 'Salud y farmacia';
    SELECT id INTO v_cat_streaming    FROM categorias WHERE nombre = 'Streaming y suscripciones';
    SELECT id INTO v_cat_gimnasio     FROM categorias WHERE nombre = 'Gimnasio';
    SELECT id INTO v_cat_cafe         FROM categorias WHERE nombre = 'Café y kiosco';
    SELECT id INTO v_cat_delivery     FROM categorias WHERE nombre = 'Delivery';
    SELECT id INTO v_cat_salidas      FROM categorias WHERE nombre = 'Salidas y restaurantes';
    SELECT id INTO v_cat_indumentaria FROM categorias WHERE nombre = 'Indumentaria';
    SELECT id INTO v_cat_cable        FROM categorias WHERE nombre = 'TV por cable';

    SELECT id INTO v_mp_efectivo FROM medios_pago WHERE nombre = 'Efectivo';
    SELECT id INTO v_mp_debito   FROM medios_pago WHERE nombre = 'Débito Banco Galicia';
    SELECT id INTO v_mp_credito  FROM medios_pago WHERE nombre = 'Crédito Visa';
    SELECT id INTO v_mp_mp       FROM medios_pago WHERE nombre = 'Mercado Pago';
    SELECT id INTO v_mp_modo     FROM medios_pago WHERE nombre = 'MODO';
    SELECT id INTO v_mp_transf   FROM medios_pago WHERE nombre = 'Transferencia bancaria';

    -- Registro histórico en categoría luego desactivada (valida baja lógica).
    INSERT INTO gastos (usuario_id, categoria_id, medio_pago_id, monto, fecha, descripcion)
    VALUES (1, v_cat_cable, v_mp_debito, 32000.00, '2026-06-08', 'Última factura antes de dar de baja');

    FOR v_mes IN
        SELECT generate_series(DATE '2026-06-01', DATE '2026-11-01', INTERVAL '1 month')::DATE
    LOOP
        v_factor := 1 + (v_idx * 0.028);

        -- Gastos fijos mensuales (primeros días del mes).
        INSERT INTO gastos (usuario_id, categoria_id, medio_pago_id, monto, fecha, descripcion) VALUES
            (1, v_cat_alquiler,  v_mp_transf,  ROUND(450000 * v_factor, 2), v_mes + 4, 'Alquiler departamento'),
            (1, v_cat_expensas,  v_mp_transf,  ROUND(112000 * v_factor, 2), v_mes + 6, 'Expensas, luz y gas'),
            (1, v_cat_internet,  v_mp_debito,  ROUND( 42000 * v_factor, 2), v_mes + 7, 'Fibra óptica y línea móvil'),
            (1, v_cat_streaming, v_mp_credito, ROUND( 23500 * v_factor, 2), v_mes + 2, 'Suscripciones mensuales'),
            (1, v_cat_gimnasio,  v_mp_debito,  ROUND( 36000 * v_factor, 2), v_mes + 3, 'Cuota mensual gimnasio');

        -- Compra mensual de salud / farmacia habitual.
        INSERT INTO gastos (usuario_id, categoria_id, medio_pago_id, monto, fecha, descripcion)
        VALUES (
            1, v_cat_salud, v_mp_debito,
            ROUND(((18000 + random() * 14000) * v_factor)::NUMERIC, 2),
            v_mes + 11, 'Farmacia'
        );

        -- Gastos diarios variables a lo largo del mes (hasta 2026-11-28 para simular mes en curso).
        FOR v_dia IN
            SELECT generate_series(
                v_mes,
                LEAST((v_mes + INTERVAL '1 month - 1 day')::DATE, DATE '2026-11-28'),
                INTERVAL '1 day'
            )::DATE
        LOOP
            v_dow := EXTRACT(ISODOW FROM v_dia); -- 1=Lunes .. 7=Domingo
            v_dom := EXTRACT(DAY FROM v_dia);

            -- Ventanas limpias sin gastos prescindibles para ejercitar rachas (RF-11):
            -- Mejor racha histórica: 10 días en septiembre (10 al 19).
            -- Racha actual: últimos 4 días de noviembre (25 al 28).
            v_en_racha := (v_dia BETWEEN DATE '2026-09-10' AND DATE '2026-09-19')
                       OR (v_dia BETWEEN DATE '2026-11-25' AND DATE '2026-11-28');

            -- Transporte en días hábiles (~70% de los días).
            IF v_dow <= 5 AND random() < 0.70 THEN
                INSERT INTO gastos (usuario_id, categoria_id, medio_pago_id, monto, fecha, descripcion)
                VALUES (
                    1, v_cat_transporte, v_mp_mp,
                    ROUND(((2600 + random() * 2400) * v_factor)::NUMERIC, 2),
                    v_dia, 'Carga SUBE / viaje'
                );
            END IF;

            -- Supermercado: compras más grandes en la semana posterior al cobro (días 4 a 10).
            IF v_dom IN (5, 9, 15, 21, 26) THEN
                INSERT INTO gastos (usuario_id, categoria_id, medio_pago_id, monto, fecha, descripcion)
                VALUES (
                    1, v_cat_super,
                    CASE WHEN random() < 0.55 THEN v_mp_debito ELSE v_mp_modo END,
                    ROUND(((
                        CASE WHEN v_dom <= 10 THEN 58000 + random() * 22000
                             WHEN v_dom >= 24 THEN 28000 + random() * 14000
                             ELSE 42000 + random() * 18000
                        END
                    ) * v_factor)::NUMERIC, 2),
                    v_dia, 'Compra supermercado'
                );
            END IF;

            -- Gastos prescindibles (omitidos en las ventanas de racha limpia).
            IF NOT v_en_racha THEN
                -- Café y kiosco: alta frecuencia y monto bajo (gasto hormiga).
                IF v_dow <= 5 AND random() < 0.55 THEN
                    INSERT INTO gastos (usuario_id, categoria_id, medio_pago_id, monto, fecha, descripcion)
                    VALUES (
                        1, v_cat_cafe,
                        CASE WHEN random() < 0.65 THEN v_mp_mp ELSE v_mp_efectivo END,
                        ROUND(((4200 + random() * 5800) * v_factor)::NUMERIC, 2),
                        v_dia,
                        CASE WHEN random() < 0.5 THEN 'Café al paso' ELSE 'Kiosco' END
                    );
                END IF;

                -- Delivery: frecuente jueves a domingo, monto bajo-medio (gasto hormiga).
                IF v_dow >= 4 AND random() < 0.48 THEN
                    INSERT INTO gastos (usuario_id, categoria_id, medio_pago_id, monto, fecha, descripcion)
                    VALUES (
                        1, v_cat_delivery, v_mp_mp,
                        ROUND(((13500 + random() * 8500) * v_factor)::NUMERIC, 2),
                        v_dia, 'Pedido delivery'
                    );
                END IF;

                -- Salidas y restaurantes: viernes/sábado, más intenso en semana post-cobro.
                IF v_dow IN (5, 6) AND random() < (CASE WHEN v_dom <= 12 THEN 0.72 ELSE 0.35 END) THEN
                    INSERT INTO gastos (usuario_id, categoria_id, medio_pago_id, monto, fecha, descripcion)
                    VALUES (
                        1, v_cat_salidas, v_mp_credito,
                        ROUND(((28000 + random() * 26000) * v_factor)::NUMERIC, 2),
                        v_dia, 'Cena / salida'
                    );
                END IF;
            END IF;
        END LOOP;

        -- Compra puntual de indumentaria en meses pares.
        IF v_idx IN (0, 2, 4) THEN
            INSERT INTO gastos (usuario_id, categoria_id, medio_pago_id, monto, fecha, descripcion)
            VALUES (
                1, v_cat_indumentaria, v_mp_credito,
                ROUND(((55000 + random() * 20000) * v_factor)::NUMERIC, 2),
                v_mes + 13, 'Ropa de temporada'
            );
        END IF;

        v_idx := v_idx + 1;
    END LOOP;

    -- Gastos anómalos intencionales (z-score > 2 respecto del promedio de su categoría).
    INSERT INTO gastos (usuario_id, categoria_id, medio_pago_id, monto, fecha, descripcion) VALUES
        (1, v_cat_super,        v_mp_credito, 265000.00, '2026-10-08', 'Compra mayorista trimestral'),
        (1, v_cat_salud,        v_mp_credito, 210000.00, '2026-08-19', 'Tratamiento odontológico'),
        (1, v_cat_salidas,      v_mp_credito, 185000.00, '2026-11-14', 'Cena aniversario');

    -- Datos reducidos de Lucía (usuario 2) incluyendo gastos de noviembre sin ingreso cargado.
    INSERT INTO gastos (usuario_id, categoria_id, medio_pago_id, monto, fecha, descripcion) VALUES
        (2, v_cat_alquiler,   v_mp_transf,  420000.00, '2026-10-05', 'Alquiler octubre'),
        (2, v_cat_super,      v_mp_debito,   64000.00, '2026-10-10', 'Supermercado'),
        (2, v_cat_cafe,       v_mp_mp,        6800.00, '2026-10-14', 'Café'),
        (2, v_cat_alquiler,   v_mp_transf,  435000.00, '2026-11-05', 'Alquiler noviembre'),
        (2, v_cat_expensas,   v_mp_transf,   98000.00, '2026-11-07', 'Expensas noviembre'),
        (2, v_cat_super,      v_mp_modo,     72500.00, '2026-11-11', 'Compra semanal'),
        (2, v_cat_delivery,   v_mp_mp,       19500.00, '2026-11-15', 'Delivery cena'),
        (2, v_cat_cafe,       v_mp_mp,        7200.00, '2026-11-18', 'Kiosco y café');

    -- Presupuestos mensuales de Martín para octubre y noviembre 2026 (incluye alertas >=80% y >=100%).
    INSERT INTO presupuestos (usuario_id, categoria_id, mes, monto_tope) VALUES
        (1, v_cat_super,    '2026-10-01', 350000.00),
        (1, v_cat_delivery, '2026-10-01', 120000.00),
        (1, v_cat_salidas,  '2026-10-01', 180000.00),
        (1, v_cat_cafe,     '2026-10-01',  90000.00),
        (1, v_cat_super,    '2026-11-01', 280000.00),
        (1, v_cat_delivery, '2026-11-01', 110000.00),
        (1, v_cat_salidas,  '2026-11-01', 220000.00),
        (1, v_cat_cafe,     '2026-11-01',  85000.00),
        (1, v_cat_transporte, '2026-11-01', 80000.00);

    -- Compromisos fijos recurrentes declarados por usuario (v2).
    INSERT INTO gastos_fijos_recurrentes (usuario_id, categoria_id, medio_pago_id, nombre, monto_estimado, dia_vencimiento) VALUES
        (1, v_cat_alquiler,  v_mp_transf,  'Alquiler departamento',      510000.00,  5),
        (1, v_cat_expensas,  v_mp_transf,  'Expensas, luz y gas',        125000.00,  7),
        (1, v_cat_internet,  v_mp_debito,  'Internet y celular',          47000.00,  8),
        (1, v_cat_streaming, v_mp_credito, 'Suscripciones streaming',     26500.00,  3),
        (1, v_cat_gimnasio,  v_mp_debito,  'Cuota gimnasio',              40500.00,  4),
        (2, v_cat_alquiler,  v_mp_transf,  'Alquiler departamento',      435000.00,  5),
        (2, v_cat_expensas,  v_mp_transf,  'Expensas y servicios',        98000.00,  7),
        (2, v_cat_internet,  v_mp_debito,  'Internet hogar',              39000.00, 10);
END $$;

COMMIT;
