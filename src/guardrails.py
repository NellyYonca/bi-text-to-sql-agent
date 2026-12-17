"""Guardrails: solo SELECT de una sentencia, con LIMIT obligatorio."""
import re

FORBIDDEN = re.compile(
    r"\b(insert|update|delete|drop|alter|create|pragma|attach|detach|"
    r"replace|truncate|grant|revoke|vacuum|reindex)\b",
    re.IGNORECASE,
)


class UnsafeQuery(ValueError):
    pass


def validate(sql: str, max_rows: int = 500) -> str:
    cleaned = sql.strip().rstrip(";").strip()
    if not cleaned:
        raise UnsafeQuery("Consulta vacía.")
    if ";" in cleaned:
        raise UnsafeQuery("Solo se permite una sentencia.")
    if "--" in cleaned or "/*" in cleaned:
        raise UnsafeQuery("Comentarios no permitidos en la consulta.")
    if not re.match(r"(?is)^\s*(select|with)\b", cleaned):
        raise UnsafeQuery("Solo se permiten consultas SELECT.")
    if FORBIDDEN.search(cleaned):
        raise UnsafeQuery("La consulta contiene operaciones no permitidas.")
    if not re.search(r"(?i)\blimit\s+\d+", cleaned):
        cleaned = f"{cleaned} LIMIT {max_rows}"
    return cleaned
