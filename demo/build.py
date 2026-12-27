"""Puts the site together: the pages of frontend/, with the recording behind them.

What comes out is a folder of plain files that works from any address, so the
Pages of a fork need no settings. The pages are changed by exact replacements,
and one that no longer fits stops the build: a page would otherwise be published
that points at a server that isn't there.
"""
import hashlib
import json
import re
import shutil
from pathlib import Path

HERE = Path(__file__).parent
HERO = HERE.parent / "docs" / "readme" / "hero-dark.webp"         # the README opens with it too
HERO_SIZE = {"width": 2400, "height": 1350}
SERVER_ONLY = ("landing.html", "portal.html", "index.html", "sw.js", "kvn-push-sw.js", "manifest.webmanifest", "og.png", "favicon.svg")

STRIP = """
<div class="demo-strip" role="note">
  <b>نسخهٔ نمایشی</b>
  <span>آگهی‌ها، آدم‌ها و شماره‌ها ساختگی‌اند<i> و چیزی ذخیره نمی‌شود</i>.</span>
  <a href="{repo}" target="_blank" rel="noopener"><i>کد برنامه در </i>GitHub</a>
</div>"""

PICTURE = """</header>

<a class="demo-picture rv" href="dashboard/"><img src="demo/hero.webp" width="{width}" height="{height}" alt="پنل سورین‌فلو روی یک لپ‌تاپ و یک گوشی، کنار یک قرارداد امضاشده و کلید خانه، روبه‌روی شب تهران و برج میلاد"></a>"""

OPEN_SOURCE = """<section id="contact">
  <div class="eyebrow rv">OPEN SOURCE — متن‌باز</div>
  <h2 class="big rv rv-d1">کدش <span class="g">باز است</span></h2>
  <p class="lead rv rv-d2">این‌جا نسخهٔ نمایشی است. خود برنامه را از GitHub بردارید و روی سرور خودتان اجرا کنید.</p>
  <div class="contact-row">
    <div class="ccard rv"><div class="ic">💻</div><h4>کد برنامه</h4><p><a href="{repo}">GitHub</a></p></div>
    <div class="ccard rv rv-d1"><div class="ic">📖</div><h4>راهنمای نصب</h4><p><a href="{repo}/blob/main/docs/install.fa.md">فارسی، قدم‌به‌قدم</a></p></div>
    <div class="ccard rv rv-d2"><div class="ic">💬</div><h4>پرسش و پیشنهاد</h4><p><a href="{repo}/issues">Issues</a></p></div>
  </div>
</section>"""

NOT_FOUND = """<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="robots" content="noindex">
<title>این صفحه پیدا نشد — سورین‌فلو</title>
<base href="{site}">
<link rel="icon" type="image/svg+xml" href="favicon.svg">
<link rel="stylesheet" href="demo/demo.css?v={version}">
</head>
<body class="demo-lost">
<img src="favicon.svg" alt="" width="72" height="72">
<h1>این صفحه پیدا نشد</h1>
<p>شاید آدرس عوض شده باشد.</p>
<nav><a href="./">صفحهٔ اول</a><a href="dashboard/">پنل</a><a href="portal/">پورتال مشتریان</a></nav>
</body>
</html>
"""


# ── changing a page ──────────────────────────────────────────────────────────

def swap(text: str, old: str, new: str, times: int = 1) -> str:
    found = text.count(old)
    if found != times:
        raise SystemExit(f"demo/build.py expects {old!r} {times} time(s) and found {found}. The page has changed; "
                         "look at what it says now and bring the replacement in line.")
    return text.replace(old, new)


def between(text: str, start: str, end: str, new: str) -> str:
    """Replace one stretch, its first and last words included."""
    swap(text, start, start)
    before, _, rest = text.partition(start)
    if end not in rest:
        raise SystemExit(f"demo/build.py found {start!r} but no {end!r} after it.")
    return before + new + rest.partition(end)[2]


def landing(text: str, site: str, repo: str) -> str:
    text = between(text, '<script type="application/ld+json">', "</script>", "")            # a company and its phone
    text = between(text, '<section id="contact">', "</section>", OPEN_SOURCE.format(repo=repo))
    text = swap(text, "</header>", PICTURE.format(**HERO_SIZE))
    text = re.sub(r'(<meta name="robots" content=")[^"]*', r"\1noindex", text, count=1)      # the listings are invented
    text = swap(text, "https://sorinflow.com/og.png", f"{site}demo/card.jpg", 2)
    text = swap(text, "https://sorinflow.com/", site, 2)                                     # canonical and og:url
    text = swap(text, '<span class="ph-url">sorinflow.com/dashboard</span>', '<span class="ph-url">sorinflow/dashboard</span>')
    text = swap(text, '<a class="pill ghost-hide" href="#contact">تماس</a>', '<a class="pill ghost-hide" href="#contact">متن‌باز</a>')
    text = swap(text, '<a href="#contact">تماس با ما</a>', '<a href="#contact">متن‌باز</a>')
    text = swap(text, '<a href="https://github.com/sahandmusanezhad/sorinflow-data-manager" target="_blank" rel="noopener" style="display:inline-flex',
                f'<a href="{repo}" target="_blank" rel="noopener" style="display:inline-flex')
    text = swap(text, 'href="/favicon.svg"', 'href="favicon.svg"')
    text = swap(text, "/dashboard/icons/", "dashboard/icons/")
    text = swap(text, "url('/dashboard/css/fonts/", "url('dashboard/css/fonts/", 2)
    text = swap(text, 'href="/dashboard/"', 'href="dashboard/"', 4)
    return swap(text, 'href="/portal"', 'href="portal/"', 3)


