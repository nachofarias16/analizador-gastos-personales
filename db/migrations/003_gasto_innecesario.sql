-- Regla v3.1 de racha: clasificación explícita de gasto innecesario (ventana de 3 en 3 días).

ALTER TABLE gastos
    ADD COLUMN IF NOT EXISTS es_innecesario BOOLEAN NOT NULL DEFAULT FALSE;

UPDATE gastos g
SET es_innecesario = TRUE
FROM categorias c, usuarios u
WHERE g.categoria_id = c.id
  AND g.usuario_id = u.id
  AND u.es_demo = TRUE
  AND c.prescindible = TRUE
  AND NOT EXISTS (
      SELECT 1
      FROM gastos g2
      WHERE g2.usuario_id = u.id
        AND g2.es_innecesario = TRUE
  );
