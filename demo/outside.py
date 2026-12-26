"""What the application sees around it while it is being recorded.

The panel shows more than its database: the credit left at the SMS provider, the
machine it runs on, last night's backup, a sentence from a language model. Those
are invented too, each at the one place where the application reads it, so that
everything after that is the application's own work.

Nothing may leave the machine. An attempt fails, is written down, and stops the
recording at the end.
"""
import json
import os
import random
import re
import shutil
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

from demo.stage import TEHRAN

MB, GB = 1024 ** 2, 1024 ** 3
VISITOR_ADDRESS = "203.0.113.77"        # who the server thinks is asking
CHAT = "100200300"

WHY = {     # the explainer's sentence, by how well a listing fits
    85: ("هم منطقه جور است هم بودجه؛ اول همین را نشان بده.", "نزدیک‌ترین گزینه به خواستهٔ مشتری.",
         "متراژ و قیمت هر دو می‌خواند."),
    70: ("بودجه می‌خواند؛ برای بازدید دوم خوب است.", "کمی با متراژ دلخواه فاصله دارد، ولی قیمتش مناسب است.",
         "محله نزدیک است و قیمت در محدوده."),
    50: ("قیمت نزدیک است، ولی دقیقاً همان محله نیست.", "اگر گزینهٔ اول نشد، ارزش یک تماس دارد.",
         "متراژ بیشتر است؛ قیمت جای مذاکره دارد."),
    0: ("با خواسته فاصله دارد؛ فقط برای مقایسه.", "منطقه فرق می‌کند، پیشنهاد اول نباشد.",
        "فقط اگر چیز بهتری نبود."),
}


def nights(now: datetime, how_many: int = 9) -> list:
    """The last nightly backups, newest first: when, the file's name, its size in KB."""
    last = now.astimezone(TEHRAN).replace(hour=3, minute=30, second=4, microsecond=0)
    if last > now:
        last -= timedelta(days=1)
    return [(at, f"sorinflow-backup-{at.astimezone(timezone.utc):%Y%m%d-%H%M}.json.gz", 3412 - 38 * n)
            for n, at in enumerate(last - timedelta(days=n) for n in range(how_many))]


def offsite(now: datetime) -> dict:
    """How the copy of last night's backup reached Telegram, as the backup service writes it down."""
    at, file, size = nights(now)[0]
    return {"at": (at + timedelta(seconds=21)).isoformat(timespec="seconds"), "ok": True, "file": file,
            "size_kb": size, "delivered": [CHAT], "error": ""}


def leave_files(work: Path, now: datetime) -> None:
    """The files a server that has been running for a while would have on its disk."""
    data = work / "data"
    (data / "backups").mkdir(parents=True, exist_ok=True)
    for at, name, size in nights(now):
        with open(data / "backups" / name, "wb") as f:
            f.truncate(size * 1024)
        os.utime(data / "backups" / name, (at.timestamp(), at.timestamp()))

    runs = [{"stamp": f"{at:%Y%m%d}-0400", "parts": 2, "bytes": 71 * MB - n * MB,
             "sent": {"ok": True, "delivered": [CHAT], "error": "", "via": ["relay"],
                      "at": (at + timedelta(minutes=34)).isoformat(timespec="seconds")}}
            for n, (at, _, _) in enumerate(nights(now, 5))]
    (data / "dr-status.json").write_text(
        json.dumps({"last_run": runs[0], "history": runs[1:], "last_alert": None}), encoding="utf-8")

    (work / "server-logs").mkdir(exist_ok=True)
    (work / "server-logs" / "scraper.log").write_text(
        "\n".join(log_lines(now.astimezone(TEHRAN))) + "\n", encoding="utf-8")


