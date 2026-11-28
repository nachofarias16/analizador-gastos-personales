# Registro de decisiones de diseño (ADR)

Este documento registra las decisiones técnicas relevantes del proyecto, las alternativas evaluadas y las consecuencias aceptadas.

---

## ADR-001: PostgreSQL contenedorizado con Docker Compose

- **Estado:** Aceptada
- **Contexto:** Las métricas principales requieren funciones de ventana (`LAG`, `ROW_NUMBER`, agregaciones sobre frames), CTEs, `LATERAL JOIN` y funciones estadísticas (`STDDEV_SAMP`), además de un entorno reproducible sin exigir instalaciones locales de motores de base de datos (RNF-04).
- **Decisión:** Utilizar PostgreSQL 16 ejecutado mediante Docker Compose, junto con la aplicación de Python/Streamlit.
- **Alternativas descartadas:**
  - *SQLite:* liviano, pero carece de funciones estadísticas nativas como `STDDEV` y ofrece menos herramientas para analizar planes de ejecución con índices complejos.
  - *PostgreSQL instalado manualmente en el sistema operativo:* dificulta la reproducibilidad en otras máquinas.
- **Consecuencias:** Cualquier persona puede levantar el proyecto completo con Docker y reproducir exactamente el mismo esquema, índices y tiempos de ejecución.

---

## ADR-002: Tipos numéricos exactos (`NUMERIC`) para dinero e índices

- **Estado:** Aceptada
- **Contexto:** Los montos en pesos argentinos, presupuestos y valores del IPC intervienen en sumas acumuladas, proporciones y ajustes inflacionarios.
- **Decisión:** Usar `NUMERIC(12, 2)` para montos monetarios, `NUMERIC(6, 2)` para horas trabajadas y `NUMERIC(12, 4)` para índices de IPC y variaciones porcentuales.
- **Alternativas descartadas:**
  - `REAL` / `DOUBLE PRECISION`: utilizan representación binaria en punto flotante (IEEE 754) que introduce errores de redondeo en operaciones monetarias.
  - `INTEGER` en centavos: evita decimales, pero agrega conversiones constantes en consultas analíticas donde los resultados se leen directamente en SQL.
- **Consecuencias:** Se garantiza precisión exacta en todas las agregaciones financieras con un costo de almacenamiento y cómputo despreciable para el volumen del sistema.

---

## ADR-003: Normalización de `medios_pago` y baja lógica en `categorias`

- **Estado:** Aceptada
- **Contexto:** En el diseño preliminar, el medio de pago era un campo de texto libre en `gastos` y las categorías debían poder desactivarse (RF-03).
- **Decisión:**
  1. Extraer `medios_pago(id, nombre, tipo, activo)` como entidad propia referenciada por clave foránea desde `gastos`.
  2. Implementar desactivación mediante baja lógica (`activa BOOLEAN NOT NULL DEFAULT TRUE`) en `categorias` y `medios_pago`, con `ON DELETE RESTRICT` en las claves foráneas.
- **Alternativas descartadas:**
  - *Columna `VARCHAR` con `CHECK` en `gastos`:* impide agregar nuevos medios de pago (billeteras, tarjetas) sin modificar el DDL de la tabla.
  - *Borrado físico con `ON DELETE CASCADE`:* destruiría gastos históricos al dejar de usar una categoría.
- **Consecuencias:** El esquema se mantiene en tercera forma normal (3FN), se evitan inconsistencias por errores de tipeo (por ejemplo, `"MercadoPago"` vs. `"mercado pago"`) y se preserva intacto el historial contable.

---

## ADR-004: Definición de gasto hormiga relativa al ingreso mensual

