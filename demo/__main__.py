"""python -m demo: from an empty database to a folder any web server can serve.

DATABASE_URL has to name a PostgreSQL database ending in _demo, REDIS_URL an
empty Redis database. demo/README.md has the commands. What comes out is opened
in a browser by demo/check.py.
"""
import argparse
import asyncio
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from demo import stage

FRONTEND = Path("frontend")


async def fill(work: Path, now: datetime, fresh: bool) -> dict:
    """Let the application set up its tables, then move the agency in."""
    from sqlalchemy import text

    from app.database import async_session_maker, engine, init_db
    from demo import outside
    from demo.office import Office

    outside.leave_files(work, now)
    attempts = outside.plug_in(work)
    if fresh:
        async with engine.begin() as db:
            await db.execute(text("DROP SCHEMA public CASCADE"))
            await db.execute(text("CREATE SCHEMA public"))
    await init_db()
    async with async_session_maker() as db:
        counts = await Office(db, now).move_in()
    await engine.dispose()
    if attempts:
        raise SystemExit(f"The application tried to reach the network: {', '.join(sorted(set(attempts)))}")
    return counts


async def redis(clear: bool = False) -> None:
    """Whatever is in it could be shown on a public page, so it has to be empty;
    and what is in it afterwards is ours to throw away."""
    from redis import asyncio as aioredis
    async with aioredis.from_url(os.environ.get("REDIS_URL", "redis://localhost:6379/0")) as store:
        if clear:
            await store.flushdb()
        elif await store.dbsize():
            raise SystemExit("The Redis database in REDIS_URL is not empty. Give the demo one of its own, "
                             "redis://localhost:6379/15 for example.")


def main():
    ask = argparse.ArgumentParser(prog="python -m demo", description="Builds the live demo.")
    ask.add_argument("--out", default="_demo", type=Path, help="where everything is put (default: _demo)")
    ask.add_argument("--site", default="http://127.0.0.1:8080/", help="the address the site will be opened at")
    ask.add_argument("--repo", default="https://github.com/sahandmusanezhad/sorinflow-data-manager",
                     help="where the links to the code go")
    ask.add_argument("--jobs", default=os.cpu_count(), type=int, help="processes to record with")
    ask.add_argument("--fresh", action="store_true", help="empty the _demo database first")
    ask.add_argument("--only-site", action="store_true", help="put the site together again from the last recording")
    args = ask.parse_args()

    from demo.build import build
    recording = args.out / "recording"
    if not args.only_site:
        stage.prepare(args.out / "work")
        from loguru import logger
        import app.main  # noqa: F401  (its log handlers have to exist before they can be removed)
        logger.remove()

        from demo.record import record
        now, started = datetime.now(timezone.utc).replace(microsecond=0), time.monotonic()
        asyncio.run(redis())
        print("moved in:", asyncio.run(fill(args.out / "work", now, args.fresh)), flush=True)
        print("recorded:", record(args.out / "work", recording, args.jobs, now), f"in {time.monotonic() - started:.0f} s")
        asyncio.run(redis(clear=True))
    print("built:", build(FRONTEND, recording, args.out / "site", args.site, args.repo))


if __name__ == "__main__":
    main()
