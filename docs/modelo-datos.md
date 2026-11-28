# Modelo de datos

El esquema está diseñado en **tercera forma normal (3FN)** para PostgreSQL 16. Las definiciones DDL se encuentran en [db/schema.sql](../db/schema.sql) y los índices en [db/indexes.sql](../db/indexes.sql).

## Diagrama entidad-relación

```mermaid
erDiagram
    usuarios ||--o{ gastos : registra
    usuarios ||--o{ ingresos : percibe
    usuarios ||--o{ presupuestos : define
    usuarios ||--o{ gastos_fijos_recurrentes : declara
    categorias ||--o{ gastos : clasifica
    categorias ||--o{ presupuestos : limita
    categorias ||--o{ gastos_fijos_recurrentes : agrupa
    medios_pago ||--o{ gastos : utiliza
    medios_pago ||--o{ gastos_fijos_recurrentes : "medio habitual"
    ipc_mensual ||..o{ gastos : "ajusta por mes (DATE_TRUNC)"

    usuarios {
        int id PK
        varchar nombre
        varchar email UK
        varchar password_hash
        varchar auth_provider
        boolean es_demo
        char moneda_base
        numeric horas_semanales
        numeric hormiga_pct_tope
        timestamptz fecha_alta
    }

    categorias {
        int id PK
        varchar nombre UK
        varchar tipo
        boolean prescindible
        boolean activa
    }

    medios_pago {
        int id PK
        varchar nombre UK
        varchar tipo
        boolean activo
    }

    ipc_mensual {
        date mes PK
        numeric indice
        varchar fuente
        timestamptz actualizado_en
    }

    ingresos {
        int id PK
        int usuario_id FK
        numeric monto
        date fecha
        numeric horas_trabajadas
        varchar descripcion
        timestamptz creado_en
    }

    gastos {
        int id PK
        int usuario_id FK
        int categoria_id FK
        int medio_pago_id FK
        numeric monto
        date fecha
        varchar descripcion
        timestamptz creado_en
    }

    presupuestos {
        int id PK
        int usuario_id FK
        int categoria_id FK
        date mes
        numeric monto_tope
    }

    gastos_fijos_recurrentes {
        int id PK
        int usuario_id FK
        int categoria_id FK
        int medio_pago_id FK
        varchar nombre
        numeric monto_estimado
        smallint dia_vencimiento
        boolean activo
        timestamptz creado_en
    }
```

## Diccionario de datos

### `usuarios`
| Columna | Tipo | Restricciones | Descripción |
| --- | --- | --- | --- |
| `id` | `INTEGER` | `PK`, `GENERATED ALWAYS AS IDENTITY` | Identificador único del usuario. |
| `nombre` | `VARCHAR(100)` | `NOT NULL`, no vacío | Nombre visible del usuario. |
| `email` | `VARCHAR(150)` | `UNIQUE`, formato con `@` | Correo opcional para identificar el perfil en el acceso inicial. |
| `moneda_base` | `CHAR(3)` | `NOT NULL`, default `'ARS'`, formato ISO 4217 | Moneda en la que se registran los montos. |
| `horas_semanales` | `NUMERIC(5, 2)` | `NOT NULL`, default `40.00`, `> 0` y `<= 168` | Jornada semanal de referencia configurada en el perfil. |
| `hormiga_pct_tope` | `NUMERIC(4, 2)` | `NOT NULL`, default `2.00`, `> 0` y `<= 20` | Porcentaje del ingreso mensual usado como tope de gasto hormiga. |
| `fecha_alta` | `TIMESTAMPTZ` | `NOT NULL`, default `CURRENT_TIMESTAMP` | Fecha y hora de creación del registro. |

