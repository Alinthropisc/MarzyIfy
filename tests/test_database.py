import pytest
from sqlalchemy import text

from marzyify.config.settings import DatabaseDriver, DatabaseSettings
from marzyify.database.engine import Database


@pytest.fixture
def sqlite_db(tmp_path):
    settings = DatabaseSettings(
        driver=DatabaseDriver.SQLITE, name=str(tmp_path / "t.db")
    )
    return Database(settings)


async def test_session_commits_and_releases(sqlite_db):
    async with sqlite_db.session() as session:
        result = await session.execute(text("select 1"))
        assert result.scalar_one() == 1
    await sqlite_db.dispose()


async def test_session_rolls_back_on_error(sqlite_db):
    with pytest.raises(RuntimeError):
        async with sqlite_db.session() as session:
            await session.execute(text("select 1"))
            raise RuntimeError("boom")
    await sqlite_db.dispose()
