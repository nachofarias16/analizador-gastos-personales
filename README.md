# Platapp — Analizador de gastos personales

> **Demo en vivo:** https://platapp.streamlit.app/ *(desplegada en Streamlit Community Cloud + Neon PostgreSQL 16)*

Sistema de finanzas personales en pesos argentinos (ARS) diseñado para contextos inflacionarios. Además de registrar ingresos, gastos y presupuestos, resuelve **diez análisis en SQL** sobre PostgreSQL: ajuste de gasto real por IPC, costo de cada compra en horas de trabajo, detección de gasto hormiga, estacionalidad semanal y post-cobro, racha sin gastos prescindibles, proporción de fijos sobre ingresos, proyección de fin de mes con compromisos fijos automáticos, anomalías por categoría y alertas de presupuesto.

El proyecto pone el foco en el **análisis de sistemas**, el **modelado relacional en 3FN**, la **optimización con índices** verificada sobre 50.000 registros y decisiones de **experiencia de usuario** pensadas para personas no técnicas.

---

## Capturas de la aplicación

### Inicio minimalista (revelación progresiva)
Al abrir la aplicación, el usuario ve únicamente lo necesario para el día a día: plata disponible para llegar a fin de mes, botón directo `+ Registrar gasto`, racha visual progresiva sin gastos prescindibles, últimos movimientos y límites del mes.

![Vista de inicio](screenshots/01_inicio.png)

### Estadísticas detalladas bajo demanda
Desde **Ver estadísticas** se accede a los análisis completos: evolución del gasto nominal frente al gasto real ajustado por IPC, estructura de gastos fijos vs. variables contra el ingreso, gasto hormiga interactivo, patrones semanales y alertas por categoría.

![Gasto real ajustado por IPC y estructura de gastos](screenshots/02_estadisticas_ipc.png)

![Gasto hormiga interactivo con equivalente en pesos](screenshots/03_gasto_hormiga.png)

---

## Decisiones de diseño y arquitectura

Cada decisión relevante del proyecto (alternativas descartadas y consecuencias) está documentada en formato ADR en [docs/decisiones.md](docs/decisiones.md). Resumen de las principales:

| Área | Decisión | Motivo |
| --- | --- | --- |
| **Precisión monetaria** | `NUMERIC(12, 2)` y `NUMERIC(12, 4)` en lugar de `FLOAT` | Evita errores binarios de punto flotante (IEEE 754) en sumas e índices (ADR-002). |
| **Normalización 3FN** | `medios_pago` en tabla propia, baja lógica (`activa`) con `ON DELETE RESTRICT` y sin columna `variacion_mensual` en `ipc_mensual` | Impide duplicados por tipeo, preserva historial contable y evita columnas derivadas que contradigan `indice` (ADR-003). |
| **Vínculo con IPC** | Sin FK desde `gastos` a `ipc_mensual`; enlace por `DATE_TRUNC('month', fecha)` | Mantiene 3FN y permite cargar gastos del mes actual aunque el INDEC aún no haya publicado el índice (ADR-006). |
| **Gasto hormiga e inflación** | Tope expresado como **% del ingreso mensual** (default 2%, ajustable) + filtro `prescindible = TRUE` | Un monto nominal fijo queda obsoleto en meses con inflación; excluir rubros esenciales evita marcar el transporte laboral (ADR-004). |
| **Valor hora sin ingreso aún** | `LEFT JOIN LATERAL` al último mes con ingresos y bandera `es_estimado` | Permite medir compras en horas desde el día 1 del mes antes de cobrar, informando con transparencia la referencia usada (ADR-005). |
| **Proyección de fin de mes** | Extrapola el ritmo diario **solo sobre gastos variables** y suma `GREATEST(fijos_pagados, fijos_mes_anterior)` | Evita el error de extrapolar linealmente el alquiler pagado en los primeros días del mes. |
| **Sin duplicación de SQL** | Un único set de scripts en `queries/` parametrizados vía `current_setting('app.*', true)` | Se ejecutan directo con `psql -f` para auditoría y desde Python vía `set_config(..., true)` dentro de la transacción. |
| **Diseño centrado en el usuario** | Onboarding modal por pasos + pantalla de inicio limpia (*progressive disclosure*) | Oculta la jerga estadística (*z-score*, *gaps & islands*) en el uso diario, manteniendo todas las métricas a un clic (ADR-007). |
| **Fijos recurrentes automáticos (v2)** | Tabla `gastos_fijos_recurrentes` + índice parcial activo + estimación por historial ajustado por IPC | Descuenta compromisos fijos desde el día 1 y autoajusta las estimaciones con pagos previos sin volver a preguntar cada mes (ADR-008). |

---

## Modelo de datos (3FN)

El esquema completo está en [db/schema.sql](db/schema.sql), los índices en [db/indexes.sql](db/indexes.sql) y el diccionario de datos con justificación de normalización en [docs/modelo-datos.md](docs/modelo-datos.md).

```mermaid
erDiagram
    usuarios ||--o{ gastos : registra
    usuarios ||--o{ ingresos : percibe
    usuarios ||--o{ presupuestos : define
    categorias ||--o{ gastos : clasifica
    categorias ||--o{ presupuestos : limita
    medios_pago ||--o{ gastos : utiliza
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
```

---

## Consultas analíticas SQL

Cada métrica reside en su propio archivo en [queries/](queries/) y está documentada en [docs/consultas.md](docs/consultas.md):

