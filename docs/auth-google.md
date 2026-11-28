# Activar inicio de sesión con Google (OIDC)

Platapp soporta autenticación privada con **correo y contraseña (`scrypt`)** de forma inmediata, y además incluye soporte nativo para **Continuar con Google** mediante `st.login("google")` de Streamlit. El botón de Google aparece automáticamente cuando cargás las credenciales en los **Secrets** de Streamlit Cloud.

## Paso 1: Crear credenciales OAuth en Google Cloud (gratis)

1. Entrá a [console.cloud.google.com](https://console.cloud.google.com) y creá o elegí un proyecto.
2. En **APIs y servicios → Pantalla de consentimiento OAuth**, elegí **Externo** y completá el nombre de la app (`Platapp`) y tu correo.
3. En **APIs y servicios → Credenciales → Crear credenciales → ID de cliente de OAuth**:
   - **Tipo de aplicación:** Aplicación web.
   - **URI de redireccionamiento autorizado:**
     `https://platapp.streamlit.app/oauth2callback`
4. Copiá el **Client ID** y el **Client Secret**.

## Paso 2: Agregar la sección `[auth]` en Streamlit Community Cloud

En tu app en [share.streamlit.io](https://share.streamlit.io) → **Settings → Secrets**, agregá debajo de `DATABASE_URL`:

```toml
DATABASE_URL = "postgresql://..."

[auth]
redirect_uri = "https://platapp.streamlit.app/oauth2callback"
cookie_secret = "pegá_aca_una_cadena_larga_aleatoria_de_32_caracteres"

[auth.google]
client_id = "TU_CLIENT_ID.apps.googleusercontent.com"
client_secret = "TU_CLIENT_SECRET"
server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"
```

Al guardar los Secrets, Streamlit reinicia la app y el botón **Continuar con Google** se habilita automáticamente sobre el formulario de acceso.

## Verificación de dependencias y errores frecuentes

- `requirements.txt` debe incluir `streamlit[auth]>=1.42,<2`, `Authlib>=1.3.2` y `httpx>=0.24.1` (las versiones recientes de Streamlit con Starlette usan `httpx` para resolver `server_metadata_url` en `/auth/login`).
- `redirect_uri` y `cookie_secret` deben declararse bajo `[auth]` (no dentro de `[auth.google]`), y `redirect_uri` debe coincidir exactamente con el URI autorizado en Google Cloud (`https://platapp.streamlit.app/oauth2callback`, sin barra final extra).
- Si cambiás los Secrets o el `requirements.txt` y sigue apareciendo un error 500, reiniciá la app desde **Manage app → ⋮ → Reboot app**.
