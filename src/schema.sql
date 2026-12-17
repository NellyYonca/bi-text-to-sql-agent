CREATE TABLE dim_ramo (
    ramo_id INTEGER PRIMARY KEY,
    ramo TEXT NOT NULL
);
CREATE TABLE dim_region (
    region_id INTEGER PRIMARY KEY,
    region TEXT NOT NULL
);
CREATE TABLE dim_canal (
    canal_id INTEGER PRIMARY KEY,
    canal TEXT NOT NULL
);
CREATE TABLE dim_agente (
    agente_id INTEGER PRIMARY KEY,
    agente TEXT NOT NULL,
    region_id INTEGER REFERENCES dim_region(region_id)
);
CREATE TABLE fact_polizas (
    poliza_id INTEGER PRIMARY KEY,
    fecha_emision TEXT NOT NULL,
    ramo_id INTEGER REFERENCES dim_ramo(ramo_id),
    region_id INTEGER REFERENCES dim_region(region_id),
    canal_id INTEGER REFERENCES dim_canal(canal_id),
    agente_id INTEGER REFERENCES dim_agente(agente_id),
    prima_emitida REAL NOT NULL,
    estado TEXT NOT NULL
);
CREATE TABLE fact_siniestros (
    siniestro_id INTEGER PRIMARY KEY,
    fecha_siniestro TEXT NOT NULL,
    ramo_id INTEGER REFERENCES dim_ramo(ramo_id),
    region_id INTEGER REFERENCES dim_region(region_id),
    monto REAL NOT NULL
);
