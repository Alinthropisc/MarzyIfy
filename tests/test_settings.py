import pytest

from marzyify.config.settings import DatabaseDriver, DatabaseSettings


@pytest.mark.parametrize(
    ("driver", "expected_prefix"),
    [
        (DatabaseDriver.POSTGRES, "postgresql+asyncpg://"),
        (DatabaseDriver.MYSQL, "mysql+aiomysql://"),
        (DatabaseDriver.MSSQL, "mssql+aioodbc://"),
    ],
)
def test_dsn_includes_driver_and_default_port(driver, expected_prefix):
    s = DatabaseSettings(driver=driver, user="u", password="p", host="h", name="db")
    assert s.dsn.startswith(expected_prefix)
    assert "@h:" in s.dsn
    assert s.dsn.endswith("/db")


def test_sqlite_dsn_has_no_credentials():
    s = DatabaseSettings(driver=DatabaseDriver.SQLITE, name="app.db")
    assert s.dsn == "sqlite+aiosqlite:///app.db"
