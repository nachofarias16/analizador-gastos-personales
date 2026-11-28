-- Migración v3: autenticación privada (hash scrypt / Google OIDC) y aislamiento de cuentas demo.

ALTER TABLE usuarios
    ADD COLUMN IF NOT EXISTS password_hash VARCHAR(255),
    ADD COLUMN IF NOT EXISTS auth_provider VARCHAR(20) NOT NULL DEFAULT 'local',
    ADD COLUMN IF NOT EXISTS es_demo BOOLEAN NOT NULL DEFAULT FALSE;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint WHERE conname = 'usuarios_auth_provider_check'
    ) THEN
        ALTER TABLE usuarios
            ADD CONSTRAINT usuarios_auth_provider_check
            CHECK (auth_provider IN ('local', 'google', 'demo'));
    END IF;
END $$;

UPDATE usuarios
SET es_demo = TRUE, auth_provider = 'demo'
WHERE email IN ('martin@demo.local', 'lucia@demo.local');
