-- Índices diseñados para los patrones de consulta analíticos del sistema.

CREATE INDEX idx_gastos_usuario_fecha
    ON gastos (usuario_id, fecha);

CREATE INDEX idx_gastos_usuario_categoria_fecha
    ON gastos (usuario_id, categoria_id, fecha)
    INCLUDE (monto);

CREATE INDEX idx_gastos_medio_pago
    ON gastos (medio_pago_id);

CREATE INDEX idx_ingresos_usuario_fecha
    ON ingresos (usuario_id, fecha)
    INCLUDE (monto, horas_trabajadas);

CREATE INDEX idx_presupuestos_usuario_mes
    ON presupuestos (usuario_id, mes);

CREATE INDEX idx_fijos_recurrentes_usuario_activos
    ON gastos_fijos_recurrentes (usuario_id, dia_vencimiento)
    WHERE activo = TRUE;

CREATE INDEX idx_gastos_usuario_innecesario_fecha
    ON gastos (usuario_id, fecha)
    WHERE es_innecesario = TRUE;
