# Platapp — Analizador de gastos personales

> **Demo en vivo:** https://platapp.streamlit.app/ *(desplegada en Streamlit Community Cloud + Neon PostgreSQL 16)*

**Platapp** es un sistema de finanzas personales en pesos argentinos (ARS) pensado para contextos inflacionarios. Además de registrar ingresos, gastos, compromisos fijos y presupuestos, resuelve **diez consultas analíticas en SQL** sobre PostgreSQL 16 y sincroniza automáticamente el **IPC oficial del INDEC** desde la API pública de `datos.gob.ar`.

El proyecto combina **análisis de sistemas**, **modelado relacional en 3FN**, **SQL analítico avanzado**, **benchmark real sobre 50.000 registros**, **optimización de latencia en la nube** y decisiones de **UX fintech** pensadas para personas no técnicas.

---

## Capturas de la aplicación

### Inicio: disponible real, fijos pendientes y racha
Pantalla principal sobria (*revelación progresiva*): plata disponible después de reservar compromisos fijos, un único botón primario `+ Nuevo gasto`, racha visual progresiva sin gastos prescindibles (hasta el nivel violeta al mes), últimos gastos expresados en horas de trabajo y límites del mes. Incluye un recorrido guiado interactivo con spotlight difuminado para usuarios nuevos.

![Vista de inicio en Platapp](screenshots/01_inicio.png)

### Estadísticas con IPC oficial del INDEC y gasto hormiga
Accesibles a un clic desde la barra superior: evolución del gasto nominal frente al gasto real ajustado por IPC oficial, proporción de gastos fijos sobre el ingreso, límite interactivo de gasto hormiga con su equivalente en pesos en tiempo real, días pico, efecto día de cobro y alertas de compras atípicas.

![Inflación real del INDEC y estructura fijos vs. variables](screenshots/02_estadisticas_ipc.png)

![Gasto hormiga interactivo y hábitos](screenshots/03_gasto_hormiga.png)

### Movimientos y edición directa de gastos fijos
Historial unificado de ingresos y gastos con búsqueda y filtros, importación CSV validada fila por fila y administración de gastos fijos recurrentes editables en un clic.

![Gestión de gastos fijos recurrentes](screenshots/04_movimientos_fijos.png)

---

## Decisiones de diseño y arquitectura

Las **10 decisiones técnicas y de producto** (contexto, alternativas descartadas y consecuencias) están documentadas en formato ADR en [docs/decisiones.md](docs/decisiones.md):

| ADR | Decisión | Motivo |
| --- | --- | --- |
| **ADR-001** | PostgreSQL 16 + Docker Compose | Funciones de ventana nativas, `STDDEV_SAMP`, `LATERAL` y entorno 100% reproducible. |
| **ADR-002** | `NUMERIC(12, 2)` y `NUMERIC(12, 4)` en lugar de `FLOAT` | Evita errores binarios IEEE 754 en sumas monetarias e índices. |
| **ADR-003** | `medios_pago` normalizado, baja lógica (`activa`) y sin columna `variacion_mensual` en `ipc_mensual` | Mantiene 3FN estricta, preserva el historial contable (`ON DELETE RESTRICT`) y deriva la variación con `LAG(indice)`. |
| **ADR-004** | Gasto hormiga relativo al ingreso mensual (default 2%) + filtro `prescindible = TRUE` | No queda obsoleto con la inflación y evita marcar consumos esenciales como transporte laboral. |
| **ADR-005** | Fallback de valor hora con `LATERAL JOIN` y bandera `es_estimado` | Permite medir compras en horas desde el día 1 del mes antes de cobrar, informando la referencia usada. |
| **ADR-006** | Sin clave foránea de `gastos` a `ipc_mensual` (enlace por `DATE_TRUNC`) | Permite cargar gastos del mes en curso antes de que el INDEC publique el dato oficial. |
| **ADR-007** | Onboarding modal por pasos y revelación progresiva en el inicio | Oculta la jerga estadística en el uso cotidiano manteniendo el análisis completo a un clic. |
| **ADR-008** | Tabla `gastos_fijos_recurrentes` con índice parcial y estimación por historial + IPC | Descuenta compromisos fijos desde el día 1 y autoajusta montos pendientes según pagos previos. |
| **ADR-009** | Conexión compartida reutilizable + `@st.cache_data` con invalidación en escrituras | Elimina el handshake TLS por consulta contra Neon en AWS, bajando tiempos de lectura de ~340 ms a ~1,3 ms en caché. |
| **ADR-010** | Sincronización automática del IPC oficial (`datos.gob.ar`), edición inline y diseño editorial fintech | Reemplaza la carga manual de inflación, permite editar fijos en 1 clic y sustituye botones `?` por subtítulos dinámicos basados en los datos reales. |
| **ADR-011** | Autenticación privada (`scrypt` + Google OIDC) y aislamiento estricto de cuentas demo | Permite uso real privado en producción sin exponer perfiles reales al modo demo del portfolio ([guía Google OAuth](docs/auth-google.md)). |

