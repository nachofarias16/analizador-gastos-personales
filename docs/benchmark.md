# Benchmark de rendimiento (50.000 registros)

Evaluación realizada para verificar **RNF-03** (*cada consulta analítica debe resolverse en menos de 2 segundos sobre 50.000 gastos*).

## Entorno y metodología

- **Motor:** PostgreSQL 16 (`postgres:16-alpine` en Docker).
- **Dataset:** generado con [db/benchmark/01_generar_50k.sql](../db/benchmark/01_generar_50k.sql) — **50.000 gastos** distribuidos en 10 usuarios (5.000 gastos por usuario a lo largo de 24 meses, 2025–2026), 24 meses de IPC, 230 ingresos y 50 presupuestos.
- **Medición:** `EXPLAIN (ANALYZE, BUFFERS)` ejecutado sobre las 9 consultas de [queries/](../queries/) filtrando el rango completo de 2 años (`2025-01-01` a `2026-11-30`) para `usuario_id = 1`, comparando:
  1. **Sin índices personalizados:** eliminando los 5 índices de [db/indexes.sql](../db/indexes.sql) y ejecutando `ANALYZE`.
  2. **Con índices personalizados:** aplicando [db/indexes.sql](../db/indexes.sql) y ejecutando `ANALYZE`.

## Resultados

| Consulta | Sin índices (`Seq Scan`) | Con índices (`Bitmap/Index Scan`) | Diferencia | Cumple RNF-03 (< 2.000 ms) |
| --- | ---: | ---: | ---: | :---: |
| `01_gasto_real_vs_nominal.sql` | 45,14 ms | 5,50 ms | **8,2x más rápida** (-87,8%) | Sí |
| `02_costo_horas_trabajo.sql` | 89,03 ms | 99,01 ms | Sin ganancia (ver análisis) | Sí |
| `03_gasto_hormiga.sql` | 37,59 ms | 27,80 ms | **1,4x más rápida** (-26,1%) | Sí |
| `04_dia_semana_y_momento_mes.sql` | 23,96 ms | 15,17 ms | **1,6x más rápida** (-36,7%) | Sí |
| `05_racha_sin_prescindibles.sql` | 53,28 ms | 7,48 ms | **7,1x más rápida** (-86,0%) | Sí |
| `06_fijos_vs_variables.sql` | 15,52 ms | 7,83 ms | **2,0x más rápida** (-49,6%) | Sí |
| `07_proyeccion_fin_de_mes.sql` | 39,46 ms | 7,91 ms | **5,0x más rápida** (-80,0%) | Sí |
| `08_gastos_anomalos.sql` | 21,86 ms | 13,58 ms | **1,6x más rápida** (-37,9%) | Sí |
| `09_alertas_presupuesto.sql` | 9,14 ms | 1,60 ms | **5,7x más rápida** (-82,5%) | Sí |

## Análisis técnico de los planes de ejecución

1. **Todas las consultas cumplen RNF-03 con amplio margen:** la consulta más pesada resuelve 5.000 filas detalladas en menos de **100 ms** (20 veces por debajo del umbral de 2.000 ms), y las consultas agregadas operan entre **1,6 ms y 27,8 ms**.
2. **Impacto real de `idx_gastos_usuario_fecha`:** en las consultas acotadas a un usuario y un mes o rango (`01`, `05`, `07`, `09`), PostgreSQL reemplaza `Seq Scan` sobre 50.000 filas por `Bitmap Index Scan` / `Bitmap Heap Scan` leyendo únicamente las filas del usuario, reduciendo los tiempos entre **5x y 8,2x**.
3. **Por qué `02_costo_horas_trabajo.sql` no acelera con índice en este caso:** el tiempo de `02` está dominado por devolver y ordenar **5.000 filas detalladas completas** (`ORDER BY fecha DESC, id DESC`) junto con los joins a `categorias`, `medios_pago` y el `LATERAL JOIN`, no por la lectura inicial sobre `gastos` (que bajó de 50.000 filas escaneadas a 5.000). En una interfaz paginada (`LIMIT 50`), el índice sobre `(usuario_id, fecha DESC, id DESC)` permitiría evitar el `Sort` completo.

## Cómo reproducir el benchmark

```bash
# 1. Cargar 50.000 registros sintéticos
docker cp db/benchmark/01_generar_50k.sql gastos_postgres:/tmp/01_generar_50k.sql
docker exec gastos_postgres psql -v ON_ERROR_STOP=1 -U postgres -d gastos_personales -f /tmp/01_generar_50k.sql

# 2. Analizar cualquier consulta con EXPLAIN ANALYZE
docker exec gastos_postgres psql -U postgres -d gastos_personales -c "EXPLAIN (ANALYZE, BUFFERS) $(cat queries/01_gasto_real_vs_nominal.sql)"

# 3. Restaurar el dataset demo limpio (303 registros)
docker cp db/seeds/01_ipc_mensual.sql gastos_postgres:/tmp/01_ipc_mensual.sql
docker cp db/seeds/02_datos_prueba.sql gastos_postgres:/tmp/02_datos_prueba.sql
docker exec gastos_postgres psql -v ON_ERROR_STOP=1 -U postgres -d gastos_personales -f /tmp/01_ipc_mensual.sql -f /tmp/02_datos_prueba.sql
```
