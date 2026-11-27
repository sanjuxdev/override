import asyncio
from pathlib import Path

from sqlalchemy import text

from app.db.session import get_engine

SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


async def apply_schema() -> None:
    sql = SCHEMA_PATH.read_text(encoding="utf-8")
    engine = get_engine()
    async with engine.begin() as conn:
        for statement in sql.split(";"):
            stmt = statement.strip()
            if stmt:
                await conn.execute(text(stmt))
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(apply_schema())
