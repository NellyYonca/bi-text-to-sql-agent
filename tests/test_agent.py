import pytest

from src.agent import ask
from src.guardrails import UnsafeQuery, validate
from src.seed import build


@pytest.fixture(scope="module")
def db(tmp_path_factory):
    return build(tmp_path_factory.mktemp("db") / "test.db")


def test_prima_por_ramo(db):
    a = ask("¿Cuál fue la prima emitida por ramo en 2025?", db)
    assert a.columns[0] == "ramo"
    assert len(a.rows) == 5
    assert all(row[1] > 0 for row in a.rows)


def test_top_agentes(db):
    a = ask("Muéstrame los 5 agentes con mayor prima en 2025", db)
    assert len(a.rows) == 5
    primas = [row[1] for row in a.rows]
    assert primas == sorted(primas, reverse=True)


def test_siniestralidad(db):
    a = ask("¿Cuál es la siniestralidad por región?", db)
    assert "siniestralidad_pct" in a.columns
    assert len(a.rows) == 5


def test_polizas_activas_canal(db):
    a = ask("¿Cuántas pólizas activas hay por canal de venta?", db)
    assert len(a.rows) == 4


def test_prima_por_mes(db):
    a = ask("Prima por mes en 2025", db)
    assert len(a.rows) == 12


def test_guardrails_bloquea_dml():
    with pytest.raises(UnsafeQuery):
        validate("DELETE FROM fact_polizas")
    with pytest.raises(UnsafeQuery):
        validate("SELECT 1; DROP TABLE fact_polizas")
    with pytest.raises(UnsafeQuery):
        validate("SELECT * FROM fact_polizas -- comentario")


def test_guardrails_agrega_limit():
    assert validate("SELECT 1").endswith("LIMIT 500")


def test_pregunta_no_entendida(db):
    with pytest.raises(ValueError):
        ask("¿Qué tiempo hace hoy?", db)