| # | Consulta | Qué resuelve | Técnicas SQL aplicadas |
| --- | --- | --- | --- |
| 01 | [01_gasto_real_vs_nominal.sql](queries/01_gasto_real_vs_nominal.sql) | Gasto nominal vs. real ajustado a pesos del último IPC | CTEs, `DATE_TRUNC`, `FIRST_VALUE`, `LAG` |
| 02 | [02_costo_horas_trabajo.sql](queries/02_costo_horas_trabajo.sql) | Costo de cada compra en horas de trabajo con fallback | `LEFT JOIN LATERAL`, `COALESCE`, bandera `es_estimado` |
| 03 | [03_gasto_hormiga.sql](queries/03_gasto_hormiga.sql) | Compras chicas prescindibles repetidas y proyección anual | Umbral relativo parametrizable, `HAVING`, `SUM() OVER` |
| 04 | [04_dia_semana_y_momento_mes.sql](queries/04_dia_semana_y_momento_mes.sql) | Gasto por día de la semana y semana post-cobro vs. fin de mes | `EXTRACT(ISODOW)`, anclaje a `MIN(ingresos.fecha)`, `UNION ALL` |
| 05 | [05_racha_sin_prescindibles.sql](queries/05_racha_sin_prescindibles.sql) | Racha actual y mejor racha histórica sin prescindibles | `generate_series`, `ROW_NUMBER`, *gaps and islands*, `BOOL_OR` |
| 06 | [06_fijos_vs_variables.sql](queries/06_fijos_vs_variables.sql) | Proporción de ingreso comprometida en fijos y variables | `SUM(...) FILTER (WHERE ...)`, `FULL OUTER JOIN` |
| 07 | [07_proyeccion_fin_de_mes.sql](queries/07_proyeccion_fin_de_mes.sql) | Proyección de cierre de mes y alerta de déficit | Suma acumulada con ventana, separación fijos/variables |
| 08 | [08_gastos_anomalos.sql](queries/08_gastos_anomalos.sql) | Detección de compras atípicas por categoría | `AVG() OVER`, `STDDEV_SAMP() OVER`, z-score con muestra mínima |
| 09 | [09_alertas_presupuesto.sql](queries/09_alertas_presupuesto.sql) | Semáforo mensual de presupuestos (≥ 80% / ≥ 100%) | Agregación mensual y clasificación por umbrales |
| 10 | [10_fijos_recurrentes_estimados.sql](queries/10_fijos_recurrentes_estimados.sql) | Compromisos fijos pendientes con estimación automática por historial e IPC | `ROW_NUMBER`, `FILTER`, factor IPC, `origen_estimacion` |

---

## Rendimiento (benchmark con 50.000 registros)

Para validar **RNF-03** (todas las consultas por debajo de 2 segundos sobre 50.000 gastos), se generó un dataset reproducible de 50.000 filas ([db/benchmark/01_generar_50k.sql](db/benchmark/01_generar_50k.sql)) y se midió `EXPLAIN (ANALYZE, BUFFERS)` en PostgreSQL 16 antes y después de aplicar [db/indexes.sql](db/indexes.sql). Detalle completo en [docs/benchmark.md](docs/benchmark.md).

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

Requisitos: **Docker** y **Docker Compose**.

```bash
git clone https://github.com/nachofarias16/analizador-gastos-personales.git
cd analizador-gastos-personales
cp .env.example .env
docker compose up -d --build
```

- **Aplicación web:** `http://localhost:8501`
- **PostgreSQL 16:** `localhost:5432`

En el primer arranque con volumen limpio, PostgreSQL crea automáticamente el esquema, los índices, la serie de IPC de referencia y 6 meses de datos ficticios determinísticos (dos perfiles demo: *Martín Gómez* y *Lucía Fernández*, esta última sin ingresos en el último mes para demostrar el fallback estimado).

### Despliegue gratuito en la nube (Neon + Streamlit Community Cloud)

La aplicación detecta automáticamente `DATABASE_URL` (vía variables de entorno o `st.secrets`) y, si la base remota arranca vacía, crea el esquema, los índices y los datos demo de forma automática. Guía paso a paso en [docs/deploy.md](docs/deploy.md).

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
├── app/                   # Capa de conexión a PostgreSQL, repositorio y UI en Streamlit
├── data/                  # CSV de ejemplo para importación (otros CSV bloqueados en .gitignore)
├── db/
│   ├── schema.sql         # Esquema relacional 3FN con restricciones CHECK, FK y UNIQUE
│   ├── indexes.sql        # Índices compuestos y covering indexes (INCLUDE)
│   ├── seeds/             # Serie mensual de IPC y 6 meses de datos determinísticos
│   └── benchmark/         # Generador reproducible de 50.000 registros
├── docs/                  # Requerimientos, ADRs, modelo ER, catálogo SQL y benchmark
├── queries/               # Las 9 consultas analíticas en PostgreSQL
├── screenshots/           # Capturas del producto
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

---

## Stack

- **Base de datos:** PostgreSQL 16 (Docker Compose)
- **Backend / Datos:** Python 3.12, `psycopg` 3, `pandas`
- **Interfaz y visualización:** Streamlit, Plotly
- **Control de versiones:** Git con ramas por funcionalidad, Pull Requests y Conventional Commits

---

## Roadmap v2

Evolución planificada a partir del uso real:

- [x] **Gastos fijos recurrentes en el onboarding:** carga inicial guiada de compromisos mensuales (alquiler, servicios, suscripciones, gimnasio, cuota escolar) con estimación automática basada en meses anteriores ajustada por IPC y confirmación de pago en un clic.
- [ ] **Autenticación con OAuth 2.0:** reemplazar el acceso por correo en modo local por inicio de sesión real con Google.
- [ ] **Multimoneda (ARS / USD):** incorporar tabla de cotización histórica para registrar gastos o ahorros en dólares.
- [ ] **Paginación en consultas detalladas:** agregar paginación e índice `(usuario_id, fecha DESC, id DESC)` para listados de decenas de miles de registros.
