import base64
import hashlib
import hmac
import secrets

from app.db import _secrets_file_exists


SCRYPT_N = 2**14
SCRYPT_R = 8
SCRYPT_P = 1
KEY_LEN = 32


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        dklen=KEY_LEN,
    )
    salt_b64 = base64.b64encode(salt).decode("ascii")
    dk_b64 = base64.b64encode(dk).decode("ascii")
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${salt_b64}${dk_b64}"


def verify_password(password: str, stored_hash: str | None) -> bool:
    if not stored_hash or not stored_hash.startswith("scrypt$"):
        return False
    try:
        _, n_s, r_s, p_s, salt_b64, dk_b64 = stored_hash.split("$", 5)
        salt = base64.b64decode(salt_b64.encode("ascii"))
        expected = base64.b64decode(dk_b64.encode("ascii"))
        actual = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=int(n_s),
            r=int(r_s),
            p=int(p_s),
            dklen=len(expected),
        )
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def get_google_login_provider() -> str | None:
    if not _secrets_file_exists():
        return None
    try:
        import streamlit as st

        if not hasattr(st, "login"):
            return None
        auth_cfg = st.secrets.get("auth")
        if not auth_cfg or not hasattr(auth_cfg, "get"):
            return None
        if not (auth_cfg.get("redirect_uri") and auth_cfg.get("cookie_secret")):
            return None

        google_cfg = auth_cfg.get("google")
        if google_cfg and hasattr(google_cfg, "get"):
            if (
                google_cfg.get("client_id")
                and google_cfg.get("client_secret")
                and google_cfg.get("server_metadata_url")
            ):
                return "google"
            return None

        if (
            auth_cfg.get("client_id")
            and auth_cfg.get("client_secret")
            and auth_cfg.get("server_metadata_url")
        ):
            return ""
        return None
    except Exception:
        return None


def google_oidc_enabled() -> bool:
    return get_google_login_provider() is not None


def login_with_google() -> None:
    import streamlit as st

    provider = get_google_login_provider()
    if provider == "google":
        st.login("google")
    elif provider == "":
        st.login()


def get_google_user_info() -> dict | None:
    if not google_oidc_enabled():
        return None
    try:
        import streamlit as st

        user = getattr(st, "user", None) or getattr(st, "experimental_user", None)
        if user and getattr(user, "is_logged_in", False):
            email = getattr(user, "email", None)
            name = getattr(user, "name", None) or (email.split("@")[0] if email else "Usuario")
            if email:
                return {"email": str(email).strip().lower(), "nombre": str(name).strip()}
    except Exception:
        return None
    return None
