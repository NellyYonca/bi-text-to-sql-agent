"""Genera datos sintéticos de seguros (determinista) en data/seguros.db."""
import random
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "seguros.db"

RAMOS = ["Autos", "Vida", "Salud", "Hogar", "Empresarial"]
REGIONES = ["Centro", "Norte", "Sur", "Occidente", "Oriente"]
CANALES = ["Agentes", "Digital", "Bancaseguros", "Directo"]
AGENTES = [f"Agente {i:02d}" for i in range(1, 21)]


def build(db_path: Path = DB_PATH) -> Path:
    rng = random.Random(42)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    con = sqlite3.connect(db_path)
    con.executescript((ROOT / "src" / "schema.sql").read_text())
    con.executemany("INSERT INTO dim_ramo VALUES (?,?)", list(enumerate(RAMOS, 1)))
    con.executemany("INSERT INTO dim_region VALUES (?,?)", list(enumerate(REGIONES, 1)))
    con.executemany("INSERT INTO dim_canal VALUES (?,?)", list(enumerate(CANALES, 1)))
    con.executemany(
        "INSERT INTO dim_agente VALUES (?,?,?)",
        [(i, nombre, rng.randint(1, len(REGIONES))) for i, nombre in enumerate(AGENTES, 1)],
    )
    polizas = []
    for pid in range(1, 4001):
        anio = rng.choice([2024, 2025, 2025, 2025])
        mes, dia = rng.randint(1, 12), rng.randint(1, 28)
        ramo = rng.randint(1, len(RAMOS))
        base = [18000, 24000, 32000, 9000, 85000][ramo - 1]
        polizas.append((
            pid, f"{anio}-{mes:02d}-{dia:02d}", ramo,
            rng.randint(1, len(REGIONES)), rng.randint(1, len(CANALES)),
            rng.randint(1, len(AGENTES)),
            round(base * rng.uniform(0.6, 1.8), 2),
            rng.choices(["activa", "cancelada", "vencida"], weights=[8, 1, 1])[0],
        ))
    con.executemany("INSERT INTO fact_polizas VALUES (?,?,?,?,?,?,?,?)", polizas)
    siniestros = []
    for sid in range(1, 1501):
        anio = rng.choice([2024, 2025, 2025])
        mes, dia = rng.randint(1, 12), rng.randint(1, 28)
        ramo = rng.randint(1, len(RAMOS))
        base = [16000, 42000, 14000, 9000, 75000][ramo - 1]
        siniestros.append((
            sid, f"{anio}-{mes:02d}-{dia:02d}", ramo,
            rng.randint(1, len(REGIONES)),
            round(base * rng.uniform(0.2, 2.4), 2),
        ))
    con.executemany("INSERT INTO fact_siniestros VALUES (?,?,?,?,?)", siniestros)
    con.commit()
    con.close()
    return db_path


if __name__ == "__main__":
    print(f"Base sintética creada en {build()}")