### `categorias`
| Columna | Tipo | Restricciones | Descripción |
| --- | --- | --- | --- |
| `id` | `INTEGER` | `PK`, `GENERATED ALWAYS AS IDENTITY` | Identificador único de categoría. |
| `nombre` | `VARCHAR(80)` | `NOT NULL`, `UNIQUE`, no vacío | Nombre único de la categoría (ej. Alquiler, Supermercado, Delivery). |
| `tipo` | `VARCHAR(10)` | `NOT NULL`, `IN ('fijo', 'variable')` | Naturaleza del gasto respecto a su recurrencia mensual. |
| `prescindible` | `BOOLEAN` | `NOT NULL`, default `FALSE` | Indica si el gasto es evitable. Es independiente de `tipo` (ej. un servicio de streaming es `fijo` y `prescindible`). |
| `activa` | `BOOLEAN` | `NOT NULL`, default `TRUE` | Baja lógica para impedir nuevos gastos sin perder historial. |

### `medios_pago`
| Columna | Tipo | Restricciones | Descripción |
| --- | --- | --- | --- |
| `id` | `INTEGER` | `PK`, `GENERATED ALWAYS AS IDENTITY` | Identificador único del medio de pago. |
| `nombre` | `VARCHAR(80)` | `NOT NULL`, `UNIQUE`, no vacío | Nombre descriptivo (ej. Efectivo, Débito Banco, Mercado Pago). |
| `tipo` | `VARCHAR(20)` | `NOT NULL`, `IN ('efectivo', 'debito', 'credito', 'billetera', 'transferencia')` | Clasificación general del instrumento de pago. |
| `activo` | `BOOLEAN` | `NOT NULL`, default `TRUE` | Baja lógica. |

### `ipc_mensual`
| Columna | Tipo | Restricciones | Descripción |
| --- | --- | --- | --- |
| `mes` | `DATE` | `PK`, primer día del mes | Mes de referencia (siempre día `01`, ej. `2026-01-01`). |
| `indice` | `NUMERIC(12, 4)` | `NOT NULL`, `> 0` | Nivel general del índice acumulado del mes. |
| `fuente` | `VARCHAR(50)` | `NOT NULL`, default `'INDEC'` | Origen del dato cargado. |
| `actualizado_en` | `TIMESTAMPTZ` | `NOT NULL`, default `CURRENT_TIMESTAMP` | Última fecha de actualización del índice. |

### `ingresos`
| Columna | Tipo | Restricciones | Descripción |
| --- | --- | --- | --- |
| `id` | `INTEGER` | `PK`, `GENERATED ALWAYS AS IDENTITY` | Identificador único del ingreso. |
| `usuario_id` | `INTEGER` | `NOT NULL`, `FK -> usuarios(id)` `RESTRICT` | Usuario que percibe el ingreso. |
| `monto` | `NUMERIC(12, 2)` | `NOT NULL`, `> 0` | Monto neto percibido en moneda base. |
| `fecha` | `DATE` | `NOT NULL` | Fecha efectiva de cobro. |
| `horas_trabajadas` | `NUMERIC(6, 2)` | `NOT NULL`, `> 0` y `<= 744` | Horas dedicadas para generar el ingreso (tope físico de un mes de 31 días). |
| `descripcion` | `VARCHAR(200)` | Nullable | Detalle opcional (ej. Sueldo mensual, Proyecto freelance). |
| `creado_en` | `TIMESTAMPTZ` | `NOT NULL`, default `CURRENT_TIMESTAMP` | Marca temporal de carga. |

### `gastos`
| Columna | Tipo | Restricciones | Descripción |
| --- | --- | --- | --- |
| `id` | `INTEGER` | `PK`, `GENERATED ALWAYS AS IDENTITY` | Identificador único del gasto. |
| `usuario_id` | `INTEGER` | `NOT NULL`, `FK -> usuarios(id)` `RESTRICT` | Usuario que realiza el gasto. |
| `categoria_id` | `INTEGER` | `NOT NULL`, `FK -> categorias(id)` `RESTRICT` | Categoría asociada. |
| `medio_pago_id` | `INTEGER` | `NOT NULL`, `FK -> medios_pago(id)` `RESTRICT` | Medio de pago utilizado. |
| `monto` | `NUMERIC(12, 2)` | `NOT NULL`, `> 0` | Importe nominal del gasto. |
| `fecha` | `DATE` | `NOT NULL` | Fecha en la que se realizó el gasto. |
| `descripcion` | `VARCHAR(250)` | Nullable | Detalle libre del gasto. |
| `creado_en` | `TIMESTAMPTZ` | `NOT NULL`, default `CURRENT_TIMESTAMP` | Marca temporal de carga. |

