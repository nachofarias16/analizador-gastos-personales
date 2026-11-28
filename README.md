# Analizador de gastos personales

Sistema de análisis de finanzas personales pensado para contextos inflacionarios (pesos argentinos). Además del registro de ingresos y gastos, calcula métricas orientadas a la toma de decisiones: gasto real ajustado por IPC, costo de cada compra en horas de trabajo, detección de gasto hormiga, rachas sin gastos prescindibles, proyección de fin de mes y anomalías por categoría.

El foco del proyecto está puesto en el **modelado relacional (3FN)**, la **integridad a nivel de base de datos** y el **SQL analítico** (CTEs, funciones de ventana y optimización con índices) sobre PostgreSQL.

## Estado del proyecto

En desarrollo. Plan de implementación por etapas:

- [x] Análisis de requerimientos, casos de uso y decisiones de diseño
- [x] Modelo de datos en PostgreSQL (esquema, restricciones e índices) y entorno Docker
- [x] Serie de IPC mensual y datos de prueba reproducibles
- [x] Consultas analíticas SQL (8 métricas principales + alertas de presupuesto)
- [x] Dashboard interactivo e importación CSV en Streamlit
- [ ] Pruebas de rendimiento (50.000 registros) y documentación final

## Documentación

- [Requerimientos y casos de uso](docs/requerimientos.md)
- [Decisiones de diseño (ADR)](docs/decisiones.md)
- [Modelo de datos, diagrama ER y diccionario](docs/modelo-datos.md)
- [Catálogo de consultas analíticas SQL](docs/consultas.md)

## Inicio rápido

```bash
cp .env.example .env
docker compose up -d --build
```

- **Dashboard Streamlit:** `http://localhost:8501`
- **PostgreSQL 16:** `localhost:5432`

Al iniciar por primera vez con un volumen limpio, PostgreSQL ejecuta automáticamente el esquema (`db/schema.sql`), los índices (`db/indexes.sql`), la serie de IPC (`db/seeds/01_ipc_mensual.sql`) y 6 meses de datos de prueba reproducibles (`db/seeds/02_datos_prueba.sql`).

Si la base ya estaba creada y querés recargar los datos de prueba manualmente (respetando UTF-8 en Windows y Linux):

```bash
docker cp db/seeds/01_ipc_mensual.sql gastos_postgres:/tmp/01_ipc_mensual.sql
docker cp db/seeds/02_datos_prueba.sql gastos_postgres:/tmp/02_datos_prueba.sql
docker exec gastos_postgres psql -v ON_ERROR_STOP=1 -U postgres -d gastos_personales -f /tmp/01_ipc_mensual.sql -f /tmp/02_datos_prueba.sql
```

## Stack

- **Base de datos:** PostgreSQL (Docker Compose)
- **Aplicación y visualización:** Python + Streamlit
- **Control de versiones:** Git (ramas por funcionalidad y Conventional Commits)