---

## Modelo de datos (3FN)

Esquema completo en [db/schema.sql](db/schema.sql), migración v2 en [db/migrations/001_gastos_fijos_recurrentes.sql](db/migrations/001_gastos_fijos_recurrentes.sql), índices (incluyendo *covering indexes* e índice parcial) en [db/indexes.sql](db/indexes.sql) y diccionario en [docs/modelo-datos.md](docs/modelo-datos.md).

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

---

## Consultas analíticas SQL

Las 10 consultas viven en [queries/](queries/) y se ejecutan igual desde `psql` que desde Python mediante `current_setting('app.*', true)` y `set_config` (sin duplicar SQL). Detalle en [docs/consultas.md](docs/consultas.md):

| # | Consulta | Qué resuelve | Técnicas SQL aplicadas |
| --- | --- | --- | --- |
| 01 | [01_gasto_real_vs_nominal.sql](queries/01_gasto_real_vs_nominal.sql) | Gasto nominal vs. real ajustado a pesos del último IPC oficial | CTEs, `DATE_TRUNC`, `FIRST_VALUE`, `LAG`, `LEFT JOIN` con fallback |
| 02 | [02_costo_horas_trabajo.sql](queries/02_costo_horas_trabajo.sql) | Costo de cada compra en horas de trabajo con fallback | `LEFT JOIN LATERAL`, `COALESCE`, bandera `es_estimado` |
| 03 | [03_gasto_hormiga.sql](queries/03_gasto_hormiga.sql) | Compras chicas prescindibles repetidas y proyección anual | Umbral relativo parametrizable, `HAVING`, `SUM() OVER` |
| 04 | [04_dia_semana_y_momento_mes.sql](queries/04_dia_semana_y_momento_mes.sql) | Gasto por día de la semana y semana post-cobro vs. fin de mes | `EXTRACT(ISODOW)`, anclaje a `MIN(ingresos.fecha)`, `UNION ALL` |
| 05 | [05_racha_sin_prescindibles.sql](queries/05_racha_sin_prescindibles.sql) | Racha actual y mejor racha histórica sin prescindibles | `generate_series`, `ROW_NUMBER`, *gaps and islands*, `BOOL_OR` |
| 06 | [06_fijos_vs_variables.sql](queries/06_fijos_vs_variables.sql) | Proporción de ingreso comprometida en fijos y variables | `SUM(...) FILTER (WHERE ...)`, `FULL OUTER JOIN` |
| 07 | [07_proyeccion_fin_de_mes.sql](queries/07_proyeccion_fin_de_mes.sql) | Proyección de cierre con fijos pendientes estimados y ritmo variable | Suma acumulada con ventana, separación fijos/variables |
| 08 | [08_gastos_anomalos.sql](queries/08_gastos_anomalos.sql) | Detección de compras atípicas por categoría | `AVG() OVER`, `STDDEV_SAMP() OVER`, z-score con muestra mínima |
| 09 | [09_alertas_presupuesto.sql](queries/09_alertas_presupuesto.sql) | Semáforo mensual de presupuestos (≥ 80% / ≥ 100%) | Agregación mensual y clasificación por umbrales |
| 10 | [10_fijos_recurrentes_estimados.sql](queries/10_fijos_recurrentes_estimados.sql) | Compromisos fijos pendientes con estimación automática por historial e IPC | `ROW_NUMBER`, `FILTER`, factor IPC, `origen_estimacion` |

---

## Rendimiento (benchmark con 50.000 registros)

Para validar **RNF-03** (< 2 segundos sobre 50.000 gastos), se generó un dataset reproducible ([db/benchmark/01_generar_50k.sql](db/benchmark/01_generar_50k.sql)) y se midió `EXPLAIN (ANALYZE, BUFFERS)` en PostgreSQL 16 antes y después de aplicar [db/indexes.sql](db/indexes.sql). Detalle completo en [docs/benchmark.md](docs/benchmark.md):

