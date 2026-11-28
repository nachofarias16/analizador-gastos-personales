# Especificación de requerimientos y casos de uso

Documento base de análisis del sistema **Analizador de gastos personales**. Define el alcance de la primera versión, los requerimientos funcionales y no funcionales, las métricas analíticas y los casos de uso principales.

## 1. Problema y objetivo

En economías con inflación mensual significativa, comparar gastos nominales entre meses distintos lleva a conclusiones erróneas: un gasto más alto en pesos puede representar menos consumo real. Al mismo tiempo, las planillas tradicionales registran cuánto se gastó, pero rara vez responden cuánto tiempo de trabajo costó cada compra, qué peso tiene el gasto hormiga acumulado o si el ritmo actual permite llegar a fin de mes cubriendo los gastos fijos.

El objetivo de este proyecto es construir un sistema de registro y análisis de finanzas personales en pesos argentinos (ARS) respaldado por un modelo relacional normalizado en PostgreSQL y consultas SQL analíticas.

## 2. Alcance

### Incluido en v1

- Registro de ingresos (con horas trabajadas asociadas) y gastos para uno o más usuarios.
- Gestión de categorías (fijas/variables, prescindibles o no, activación/desactivación sin pérdida de historial).
- Catálogo normalizado de medios de pago.
- Carga y actualización de la serie mensual de IPC.
- Presupuestos mensuales tope por usuario y categoría.
- Ocho métricas analíticas resueltas en SQL.
- Importación de gastos desde archivo CSV.
- Dashboard interactivo con filtros y alertas.
- Datos ficticios reproducibles (6 meses) y dataset de prueba de volumen (50.000 registros) para validar rendimiento.

### Fuera de alcance en v1

- Integración automática con bancos o billeteras virtuales.
- Aplicación móvil nativa.
- Autenticación multiusuario avanzada (OAuth, roles, recuperación de clave).
- Operaciones en múltiples monedas y tipo de cambio diario.

## 3. Requerimientos funcionales

| Código | Requerimiento |
| --- | --- |
| RF-01 | Registrar un gasto con monto, fecha, categoría, medio de pago y descripción opcional. |
| RF-02 | Registrar un ingreso con monto, fecha y horas trabajadas asociadas. |
| RF-03 | Crear, editar y desactivar categorías sin eliminar gastos históricos asociados. |
| RF-04 | Clasificar cada categoría como fija o variable, y como prescindible o no prescindible. |
| RF-05 | Almacenar, cargar y actualizar el índice de IPC mensual. |
| RF-06 | Definir un presupuesto tope por usuario, categoría y mes. |
| RF-07 | Calcular el gasto real ajustado por IPC (expresado en pesos del último mes disponible) y compararlo con el nominal. |
| RF-08 | Calcular el valor de la hora trabajada por período y expresar cada gasto en horas de trabajo, usando el último mes con ingreso como fallback marcado como estimado si el mes actual aún no registra ingresos. |
| RF-09 | Detectar gasto hormiga según un tope relativo al ingreso mensual (por defecto ≤ 2%, parametrizable) y una frecuencia mínima mensual, informando acumulado mensual y anualizado. |
| RF-10 | Analizar el gasto promedio por día de la semana y comparar el gasto de la semana posterior al cobro frente a la última semana del mes. |
| RF-11 | Calcular la racha actual y la mejor racha histórica de días consecutivos sin gastos en categorías prescindibles. |
| RF-12 | Mostrar la proporción del ingreso comprometida en gastos fijos y en gastos variables. |
| RF-13 | Proyectar el gasto total al cierre del mes según el ritmo diario acumulado y alertar si el ingreso no alcanza para cubrir gastos proyectados y compromisos fijos. |
| RF-14 | Identificar gastos anómalos cuyo monto supere el promedio de su categoría en más de N desvíos estándar (por defecto 2, parametrizable). |
| RF-15 | Alertar cuando una categoría se acerca (≥ 80%) o supera (≥ 100%) su presupuesto mensual. |
| RF-16 | Filtrar el dashboard por usuario, rango de fechas y categoría. |
| RF-17 | Importar gastos masivamente desde un archivo CSV validado. |