- **Estado:** Aceptada
- **Contexto:** El gasto hormiga consiste en compras de monto bajo pero alta frecuencia (RF-09). En un contexto inflacionario, definir un monto nominal fijo (por ejemplo, $5.000) vuelve obsoleta la regla en pocos meses y además no escala entre usuarios con distintos niveles de ingreso.
- **Decisión:** Definir el tope de gasto hormiga como un porcentaje configurable del ingreso mensual del usuario (por defecto `2%`), combinado con una frecuencia mínima configurable (por defecto `4` compras en el mes dentro de la misma categoría).
- **Alternativas descartadas:**
  - *Monto fijo nominal:* pierde validez rápidamente con la inflación.
  - *Monto fijo ajustado por IPC:* resuelve la inflación, pero no contempla diferencias de poder adquisitivo entre usuarios.
- **Consecuencias:** La consulta requiere cruzar los gastos del mes con el ingreso mensual del usuario, pero el criterio se mantiene vigente a lo largo del tiempo sin recalibración manual.

---

## ADR-005: Fallback explícito para valor de hora trabajada sin ingreso en el mes

- **Estado:** Aceptada
- **Contexto:** Para expresar cada gasto en horas de trabajo (RF-08) se calcula `SUM(ingresos.monto) / SUM(ingresos.horas_trabajadas)` del mes. En la práctica, es habitual registrar gastos durante los primeros días del mes antes de haber cobrado o cargado el ingreso correspondiente.
- **Decisión:** Cuando un mes registra gastos pero todavía no tiene ingresos cargados, utilizar el valor hora del último mes anterior con ingresos disponibles (resuelto en SQL mediante `LATERAL JOIN`) e incluir una columna booleana `es_estimado` en el resultado.
- **Alternativas descartadas:**
  - *Devolver `NULL`:* dejaría incompleta la métrica en el dashboard durante los primeros días de cada mes.
  - *Usar el promedio histórico global:* distorsionaría el valor hora por efecto de la inflación acumulada de meses anteriores.
- **Consecuencias:** El usuario obtiene una referencia útil incluso antes de cobrar el mes en curso, y la interfaz puede advertir de forma transparente cuándo el valor es estimado.

---

## ADR-006: Vinculación temporal entre `gastos` e `ipc_mensual` por mes calendario

- **Estado:** Aceptada
- **Contexto:** Cada gasto debe poder ajustarse por el índice de inflación correspondiente a su mes (RF-07) y recalcularse automáticamente si el IPC del mes se carga o corrige con posterioridad (CU-04).
- **Decisión:** No almacenar `ipc_id` ni una columna redundante `mes` en `gastos`. En su lugar, `ipc_mensual` usa `mes DATE PRIMARY KEY` restringido al primer día del mes (`CHECK (mes = DATE_TRUNC('month', mes)::DATE)`), y las consultas enlazan por `DATE_TRUNC('month', g.fecha)::DATE = i.mes`.
- **Alternativas descartadas:**
  - *Guardar `ipc_mes` como clave foránea en `gastos`:* impediría cargar gastos del mes en curso mientras el INDEC aún no publicó el dato del IPC, y violaría 3FN porque el mes depende funcionalmente de `fecha`.
- **Consecuencias:** Se pueden registrar gastos sin esperar la publicación del IPC, no existe redundancia en `gastos` y cualquier actualización en `ipc_mensual` impacta de inmediato en las consultas analíticas.

---

## ADR-007: Experiencia centrada en usuario no técnico y preferencias en `usuarios`