| Consulta | Sin índices | Con índices | Resultado |
| --- | ---: | ---: | --- |
| `01_gasto_real_vs_nominal.sql` | 45,14 ms | **5,50 ms** | 8,2x más rápida |
| `02_costo_horas_trabajo.sql` | 89,03 ms | **99,01 ms** | Dominada por ordenamiento de 5.000 filas detalladas |
| `03_gasto_hormiga.sql` | 37,59 ms | **27,80 ms** | 1,4x más rápida |
| `04_dia_semana_y_momento_mes.sql` | 23,96 ms | **15,17 ms** | 1,6x más rápida |
| `05_racha_sin_prescindibles.sql` | 53,28 ms | **7,48 ms** | 7,1x más rápida |
| `06_fijos_vs_variables.sql` | 15,52 ms | **7,83 ms** | 2,0x más rápida |
| `07_proyeccion_fin_de_mes.sql` | 39,46 ms | **7,91 ms** | 5,0x más rápida |
| `08_gastos_anomalos.sql` | 21,86 ms | **13,58 ms** | 1,6x más rápida |
| `09_alertas_presupuesto.sql` | 9,14 ms | **1,60 ms** | 5,7x más rápida |

Todas las consultas resuelven en menos de **100 ms** (20 veces por debajo del umbral de 2.000 ms).

---

## Inicio rápido

### Ejecución local con Docker

```bash
git clone https://github.com/nachofarias16/analizador-gastos-personales.git
cd analizador-gastos-personales
cp .env.example .env
docker compose up -d --build
```

- **Aplicación web:** `http://localhost:8501`
- **PostgreSQL 16:** `localhost:5432`

En el primer arranque con volumen limpio, PostgreSQL crea automáticamente el esquema, los índices y 6 meses de datos ficticios determinísticos (*Martín Gómez* y *Lucía Fernández*), y la aplicación sincroniza los últimos 18 meses del IPC oficial del INDEC desde `datos.gob.ar`.

### Despliegue gratuito en la nube (Neon + Streamlit Community Cloud)

La aplicación detecta `DATABASE_URL` (vía variables de entorno o `st.secrets`) e inicializa automáticamente una base vacía al primer arranque. Guía completa en [docs/deploy.md](docs/deploy.md).

### Ejecutar una consulta SQL directamente

```bash
docker exec -i gastos_postgres psql -U postgres -d gastos_personales < queries/01_gasto_real_vs_nominal.sql
```

### Recargar datos de prueba manualmente (compatible con UTF-8 en Windows y Linux)

```bash
docker cp db/seeds/01_ipc_mensual.sql gastos_postgres:/tmp/01_ipc_mensual.sql
docker cp db/seeds/02_datos_prueba.sql gastos_postgres:/tmp/02_datos_prueba.sql
docker exec gastos_postgres psql -v ON_ERROR_STOP=1 -U postgres -d gastos_personales -f /tmp/01_ipc_mensual.sql -f /tmp/02_datos_prueba.sql
```

---

## Estructura del repositorio

```text
.
├── app/
│   ├── main.py            # Navegación superior, vistas (Inicio, Estadísticas, Movimientos)
│   ├── components.py      # Modales, racha progresiva, tour spotlight y formateo de miles
│   ├── charts.py          # Visualizaciones Plotly con paleta editorial fintech
│   ├── repository.py      # Repositorio de datos con caché y validación CSV
│   ├── ipc_sync.py        # Cliente de la API oficial del INDEC (datos.gob.ar)
│   └── db.py              # Conexión compartida con reconexión y auto-bootstrap
├── data/                  # CSV de ejemplo para importación
├── db/
│   ├── schema.sql         # Esquema relacional 3FN (8 tablas)
│   ├── indexes.sql        # Índices compuestos, covering indexes e índice parcial
│   ├── migrations/        # Migraciones incrementales (v2)
│   ├── seeds/             # Serie de IPC y 6 meses de datos determinísticos
│   └── benchmark/         # Generador reproducible de 50.000 registros
├── docs/                  # Requerimientos, 10 ADRs, modelo ER, consultas, benchmark y deploy
├── queries/               # Las 10 consultas analíticas en PostgreSQL
├── screenshots/           # Capturas actualizadas de Platapp
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

---

## Stack

- **Base de datos:** PostgreSQL 16 (Docker local / Neon serverless en la nube)
- **Backend / Datos:** Python 3.12, `psycopg` 3, `pandas`, API oficial INDEC (`datos.gob.ar`)
- **Interfaz y visualización:** Streamlit, Plotly
- **Control de versiones:** Git con ramas por funcionalidad, Pull Requests y Conventional Commits

---

## Roadmap v3

- [x] **Autenticación privada real (`scrypt` + Google OIDC):** sesiones privadas aisladas por usuario con cambio de contraseña y separación estricta del modo demo ([guía OAuth](docs/auth-google.md)).
- [ ] **Multimoneda (ARS / USD):** incorporar cotización histórica para registrar gastos o ahorros en dólares.
- [ ] **Paginación en consultas detalladas:** agregar paginación e índice `(usuario_id, fecha DESC, id DESC)` para historiales extensos.
