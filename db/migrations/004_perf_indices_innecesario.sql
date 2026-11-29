-- Índice parcial para acelerar el conteo móvil de 3 días de gastos innecesarios (racha).

CREATE INDEX IF NOT EXISTS idx_gastos_usuario_innecesario_fecha
    ON gastos (usuario_id, fecha)
    WHERE es_innecesario = TRUE;