- **Estado:** Aceptada
- **Contexto:** Tras probar la primera versión del dashboard, se identificó que términos como *z-score*, *es_estimado* o *gasto nominal vs. real* sin contexto resultan demasiado técnicos para una persona común, que es el usuario principal del sistema. Además, el umbral de gasto hormiga en porcentaje adquiere sentido real cuando el usuario ve en tiempo real cuántos pesos representa sobre su sueldo.
- **Decisión:**
  1. Agregar `email` (opcional y único), `horas_semanales` (`<= 168`) y `hormiga_pct_tope` (`0 < x <= 20`, default `2.00%`) a `usuarios` para identificar perfiles y persistir la configuración inicial. El sueldo mensual no se duplica en `usuarios`: se registra como fila en `ingresos` para preservar 3FN.
  2. Implementar un onboarding modal paso a paso (`@st.dialog`) sobre el fondo de la aplicación: acceso por mail/Google (en modo local; OAuth 2.0 real queda fuera de alcance en v1), nombre, sueldo y horas semanales con placeholders sin valores pre-rellenados y aviso de privacidad, y definición visual del gasto hormiga destacando en grande el monto equivalente en pesos.
  3. Aplicar **revelación progresiva (*progressive disclosure*)**: la pantalla de inicio muestra únicamente lo esencial para el día a día (plata disponible para llegar a fin de mes, botón directo `+ Registrar gasto`, racha visual progresiva y últimos movimientos), mientras que los gráficos avanzados y métricas estadísticas se abren bajo demanda en la vista *Estadísticas detalladas*.
  4. Explicar conceptos clave en lenguaje cotidiano mediante términos interactivos en contexto (por ejemplo, pulsar sobre *"gasto hormiga"* dentro de la pregunta) y formateo de miles en tiempo real al escribir montos.
- **Consecuencias:** La capa analítica en PostgreSQL mantiene exactamente el mismo rigor técnico, mientras que la interfaz resulta comprensible y accionable para cualquier usuario final.

---

## ADR-008: Compromisos fijos recurrentes con estimación automática por historial e IPC

- **Estado:** Aceptada
- **Contexto:** Al iniciar la aplicación por primera vez, un usuario todavía no tiene gastos esporádicos cargados pero sí conoce sus gastos fijos mensuales (alquiler, expensas, luz, gas, agua, internet, gimnasio, suscripciones, cuota escolar). Además, volver a preguntar todos los meses cuánto va a costar cada servicio genera fricción innecesaria.
- **Decisión:**
  1. Incorporar la tabla `gastos_fijos_recurrentes` (con baja lógica `activo` e índice parcial `WHERE activo = TRUE`) vinculada por clave foránea a `usuarios`, `categorias` y `medios_pago`.
  2. Agregar un paso guiado en el onboarding para declarar los compromisos fijos iniciales sin duplicar categorías existentes.
  3. Resolver la estimación mensual en SQL ([queries/10_fijos_recurrentes_estimados.sql](../queries/10_fijos_recurrentes_estimados.sql)): si el rubro ya tiene pagos en el mes en curso usa el monto real pagado; si aún está pendiente, toma el último mes real pagado ajustado por la variación más reciente del IPC (`HISTORIAL_REAL`), y solo recurre al `monto_estimado` inicial (`DECLARADO_INICIAL`) cuando todavía no existe historial.
  4. Integrar el total de fijos pendientes estimados tanto en [queries/07_proyeccion_fin_de_mes.sql](../queries/07_proyeccion_fin_de_mes.sql) como en el cálculo de plata disponible en el inicio.
- **Consecuencias:** Desde el día 1 de uso la aplicación descuenta compromisos fijos del saldo disponible, y a medida que se registran pagos reales las estimaciones se autoajustan a la inflación sin intervención manual.

---

## ADR-009: Reutilización de conexión PostgreSQL y caché de lectura en despliegue en la nube

- **Estado:** Aceptada
- **Contexto:** En ejecución local con Docker Compose, abrir una conexión TCP nueva por consulta cuesta menos de 1 ms. Al desplegar la aplicación en Streamlit Community Cloud conectada a Neon PostgreSQL (AWS US-East), cada consulta disparaba un handshake TCP + TLS remoto (~300 ms), y cada interacción de Streamlit volvía a ejecutar entre 8 y 11 consultas en serie, generando demoras de varios segundos entre pantallas.
- **Decisión:**
  1. Reutilizar una conexión compartida protegida con `threading.RLock` y reconexión automática ante cortes por inactividad de Neon (`OperationalError` / `InterfaceError`).
  2. Cachear las consultas de lectura con `@st.cache_data(ttl=120)` en `app/repository.py` e invalidar la caché de forma explícita (`clear_read_cache()`) en cada operación de escritura (alta de gasto, ingreso, perfil, IPC, presupuesto o gasto fijo).
  3. Definir rangos de versiones modernos en `requirements.txt` para instalar *wheels* precompilados en Streamlit Cloud sin compilar dependencias desde fuente.
