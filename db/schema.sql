-- Esquema relacional en tercera forma normal (3FN) para PostgreSQL 16.

CREATE TABLE usuarios (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL CHECK (CHAR_LENGTH(TRIM(nombre)) > 0),
    email VARCHAR(150) UNIQUE CHECK (email IS NULL OR POSITION('@' IN email) > 1),
    password_hash VARCHAR(255),
    auth_provider VARCHAR(20) NOT NULL DEFAULT 'local' CHECK (auth_provider IN ('local', 'google', 'demo')),
    es_demo BOOLEAN NOT NULL DEFAULT FALSE,
    moneda_base CHAR(3) NOT NULL DEFAULT 'ARS' CHECK (moneda_base ~ '^[A-Z]{3}$'),
    horas_semanales NUMERIC(5, 2) NOT NULL DEFAULT 40.00 CHECK (horas_semanales > 0 AND horas_semanales <= 168),
    hormiga_pct_tope NUMERIC(4, 2) NOT NULL DEFAULT 2.00 CHECK (hormiga_pct_tope > 0 AND hormiga_pct_tope <= 20),
    fecha_alta TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE categorias (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nombre VARCHAR(80) NOT NULL UNIQUE CHECK (CHAR_LENGTH(TRIM(nombre)) > 0),
    tipo VARCHAR(10) NOT NULL CHECK (tipo IN ('fijo', 'variable')),
    prescindible BOOLEAN NOT NULL DEFAULT FALSE,
    activa BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE medios_pago (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nombre VARCHAR(80) NOT NULL UNIQUE CHECK (CHAR_LENGTH(TRIM(nombre)) > 0),
    tipo VARCHAR(20) NOT NULL CHECK (tipo IN ('efectivo', 'debito', 'credito', 'billetera', 'transferencia')),
    activo BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE ipc_mensual (
    mes DATE PRIMARY KEY CHECK (mes = DATE_TRUNC('month', mes)::DATE),
    indice NUMERIC(12, 4) NOT NULL CHECK (indice > 0),
    fuente VARCHAR(50) NOT NULL DEFAULT 'INDEC',
    actualizado_en TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE ingresos (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE RESTRICT,
    monto NUMERIC(12, 2) NOT NULL CHECK (monto > 0),
    fecha DATE NOT NULL,
    horas_trabajadas NUMERIC(6, 2) NOT NULL CHECK (horas_trabajadas > 0 AND horas_trabajadas <= 744),
    descripcion VARCHAR(200),
    creado_en TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE gastos (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE RESTRICT,
    categoria_id INTEGER NOT NULL REFERENCES categorias(id) ON DELETE RESTRICT,
    medio_pago_id INTEGER NOT NULL REFERENCES medios_pago(id) ON DELETE RESTRICT,
    monto NUMERIC(12, 2) NOT NULL CHECK (monto > 0),
    fecha DATE NOT NULL,
    descripcion VARCHAR(250),
    es_innecesario BOOLEAN NOT NULL DEFAULT FALSE,
    creado_en TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE presupuestos (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE RESTRICT,
    categoria_id INTEGER NOT NULL REFERENCES categorias(id) ON DELETE RESTRICT,
    mes DATE NOT NULL CHECK (mes = DATE_TRUNC('month', mes)::DATE),
    monto_tope NUMERIC(12, 2) NOT NULL CHECK (monto_tope > 0),
    UNIQUE (usuario_id, categoria_id, mes)
);

CREATE TABLE gastos_fijos_recurrentes (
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
