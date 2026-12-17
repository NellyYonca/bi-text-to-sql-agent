"""Generador text-to-SQL.

Modo demo: reglas en español sobre el modelo de seguros.
Modo LLM: Azure OpenAI si están las variables de entorno (ver README).
Ambos modos pasan por guardrails antes de ejecutar.
"""
import os
import re
import unicodedata


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in text if not unicodedata.combining(c))


def _year(q: str) -> int:
    m = re.search(r"\b(20\d{2})\b", q)
    return int(m.group(1)) if m else 2025


def _top(q: str, default: int = 5) -> int:
    m = re.search(r"\btop\s*(\d+)|\blos\s+(\d+)\b|\b(\d+)\s+(agentes|ramos|regiones|canales)\b", q)
    if m:
        return int(next(g for g in m.groups() if g))
    return default


SCHEMA_CONTEXT = """
Tablas:
dim_ramo(ramo_id, ramo), dim_region(region_id, region),
dim_canal(canal_id, canal), dim_agente(agente_id, agente, region_id),
fact_polizas(poliza_id, fecha_emision, ramo_id, region_id, canal_id,
             agente_id, prima_emitida, estado),
fact_siniestros(siniestro_id, fecha_siniestro, ramo_id, region_id, monto)
Fechas en formato YYYY-MM-DD. Usa strftime('%Y', fecha) para el año.
"""


def generate_with_rules(question: str) -> tuple[str, str]:
    """Devuelve (sql, explicación). Lanza ValueError si no entiende."""
    q = _norm(question)
    year = _year(q)

    if "siniestralidad" in q or ("siniestros" in q and "prima" in q and "region" in q):
        sql = f"""
        SELECT r.region,
               ROUND(SUM(p.prima_emitida), 2) AS prima_emitida,
               ROUND(COALESCE(s.monto, 0), 2) AS siniestros,
               ROUND(100.0 * COALESCE(s.monto, 0) / SUM(p.prima_emitida), 2)
                   AS siniestralidad_pct
        FROM fact_polizas p
        JOIN dim_region r ON r.region_id = p.region_id
        LEFT JOIN (
            SELECT region_id, SUM(monto) AS monto FROM fact_siniestros
            WHERE strftime('%Y', fecha_siniestro) = '{year}'
            GROUP BY region_id
        ) s ON s.region_id = p.region_id
        WHERE strftime('%Y', p.fecha_emision) = '{year}'
        GROUP BY r.region
        ORDER BY siniestralidad_pct DESC
        """
        return sql, f"Siniestralidad (siniestros/prima) por región en {year}."

    if "agente" in q:
        n = _top(q)
        sql = f"""
        SELECT a.agente, ROUND(SUM(p.prima_emitida), 2) AS prima_emitida,
               COUNT(*) AS polizas
        FROM fact_polizas p
        JOIN dim_agente a ON a.agente_id = p.agente_id
        WHERE strftime('%Y', p.fecha_emision) = '{year}'
        GROUP BY a.agente
        ORDER BY prima_emitida DESC
        LIMIT {n}
        """
        return sql, f"Top {n} agentes por prima emitida en {year}."

    if "mes" in q:
        sql = f"""
        SELECT strftime('%Y-%m', p.fecha_emision) AS mes,
               ROUND(SUM(p.prima_emitida), 2) AS prima_emitida,
               COUNT(*) AS polizas
        FROM fact_polizas p
        WHERE strftime('%Y', p.fecha_emision) = '{year}'
        GROUP BY mes ORDER BY mes
        """
        return sql, f"Prima emitida y pólizas por mes en {year}."

    if "polizas activas" in q or ("cuantas polizas" in q and "canal" in q):
        sql = """
        SELECT c.canal, COUNT(*) AS polizas_activas
        FROM fact_polizas p
        JOIN dim_canal c ON c.canal_id = p.canal_id
        WHERE p.estado = 'activa'
        GROUP BY c.canal ORDER BY polizas_activas DESC
        """
        return sql, "Pólizas activas por canal de venta."

    dimension = None
    if "ramo" in q:
        dimension = ("dim_ramo", "ramo_id", "ramo")
    elif "region" in q:
        dimension = ("dim_region", "region_id", "region")
    elif "canal" in q:
        dimension = ("dim_canal", "canal_id", "canal")

    if dimension and ("prima" in q or "ventas" in q or "emitida" in q):
        table, key, label = dimension
        sql = f"""
        SELECT d.{label}, ROUND(SUM(p.prima_emitida), 2) AS prima_emitida,
               COUNT(*) AS polizas
        FROM fact_polizas p
        JOIN {table} d ON d.{key} = p.{key}
        WHERE strftime('%Y', p.fecha_emision) = '{year}'
        GROUP BY d.{label}
        ORDER BY prima_emitida DESC
        """
        return sql, f"Prima emitida por {label} en {year}."

    if "siniestros" in q and dimension:
        table, key, label = dimension
        sql = f"""
        SELECT d.{label}, ROUND(SUM(s.monto), 2) AS monto_siniestros,
               COUNT(*) AS siniestros
        FROM fact_siniestros s
        JOIN {table} d ON d.{key} = s.{key}
        WHERE strftime('%Y', s.fecha_siniestro) = '{year}'
        GROUP BY d.{label}
        ORDER BY monto_siniestros DESC
        """
        return sql, f"Siniestros por {label} en {year}."

    raise ValueError(
        "No entendí la pregunta. Prueba con prima por ramo/región/canal, "
        "top agentes, siniestralidad por región, pólizas activas por canal "
        "o prima por mes."
    )


def generate_with_llm(question: str) -> tuple[str, str]:
    """Azure OpenAI opcional; requiere variables de entorno del README."""
    import json
    import urllib.request

    endpoint = os.environ["AZURE_OPENAI_ENDPOINT"].rstrip("/")
    deployment = os.environ["AZURE_OPENAI_DEPLOYMENT"]
    url = (f"{endpoint}/openai/deployments/{deployment}"
           "/chat/completions?api-version=2024-06-01")
    body = json.dumps({
        "messages": [
            {"role": "system", "content":
             "Eres un analista de BI. Genera SOLO una consulta SQLite SELECT "
             "válida, sin explicación ni markdown.\n" + SCHEMA_CONTEXT},
            {"role": "user", "content": question},
        ],
        "temperature": 0,
    }).encode()
    req = urllib.request.Request(url, data=body, headers={
        "Content-Type": "application/json",
        "api-key": os.environ["AZURE_OPENAI_API_KEY"],
    })
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    sql = data["choices"][0]["message"]["content"].strip()
    sql = re.sub(r"^```(?:sql)?|```$", "", sql, flags=re.M).strip()
    return sql, "Consulta generada con Azure OpenAI y validada con guardrails."


def generate(question: str) -> tuple[str, str]:
    if os.getenv("AZURE_OPENAI_ENDPOINT") and os.getenv("AZURE_OPENAI_API_KEY"):
        return generate_with_llm(question)
    return generate_with_rules(question)