## 4. Requerimientos no funcionales

| Código | Atributo | Criterio verificable |
| --- | --- | --- |
| RNF-01 | Integridad | Claves primarias, foráneas y restricciones (`CHECK`, `NOT NULL`, `UNIQUE`) definidas en PostgreSQL para impedir datos inconsistentes. |
| RNF-02 | Normalización | Esquema en tercera forma normal (3FN), con decisiones documentadas en `docs/decisiones.md`. |
| RNF-03 | Rendimiento | Cada una de las 8 consultas analíticas debe ejecutarse en menos de 2 segundos sobre un volumen de 50.000 gastos, verificable con `EXPLAIN ANALYZE`. |
| RNF-04 | Reproducibilidad | Levantamiento de base de datos, esquema, datos de prueba y aplicación mediante Docker Compose y scripts versionados. |
| RNF-05 | Documentación | README con diagrama ER, ADRs, explicación de consultas, benchmark y capturas del dashboard. |
| RNF-06 | Usabilidad | Dashboard legible en escritorio y móvil, con mensajes claros ante falta de datos. |
| RNF-07 | Mantenibilidad | Código y scripts SQL organizados por responsabilidad y versionados con ramas por funcionalidad y Conventional Commits. |
| RNF-08 | Privacidad | Todos los datos versionados son sintéticos; `.gitignore` bloquea archivos CSV arbitrarios por defecto. |

## 5. Casos de uso principales

### CU-01 · Registrar un gasto
- **Actor:** Usuario.
- **Precondiciones:** Existen al menos un usuario, una categoría activa y un medio de pago.
- **Flujo principal:** El usuario ingresa monto, fecha, categoría, medio de pago y descripción opcional. El sistema valida los campos, persiste el registro en `gastos` y actualiza los indicadores del período.
- **Flujos alternativos:**
  - Monto ≤ 0 o fecha vacía: el sistema rechaza la operación e informa el error.
  - Categoría inactiva: no se ofrece para nuevos registros.

### CU-02 · Consultar dashboard de estadísticas
- **Actor:** Usuario.
- **Flujo principal:** El usuario selecciona usuario, rango de fechas y opcionalmente una o más categorías. El sistema ejecuta las consultas analíticas y muestra indicadores, gráficos y alertas.
- **Flujo alternativo:** Si el rango seleccionado no tiene movimientos, el sistema muestra un estado vacío informativo sin errores.

### CU-03 · Revisar proyección de fin de mes
- **Actor:** Usuario.
- **Flujo principal:** El sistema calcula el ritmo diario de gasto variable del mes en curso, suma los gastos fijos esperados, proyecta el total al último día del mes y compara contra el ingreso mensual. Si el proyectado supera el ingreso disponible, emite una alerta visible.

### CU-04 · Cargar o actualizar el IPC mensual
- **Actor:** Usuario.
- **Flujo principal:** El usuario ingresa el mes (primer día del mes), el índice acumulado y/o la variación mensual (por ejemplo, a partir de datos publicados por el INDEC). El sistema inserta o actualiza `ipc_mensual` y las consultas de gasto real reflejan el nuevo valor de forma inmediata.

### CU-05 · Revisar gastos anómalos
- **Actor:** Usuario.
- **Flujo principal:** El usuario define el umbral de desvíos estándar (por defecto 2). El sistema lista las compras atípicas junto con el promedio histórico de su categoría, el desvío estándar y el z-score correspondiente.

### CU-06 · Importar gastos desde CSV
- **Actor:** Usuario.
- **Flujo principal:** El usuario sube un archivo CSV con formato definido (`fecha, categoria, medio_pago, monto, descripcion`). El sistema valida cada fila antes de insertar y reporta cuántas filas se cargaron y qué filas presentaron errores.
