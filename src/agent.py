"""Agente de BI text-to-SQL: pregunta -> SQL seguro -> tabla + explicación."""
import sqlite3
import sys
from dataclasses import dataclass
from pathlib import Path

from src.generator import generate
from src.guardrails import validate
from src.seed import DB_PATH, build


@dataclass
class Answer:
    question: str
    sql: str
    explanation: str
    columns: list
    rows: list


def ask(question: str, db_path: Path = DB_PATH) -> Answer:
    if not Path(db_path).exists():
        build(Path(db_path))
    sql, explanation = generate(question)
    safe_sql = validate(sql)
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        cur = con.execute(safe_sql)
        columns = [d[0] for d in cur.description]
        rows = cur.fetchall()
    finally:
        con.close()
    return Answer(question, safe_sql.strip(), explanation, columns, rows)


def _print(answer: Answer) -> None:
    print(f"\n{answer.explanation}\n")
    print(" | ".join(answer.columns))
    print("-" * 60)
    for row in answer.rows:
        print(" | ".join(str(v) for v in row))
    print("\nSQL usado:\n" + answer.sql)


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "¿Cuál fue la prima emitida por ramo en 2025?"
    _print(ask(question))