### `presupuestos`
| Columna | Tipo | Restricciones | Descripción |
| --- | --- | --- | --- |
| `id` | `INTEGER` | `PK`, `GENERATED ALWAYS AS IDENTITY` | Identificador único del presupuesto. |
| `usuario_id` | `INTEGER` | `NOT NULL`, `FK -> usuarios(id)` `RESTRICT` | Usuario propietario del presupuesto. |
| `categoria_id` | `INTEGER` | `NOT NULL`, `FK -> categorias(id)` `RESTRICT` | Categoría presupuestada. |
| `mes` | `DATE` | `NOT NULL`, primer día del mes | Mes de vigencia (`YYYY-MM-01`). |
| `monto_tope` | `NUMERIC(12, 2)` | `NOT NULL`, `> 0` | Límite mensual nominal para la categoría. |
| *(clave candidata)* | `UNIQUE` | `(usuario_id, categoria_id, mes)` | Impide definir dos topes distintos para el mismo usuario, categoría y mes. |

## Justificación de normalización (3FN)

1. **1FN (valores atómicos):** cada columna almacena un único valor indivisible; no existen listas ni campos multivaluados.
2. **2FN (dependencia funcional completa):** las tablas de hechos (`gastos`, `ingresos`, `presupuestos`) poseen claves primarias simples (`id`), y las restricciones de negocio compuestas (como `(usuario_id, categoria_id, mes)` en `presupuestos`) se hacen cumplir con `UNIQUE`.
3. **3FN (sin dependencias transitivas ni columnas derivadas redundantes):**
   - `medios_pago` se separa de `gastos` para evitar dependencias transitivas entre el nombre del medio y su tipo, además de impedir duplicados por escritura inconsistente.
   - `gastos` no almacena `mes` ni una referencia directa a `ipc_mensual`, ya que el mes depende funcionalmente de `fecha` y acoplar la clave foránea bloquearía la carga de gastos antes de que se publique el IPC oficial.
   - `ipc_mensual` almacena únicamente `indice` como fuente de verdad; la variación porcentual mensual es un atributo derivado que se calcula dinámicamente con `LAG(indice)` para evitar contradicciones ante actualizaciones.

## Estrategia de índices

PostgreSQL crea índices automáticamente para claves primarias y restricciones `UNIQUE`, pero **no** para claves foráneas ni patrones compuestos de filtrado. Los índices en [db/indexes.sql](../db/indexes.sql) cubren las consultas principales:

- `idx_gastos_usuario_fecha (usuario_id, fecha)`: acelera filtros por usuario y rango de fechas, proyecciones mensuales y cálculo de rachas.
- `idx_gastos_usuario_categoria_fecha (usuario_id, categoria_id, fecha) INCLUDE (monto)`: índice *covering* que habilita *Index-Only Scans* en anomalías por categoría, presupuestos y gasto hormiga.
- `idx_gastos_medio_pago (medio_pago_id)`: evita escaneos completos al validar `ON DELETE RESTRICT` y en reportes por instrumento de pago.
- `idx_ingresos_usuario_fecha (usuario_id, fecha) INCLUDE (monto, horas_trabajadas)`: optimiza el cálculo del valor hora mensual y su fallback con `LATERAL JOIN`.
- `idx_presupuestos_usuario_mes (usuario_id, mes)`: resuelve la carga de todos los presupuestos de un usuario para un mes dado sin depender de `categoria_id` como segunda columna.