def log_lines(now: datetime) -> list:
    """The scraper's log of the run that is under way, in the application's own format."""
    dice = random.Random(77)

    def line(minutes, message, level="INFO", where="scrape:4120"):
        at = now - timedelta(minutes=minutes)
        return f"{at:%Y-%m-%d %H:%M:%S} | {level: <8} | app.scraper.divar_scraper:{where} - {message}"

    lines = [
        line(312, "[run] karaj / buy-apartment — 80 listings, account 0912***0001"),
        line(290, "[run] finished: 13 new, 58 updated, 9 skipped"),
        line(19, "[run] tehran / buy-apartment — 120 listings, accounts 0912***0001, 0912***0011"),
        line(18.6, "Session restored successfully", where="restore_session:1312"),
        line(17.9, "[api] 120 listings match these filters"),
    ]
    for n in range(77):
        minutes = 17.5 - n * .222
        code = f"sample{265 + n:05d}"
        kind = dice.choices(("new", "updated", "chat"), (24, 41, 6))[0]
        if n == 31:
            lines += [
                line(10.8, "[rotate] 0912***0001 reached its share — moving on to 0912***0011", where="rotate_account:2208"),
                line(10.1, "[otp] Divar moved to the code screen — the SMS is on its way", "WARNING", "wait_for_code:2540"),
                line(9.98, "[otp] code received from the phone «شیائومی دفتر» after 5.2 s", where="wait_for_code:2611"),
            ]
        lines.append(line(minutes, {
            "new": f"[item] {code} saved — phone revealed",
            "updated": f"[item] {code} already known — price checked",
            "chat": f"[item] {code} saved — the poster takes contact through chat only"}[kind], where="scrape_listing:3340"))
    lines += [line(3.4, "[price] 1184 moved: 16.9 → 15.7 billion", where="store:4405"),
              line(.4, "[run] 77 of 120 — 24 new, 41 updated, 7 skipped, 1 failed")]
    return sorted(lines, key=lambda text: text[:19])


def machine() -> dict:
    """Load, memory and swap of an ordinary small server, in the shape monitoring reads them."""
    return {"cpu_count": 4, "cpu_limit_cores": 2.0, "cpu_usage_usec": 41_872_330_115,
            "memory_used_bytes": 1_214 * MB, "memory_limit_bytes": 3 * GB,
            "host_memory_total_bytes": 8 * GB, "host_memory_used_bytes": 4_310 * MB,
            "swap_total_bytes": 4 * GB, "swap_used_bytes": 268 * MB, "swap_used_percent": 6.5,
            "load_1m": .42, "load_5m": .38, "load_15m": .35}


def counters() -> dict:
    """What the running server has counted since it started."""
    return {"requests": 184_213.0, "errors": 6.0, "latency_sum": 7_921.4, "latency_count": 184_213.0,
            "reveals": 412.0, "challenges": 9.0, "rotations": 17.0, "challenge_budget_sum": 371.0,
            "challenge_budget_count": 9.0, "cpu_seconds": 41_872.3, "rss_bytes": 512.0 * MB}


def explain(prompt: str) -> dict:
    """One sentence for every listing in the explainer's question."""
    results = []
    for number, score in re.findall(r"^- id=(\d+) .*امتیاز تطابق: (\d+)٪$", prompt, re.M):
        choices = next(sentences for least, sentences in WHY.items() if int(score) >= least)
        results.append({"id": int(number), "reason": choices[int(number) % len(choices)]})
    return {"results": results}


def plug_in(work: Path) -> list:
    """Put the invented surroundings in place, in this process. Returns the list
    that every attempt to reach the network is written into."""
    import httpx

    from app import metrics
    from app.api.routes import monitoring
    from app.config import get_settings
    from app.services import backup_service, llm, sms_service

    attempts = []

    async def unplugged(_, request):
        attempts.append(f"{request.method} {request.url.host}")
        raise httpx.ConnectError("The demo is recorded without a network", request=request)

    async def provider(api_key, action, method, params):
        if (action, method) != ("account", "info"):
            attempts.append(f"sms {action}/{method}")
            raise sms_service.SmsError(409, "The demo is recorded without a network")
        return [{"remaincredit": 1_840_000, "expiredate": int(time.time()) + 214 * 86400, "type": "Master"}]

    async def model(job, messages, *, agent, **_):
        if agent != "explainer":
            raise llm.LLMError("no model behind the demo")
        return {"data": explain(messages[-1]["content"])}

    async def no_vectors(*_, **__):
        raise llm.LLMError("no model behind the demo")

    async def divar_answers():
        return {"divar": {"up": True, "status": 200, "setup_ms": 184.6}}

    system = {"os": "Linux 6.8.0", "python": "3.12.3", "arch": "x86_64", "hostname": "sorinflow-demo",
              "distro": "Ubuntu 22.04.5 LTS", "distro_is_container": True, "host_uptime_seconds": 34 * 86400 + 5_220}

    httpx.AsyncHTTPTransport.handle_async_request = unplugged
    sms_service._call = provider
    llm.chat, llm.embed = model, no_vectors
    backup_service.BACKUP_DIR = work / "data" / "backups"
    get_settings().logs_path = str(work / "server-logs")        # not the log this very run is writing
    metrics.snapshot = counters
    monitoring._system_info = lambda: dict(system)
    monitoring._read_resources = machine
    monitoring._check_reachability = divar_answers
    monitoring._STARTED = time.time() - 6 * 86400 - 11_340
    shutil.disk_usage = lambda _: SimpleNamespace(total=78 * GB, used=31 * GB, free=47 * GB)
    return attempts
