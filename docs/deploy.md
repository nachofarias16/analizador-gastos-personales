# Guía de despliegue gratuito en la nube

Esta configuración permite publicar la aplicación con una URL pública para portfolio sin tarjeta de crédito:

- **Base de datos:** [Neon](https://neon.tech) (PostgreSQL 16 administrado, plan gratuito).
- **Aplicación web:** [Streamlit Community Cloud](https://share.streamlit.io) (conectado directo a GitHub, redeploy automático en cada push a `main`).

## Paso 1: Crear la base PostgreSQL en Neon

1. Entrá a [neon.tech](https://neon.tech) e iniciá sesión con tu cuenta de GitHub.
2. Creá un proyecto nuevo (por ejemplo `analizador-gastos-personales`, motor **PostgreSQL 16**).
3. Copiá la cadena de conexión **Connection string** (formato `postgresql://usuario:clave@ep-...neon.tech/neondb?sslmode=require`).

> No hace falta correr ningún script manual en Neon: en el primer arranque de la app, `app/db.py` detecta que la base está vacía y ejecuta automáticamente `db/schema.sql`, `db/indexes.sql`, `db/seeds/01_ipc_mensual.sql` y `db/seeds/02_datos_prueba.sql`.

## Paso 2: Publicar la app en Streamlit Community Cloud

1. Entrá a [share.streamlit.io](https://share.streamlit.io) e iniciá sesión con tu cuenta de GitHub.
2. Tocá **Create app** → **Deploy a public app from GitHub** y completá:
   - **Repository:** `nachofarias16/analizador-gastos-personales`
   - **Branch:** `main`
   - **Main file path:** `app/main.py`
3. Abrí **Advanced settings...** → elegí **Python 3.12** y en la sección **Secrets** pegá:

```toml
DATABASE_URL = "postgresql://TU_USUARIO:TU_CLAVE@TU_HOST.neon.tech/neondb?sslmode=require"
```

4. Tocá **Deploy!** En ~1 minuto tu aplicación queda online y lista para compartir en tu CV y en el `README.md`.
