# Agente de BI text-to-SQL

Agente que responde preguntas de negocio en español sobre un modelo de datos
de seguros, generando SQL seguro de solo lectura, ejecutándolo y devolviendo
la tabla, la consulta usada y una explicación breve.

> Proyecto de portafolio de Ingeniería de IA de
> [Nallely Yonca](https://github.com/NellyYonca): conecta Business
> Intelligence, ingeniería de datos y ciencia de datos con IA aplicada.
> Todos los datos son **sintéticos**; no contiene información real de ninguna
> empresa.

## Qué hace

Preguntas como:

- «¿Cuál fue la prima emitida por ramo en 2025?»
- «Muéstrame los 5 agentes con mayor prima en 2025»
- «¿Cuál es la siniestralidad por región?»
- «¿Cuántas pólizas activas hay por canal de venta?»
- «Prima y siniestros por mes en 2025»

El agente:

1. Interpreta la pregunta y genera SQL (motor de reglas en español para la
   demo sin costo; adaptador opcional a Azure OpenAI / OpenAI).
2. Valida la consulta con guardrails: solo `SELECT`, una sola sentencia,
   sin DDL/DML, límite de filas obligatorio.
3. Ejecuta contra SQLite (demo) — la misma capa puede apuntar a Databricks
   SQL, Azure SQL o SQL Server cambiando el conector.
4. Devuelve tabla + SQL + explicación, listo para graficar en la UI.

## Arquitectura

```mermaid
flowchart LR
    U[Pregunta en español] --> A[Agente]
    A -->|reglas / LLM| G[Generador SQL]
    G --> V{Guardrails<br/>solo SELECT}
    V -->|ok| DB[(Modelo de datos<br/>SQLite / Databricks / Azure SQL)]
    V -->|rechazada| E[Explicación del rechazo]
    DB --> R[Tabla + SQL + explicación]
    R --> UI[Streamlit / Power BI]
```

## Modelo de datos (sintético)

Estrella simple de seguros:

- `dim_ramo`, `dim_region`, `dim_canal`, `dim_agente`
- `fact_polizas` (prima emitida, fecha, estado)
- `fact_siniestros` (monto, fecha)

Ver `src/schema.sql` y `src/seed.py` (generador determinista con semilla).

## Cómo correrlo

Sin dependencias para el núcleo (solo Python 3.11+):

```bash
python -m src.seed            # crea data/seguros.db con datos sintéticos
python -m src.agent "¿Cuál fue la prima emitida por ramo en 2025?"
python -m pytest tests -q     # pruebas (requiere pytest)
```

UI opcional con Streamlit:

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Modo LLM (opcional)

Si defines `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY` y
`AZURE_OPENAI_DEPLOYMENT`, el generador usa Azure OpenAI con el esquema como
contexto; la salida pasa por los mismos guardrails antes de ejecutarse.
Sin esas variables, funciona el motor de reglas en español.

## Seguridad

- Solo se ejecutan consultas `SELECT` de una sentencia.
- Se bloquean `INSERT/UPDATE/DELETE/DROP/ALTER/CREATE/PRAGMA/ATTACH` y
  comentarios que intenten encadenar sentencias.
- Se impone `LIMIT` si la consulta no lo trae.
- La conexión se abre en modo solo lectura.

## Roadmap

- [x] Núcleo text-to-SQL con guardrails y datos sintéticos
- [x] UI Streamlit con tabla y gráfica
- [ ] Conector Databricks SQL / Azure SQL
- [ ] Evaluación con set de preguntas doradas (exactitud de ejecución)
- [ ] Exportar resultado a Power BI / CSV
- [ ] Despliegue en Azure Container Apps

## Stack

Python · SQL · SQLite (demo) · Databricks · Azure · Power BI · Streamlit