- **Consecuencias:** La navegación entre pantallas, pasos del onboarding y pestañas se vuelve prácticamente instantánea en la nube, manteniendo consistencia inmediata tras cada escritura.

---

## ADR-010: Sincronización automática del IPC oficial (INDEC) y rediseño UX fintech

- **Estado:** Aceptada
- **Contexto:** Exigir al usuario que cargue manualmente el índice de inflación cada mes agrega fricción innecesaria. Al mismo tiempo, las pruebas de uso revelaron cuatro oportunidades concretas de usabilidad: eliminar el menú hamburguesa lateral, aplicar la regla de acción primaria única en el inicio, permitir edición directa en 1 clic de gastos fijos recurrentes y reemplazar botones `?` aislados por subtítulos dinámicos basados en los datos del usuario.
- **Decisión:**
  1. Integrar la API oficial y gratuita de Series de Tiempo de Argentina (`apis.datos.gob.ar`, serie INDEC `148.3_INIVELNAL_DICI_M_26`) en `app/ipc_sync.py`, sincronizando los últimos 18 meses automáticamente al iniciar (TTL 24 h) con respaldo de carga manual offline.
  2. Ajustar `queries/01_gasto_real_vs_nominal.sql` con `LEFT JOIN` y fallback al último índice publicado para cubrir el mes en curso previo a la publicación oficial del INDEC.
  3. Reemplazar la barra lateral por una barra superior segmentada (`Inicio | Estadísticas | Movimientos`), dejar un único CTA primario (`+ Nuevo gasto`) en el encabezado, ubicar `+ Agregar fijo` y la edición directa (`✏️`) dentro de la tarjeta de gastos fijos, sumar una guía rápida in-app de 3 pasos al crear cuenta nueva y mostrar conclusiones dinámicas en cada gráfico.
- **Consecuencias:** El ajuste inflacionario se mantiene actualizado con cifras oficiales reales sin intervención manual, y la experiencia diaria reduce los pasos para editar compromisos fijos de 5 acciones a 1 clic.

---

## ADR-011: Autenticación privada (`scrypt` + Google OIDC) y aislamiento de cuentas demo

- **Estado:** Aceptada
- **Contexto:** Para permitir que familiares y usuarios reales utilicen Platapp en producción (`platapp.streamlit.app`) con sus datos personales sin que un visitante del portfolio pueda verlos, era indispensable separar estrictamente las cuentas privadas del modo demostración.
- **Decisión:**
  1. Agregar `password_hash`, `auth_provider` (`'local' | 'google' | 'demo'`) y `es_demo` a `usuarios` mediante la migración idempotente `db/migrations/002_auth_privada.sql`, aplicada automáticamente al iniciar por `ensure_database_initialized()`.
  2. Hashear contraseñas con `hashlib.scrypt` (`N=16384, r=8, p=1`, salt aleatorio de 16 bytes por usuario) y compararlas con `hmac.compare_digest` (librería estándar de Python, sin dependencias nativas frágiles en despliegues cloud).
  3. Habilitar inicio de sesión con Google vía `st.login("google")` (OIDC nativo de Streamlit) cuando existan credenciales `[auth]` en Secrets.
  4. Aislar estrictamente las sesiones: el modo demo únicamente consulta `WHERE es_demo = TRUE`; los usuarios autenticados solo acceden a su propio `usuario_id` y no visualizan selector de otros perfiles.
- **Consecuencias:** La misma instancia en la nube funciona simultáneamente como portfolio interactivo (vía modo demo) y como aplicación personal privada para usuarios reales.





