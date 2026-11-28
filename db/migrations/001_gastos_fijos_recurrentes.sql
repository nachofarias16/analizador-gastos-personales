-- Migración v2: tabla de gastos fijos recurrentes por usuario e índice parcial activo.

CREATE TABLE IF NOT EXISTS gastos_fijos_recurrentes (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE RESTRICT,
    categoria_id INTEGER NOT NULL REFERENCES categorias(id) ON DELETE RESTRICT,
    medio_pago_id INTEGER NOT NULL REFERENCES medios_pago(id) ON DELETE RESTRICT,
    nombre VARCHAR(120) NOT NULL CHECK (CHAR_LENGTH(TRIM(nombre)) > 0),
    monto_estimado NUMERIC(12, 2) NOT NULL CHECK (monto_estimado > 0),
    dia_vencimiento SMALLINT NOT NULL DEFAULT 10 CHECK (dia_vencimiento BETWEEN 1 AND 31),
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    creado_en TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (usuario_id, nombre)
);

CREATE INDEX IF NOT EXISTS idx_fijos_recurrentes_usuario_activos
    ON gastos_fijos_recurrentes (usuario_id, dia_vencimiento)
    WHERE activo = TRUE;