def panel(text: str, repo: str) -> str:
    text = swap(text, '    <link rel="manifest" href="manifest.webmanifest">\n', "")
    text = swap(text, 'href="/favicon.svg"', 'href="../favicon.svg"')
    text = swap(text, 'href="/portal"', 'href="../portal/"')
    text = swap(text, 'href="/api/docs"', f'href="{repo}/blob/main/docs/api.md"')
    text = swap(text, "@sorinflow.com", "@example.com", 3)
    text = swap(text, "https://sorinflow.com/…", "https://example.com/…")
    return swap(text, '        <form id="login-step-1"',
                '        <p class="demo-door">نسخهٔ نمایشی: هر نام کاربری و رمزی درست است.</p>\n        <form id="login-step-1"')


def portal(text: str) -> str:
    text = swap(text, 'href="/favicon.svg"', 'href="../favicon.svg"')
    text = swap(text, "url('/dashboard/css/fonts/", "url('../dashboard/css/fonts/", 2)
    text = swap(text, 'src="/dashboard/js/portal.js', 'src="../dashboard/js/portal.js')
    return swap(text, 'href="/dashboard"', 'href="../dashboard/"')


def on_stage(text: str, page: str, up: str, first: str, repo: str, moment: str, version: str) -> str:
    """The scripts of the demo before all others, and the strip that says it is one."""
    text = re.sub(r"(\.(?:css|js)\?v=)\w+", rf"\g<1>{version}", text)                          # the panel's own files too
    robots = "" if '<meta name="robots"' in text else '\n<meta name="robots" content="noindex">'
    text = swap(text, '<meta charset="UTF-8">', f"""<meta charset="UTF-8">{robots}
<link rel="stylesheet" href="{up}demo/demo.css?v={version}">
<script src="{up}demo/answers.js?v={version}"></script>
<script src="{up}demo/demo.js?v={version}" data-page="{page}" data-moment="{moment}" data-version="{version}"></script>""")
    return swap(text, first, first + STRIP.format(repo=repo))


# ── the folder ───────────────────────────────────────────────────────────────

def _make_room(out: Path):
    there = sorted(p.name for p in out.iterdir()) if out.exists() else []
    if there and not (out / "demo" / "data" / "meta.json").exists():
        raise SystemExit(f"{out} holds {', '.join(there[:3])} and nothing this script has built. It would be emptied; choose another folder.")
    if there:
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)


def _version(*folders: Path) -> str:
    """Changes with the content, so that a browser never mixes the files of two sites."""
    content = hashlib.sha256()
    for file in sorted(f for folder in folders for f in folder.rglob("*") if f.is_file()):
        content.update(file.read_bytes())
    return content.hexdigest()[:10]


def build(frontend: Path, recording: Path, out: Path, site: str, repo: str) -> dict:
    site, repo = site.rstrip("/") + "/", repo.rstrip("/")
    moment, version = json.loads((recording / "meta.json").read_text(encoding="utf-8"))["moment"], _version(recording, HERE / "browser", frontend)
    _make_room(out)

    shutil.copytree(frontend, out / "dashboard", ignore=shutil.ignore_patterns(*SERVER_ONLY))
    shutil.copy(frontend / "favicon.svg", out)
    shutil.copytree(HERE / "images", out / "images" / "demo", ignore=shutil.ignore_patterns("*.md"))
    shutil.copytree(HERE / "browser", out / "demo")
    shutil.copy(HERO, out / "demo" / "hero.webp")
    shutil.copytree(recording, out / "demo" / "data", ignore=shutil.ignore_patterns("pages", "expected.json"))

    def recorded(name: str) -> str:
        return (recording / "pages" / name).read_text(encoding="utf-8")

    said = {"repo": repo, "moment": moment, "version": version}
    pages = {
        "index.html": on_stage(landing(recorded("landing.html"), site, repo), "landing", "", "<body>", **said),
        "dashboard/index.html": on_stage(panel(recorded("panel.html"), repo), "panel", "../", '<main id="main-content">', **said),
        "portal/index.html": on_stage(portal(recorded("portal.html")), "portal", "../", "<body>", **said),
        "404.html": NOT_FOUND.format(site=site, version=version),
    }
    app, visitors = out / "dashboard" / "js" / "app.js", out / "dashboard" / "js" / "portal.js"
    script = swap(app.read_text(encoding="utf-8"), "window.location.href = '/portal'", "window.location.href = '../portal/'", 2)
    script = swap(script, "'/dashboard/js/vendor/lottie_light.min.js'", "'js/vendor/lottie_light.min.js'")
    pages["dashboard/js/app.js"] = swap(script, "'/dashboard/assets/auth-mark.json?v=2'", "'assets/auth-mark.json?v=2'")
    pages["dashboard/js/portal.js"] = swap(visitors.read_text(encoding="utf-8"), 'href="/dashboard"', 'href="../dashboard/"', 2)
    for name, text in pages.items():
        file = out / name
        file.parent.mkdir(exist_ok=True)
        file.write_text(text, encoding="utf-8")

    files = [f for f in out.rglob("*") if f.is_file()]
    return {"files": len(files), "megabytes": round(sum(f.stat().st_size for f in files) / 1e6, 1), "version": version}
