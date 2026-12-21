from pathlib import Path
import sys
import duckdb
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))


@pytest.fixture(scope="session")
def db():
    con = duckdb.connect(str(ROOT / "zippto.duckdb"), read_only=True)
    yield con
    con.close()


def one(con, sql):
    return con.execute(sql).fetchall()[0][0]
