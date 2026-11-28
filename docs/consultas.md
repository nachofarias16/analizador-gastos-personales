# Catálogo de consultas analíticas SQL

Todas las consultas residen en [queries/](../queries/) y se ejecutan directamente sobre PostgreSQL 16.

## Convención de parámetros

Cada script define una CTE `params` que lee variables de sesión mediante `current_setting('app.<param>', true)` con valores por defecto. Esto permite dos modos de uso sin duplicar SQL:

- **Ejecución directa en `psql`:** usa los valores por defecto (usuario 1, período junio–noviembre 2026).
- **Ejecución desde la aplicación:** la capa de datos configura los parámetros dentro de la transacción con `SELECT set_config('app.<param>', %s, true)` antes de ejecutar el archivo `.sql`.

## Resumen de consultas

| # | Archivo | Requerimiento | Técnicas SQL aplicadas |
| --- | --- | --- | --- |
| 01 | [01_gasto_real_vs_nominal.sql](../queries/01_gasto_real_vs_nominal.sql) | RF-07 | CTEs, `DATE_TRUNC`, `FIRST_VALUE`, `LAG`, ajuste por cociente de IPC |
| 02 | [02_costo_horas_trabajo.sql](../queries/02_costo_horas_trabajo.sql) | RF-08 / ADR-005 | `LEFT JOIN LATERAL`, `COALESCE`, bandera booleana `es_estimado` |
| 03 | [03_gasto_hormiga.sql](../queries/03_gasto_hormiga.sql) | RF-09 / ADR-004 | Umbral relativo parametrizable, `HAVING`, `SUM() OVER (PARTITION BY)` |
| 04 | [04_dia_semana_y_momento_mes.sql](../queries/04_dia_semana_y_momento_mes.sql) | RF-10 | `EXTRACT(ISODOW)`, ventana relativa a fecha de primer cobro, `UNION ALL` |
| 05 | [05_racha_sin_prescindibles.sql](../queries/05_racha_sin_prescindibles.sql) | RF-11 | `generate_series`, `ROW_NUMBER`, técnica *gaps and islands*, `BOOL_OR` |
| 06 | [06_fijos_vs_variables.sql](../queries/06_fijos_vs_variables.sql) | RF-12 | Agregaciones condicionales con `FILTER (WHERE ...)`, `FULL OUTER JOIN` |
| 07 | [07_proyeccion_fin_de_mes.sql](../queries/07_proyeccion_fin_de_mes.sql) | RF-13 | Suma acumulada con ventana, separación fijos/variables, alertas por margen |
| 08 | [08_gastos_anomalos.sql](../queries/08_gastos_anomalos.sql) | RF-14 | `AVG() OVER`, `STDDEV_SAMP() OVER`, cálculo de z-score con muestra mínima |
| 09 | [09_alertas_presupuesto.sql](../queries/09_alertas_presupuesto.sql) | RF-15 | Agregación mensual y clasificación por umbrales |
| 10 | [10_fijos_recurrentes_estimados.sql](../queries/10_fijos_recurrentes_estimados.sql) | v2 / ADR-008 | `ROW_NUMBER`, `FILTER`, ajuste por variación de IPC, origen de estimación |

## Criterios analíticos destacados

- **Ajuste por inflación (01):** todos los montos se llevan a pesos constantes del último mes disponible en `ipc_mensual` (`monto * indice_base / indice_mes`), y la variación del IPC se deriva dinámicamente con `LAG(indice)` sin columnas redundantes.
- **Gasto hormiga (03):** filtra exclusivamente categorías `variable` y `prescindible = TRUE` para no penalizar consumos frecuentes esenciales como transporte laboral.
- **Semana posterior al cobro (04):** se ancla en la fecha real del primer ingreso de cada mes del usuario (`MIN(ingresos.fecha)`) en lugar de asumir un día fijo del calendario.
- **Proyección de fin de mes (07):** evita el error habitual de extrapolar linealmente el gasto total del mes (lo cual distorsiona el resultado apenas se paga el alquiler a principio de mes). Extrapola el ritmo diario solo sobre **gastos variables** y suma los **gastos fijos** esperados (`GREATEST(fijos_pagados, fijos_mes_anterior)`).
- **Anomalías estadísticas (08):** exige al menos 3 muestras en la categoría y desvío estándar positivo (`STDDEV_SAMP > 0`) antes de calcular el z-score para evitar divisiones por cero o falsas alertas en categorías con pocos registros.
