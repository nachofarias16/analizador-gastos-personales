-- Serie mensual de IPC (nivel general de referencia, mayo a noviembre 2026).
-- Incluye mayo 2026 para calcular variación intermensual desde junio con LAG().

INSERT INTO ipc_mensual (mes, indice, fuente) VALUES
    ('2026-05-01', 7850.0000, 'INDEC (referencia)'),
    ('2026-06-01', 8101.2000, 'INDEC (referencia)'),
    ('2026-07-01', 8336.1348, 'INDEC (referencia)'),
    ('2026-08-01', 8561.2104, 'INDEC (referencia)'),
    ('2026-09-01', 8826.6079, 'INDEC (referencia)'),
    ('2026-10-01', 9056.1000, 'INDEC (referencia)'),
    ('2026-11-01', 9273.4464, 'INDEC (referencia)')
ON CONFLICT (mes) DO UPDATE SET
    indice = EXCLUDED.indice,
    fuente = EXCLUDED.fuente,
    actualizado_en = CURRENT_TIMESTAMP;
