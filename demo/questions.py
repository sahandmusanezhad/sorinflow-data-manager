"""What the pages ask the application.

Only the questions are listed. What the answers look like is the application's
business, and nothing here has to change when they do. A question that is missing
is noticed twice: tests/test_demo_site.py reads the addresses out of frontend/,
and demo/check.py opens every page and looks for one that stayed unanswered.
"""
import random
from datetime import datetime, timedelta
from urllib.parse import urlencode

from demo.stage import TEHRAN

# Asked word for word, with one answer whatever the visitor does.
FIXED = """
/users/me  /users/me/totp/status  /users/me/ip  /users/me/phone-gate  /users  /users/permissions/catalog
/auth/cookies?mine=1  /auth/registry  /stats/dashboard  /stats/health  /stats/today
/properties/visual/overview  /scraper/cities  /scraper/categories  /scraper/schedules  /scraper/otp-pending
/ai/status  /ai/overview  /ai/usage?limit=30  /ai/photo/status  /ai/embed/status  /ai/reader/status
/ai/assistant/status  /ai/assistant/log?limit=20  /ai/assistant/log?limit=30
/backup/status  /backup/dr  /backup/digest  /proxies  /proxies?active_only=true  /maintenance  /gcp/status
/forwarder/devices  /portal/admin/tickets?status=pending
/crm/stats  /crm/sms/logs?limit=50  /crm/calls/today?limit=40  /crm/calls/summary?days=1
/crm/matches?status=new&limit=40  /crm/matches/summary  /crm/calendar/upcoming?days=7&limit=8
/crm/price-drops?status=new&limit=40  /crm/price-drops/summary
/crm/insights?days=14  /crm/insights?days=30  /crm/insights?days=90
/filing/cabinets  /filing/overview  /filing/tags
/monitoring/client-errors?limit=60  /monitoring/overview  /monitoring/live  /monitoring/cookies
/sms/account  /sms/stats  /sms/settings  /sms/audiences
/email/audiences  /email/stats  /email/settings  /email/templates  /public/auth/status  /public/stats
""".split()

# The customer portal asks these, signed in as somebody else.
OF_THE_VISITOR = ("/portal/me", "/portal/requests/mine")

# Refused to the owner as well: the page knows what to do with that.
REFUSED = {"/auth/registry": 403}

# Longer than one answer can be; the recorder adds the newest rows of every agent.
LEDGER = "/ai/log?limit=100"

# Whole lists, in the order the application keeps them. In the browser they are
# searched, filtered and cut into pages by demo/browser/answers.js.
LISTS = {
    "properties": "/properties?size=100",
    "leads": "/crm/leads?limit=500",
    "customers": "/crm/customers?limit=500&sort=newest",
    "customers-oldest": "/crm/customers?limit=500&sort=oldest",
    "customers-name": "/crm/customers?limit=500&sort=name",
    "contacts": "/crm/contacts?limit=500",
    "deals": "/crm/deals?limit=500",
    "tasks": "/crm/tasks?limit=500",
    "reminders": "/crm/reminders?limit=500",
    "notes": "/crm/notes?limit=500",
    "scores": "/crm/dpa?limit=500",
    "files": "/filing/files?limit=300&archived=false",
    "archive": "/filing/files?limit=300&archived=true",
    "runs": "/scraper/jobs?limit=100",
    "sms": "/sms/messages?limit=200",
    "events": "/sms/events?limit=500",
    "inbox": "/sms/events?limit=500&stage=inbound",
    "emails": "/email/messages?limit=200",
    "calls-to-ai": LEDGER,
    "requests": "/portal/admin/requests?limit=200",
    "log": "/stats/logs?lines=1000",
}

# One record at a time: address → the list its ids come from, and their name there.
ONE = {
    "/crm/leads/{id}": ("leads", "id"),
    "/crm/customers/{id}": ("customers", "id"),
    "/crm/contacts/{id}": ("contacts", "id"),
    "/crm/deals/{id}": ("deals", "id"),
    "/crm/tasks/{id}": ("tasks", "id"),
    "/crm/dpa/{id}": ("scores", "id"),
    "/crm/activity/lead/{id}": ("leads", "id"),
    "/crm/match/property/{id}?limit=12": ("properties", "id"),
    "/crm/match/property/{id}/customers?limit=12": ("properties", "id"),
    "/crm/match/customer/{id}?limit=12": ("customers", "id"),
    "/filing/files/{id}": ("files", "id"),
    "/filing/files/{id}/share": ("files", "id"),
    "/ai/photo/{id}": ("properties", "id"),
    "/scraper/jobs/{id}/events": ("runs", "job_id"),
    "/scraper/jobs/{id}/skipped": ("runs", "job_id"),
}

# The same, with ids that are read off other answers while recording.
FOUND_ON_THE_WAY = ("/crm/calendar/{id}", "/crm/matches/{id}/sms", "/forwarder/devices/{id}/config")


def calendar(now: datetime) -> str:
    """Every appointment there is; the grid of any month is cut out of it."""
    def day(offset):
        return f"{now.astimezone(TEHRAN) + timedelta(days=offset):%Y-%m-%dT00:00:00}"
    return "/crm/calendar?" + urlencode({"date_from": day(-400), "date_to": day(400)}, safe=":")


# ── questions with a known answer ────────────────────────────────────────────

def to_compare(rows: dict, now: datetime, how_many: int = 28) -> list:
    """Questions a visitor could ask by searching and filtering. The recorder
    writes down the application's answers and demo/check.py asks the browser the
    same: every filter alone, then `how_many` handfuls of them at once per list."""
    dice = random.Random(1405)
    first = {name: [r for r in rows[name] if r] for name in rows}

    def values(name, *fields):
        return sorted({str(r[f]) for r in first[name] for f in fields if r.get(f) not in (None, "")})

    def some(name, field, n=4):
        found = values(name, field)
        return dice.sample(found, min(n, len(found)))

    def money(name, *fields):
        found = sorted(int(v) for f in fields for v in values(name, f))
        return [found[int(len(found) * share)] for share in (.2, .5, .8)]

    def day(offset):
        return f"{now.astimezone(TEHRAN) + timedelta(days=offset):%Y-%m-%d}"

    def written(numbers):
        """Phone numbers the ways people type them. The last four digits will do as well."""
        persian = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
        return [way for n in numbers for way in (n, n.translate(persian), f"{n[:4]} {n[4:7]} {n[7:]}", f"+98{n[1:]}", n[-4:])]

    words = ["نورگیر", "سه‌خوابه", "متر", "ZZZ", "%", "_", "0912000", "sample00346"]
    codes = ["1345", "۱۳۴۵", "99999"]
    yes = ["true"]
    lists = {
        "/properties": (dict(page=[1, 2, 5, 40], size=[20]), dict(
            search=words + codes + [" پونک ", "۱۲۰"] + some("properties", "district") + written(some("properties", "phone_number", 2)),
            city=values("properties", "city_name"),
            category=values("properties", "category_name") + ["آپارتمان"], listing_type=["buy", "rent"],
            min_deposit=money("properties", "deposit"), max_deposit=money("properties", "deposit"),
            min_rent_price=money("properties", "rent_price"), max_rent_price=money("properties", "rent_price"))),
        "/crm/leads": (dict(limit=[25], offset=[0, 25, 200, 500]), dict(
            status=["new", "contacted", "visit", "contract_meeting", "qualified", "closed", "rented", "rejected"],
            search=words + codes + some("leads", "seller_name") + written(some("leads", "phone_number", 2)) + some("leads", "district"),
            category=values("leads", "category_name") + ["آپارتمان"], notified=["true", "false"],
            advertiser=["personal", "agency"], property_kind=["apartment", "villa", "old_house", "land", "shop", "office"],
            date_from=[day(0), day(-6), day(-30)], date_to=[day(0), day(-3)],
            price_min=money("leads", "price"), price_max=money("leads", "price"))),
        "/crm/customers": (dict(limit=[100], sort=["newest", "oldest", "name"]), dict(
            search=words + some("customers", "full_name") + written(some("customers", "mobile1", 2)) + some("customers", "desired_district"),
            temperature=["hot", "warm", "cold"], source=["in_person", "portal", "divar", "referral"])),
        "/crm/contacts": (dict(limit=[200]), dict(
            search=words + some("contacts", "name") + written(some("contacts", "phone", 2)),
            contact_type=["owner", "landlord", "tenant", "seeker", "builder", "agency"], category=["VIP", "normal", "cold"])),
        "/crm/deals": (dict(limit=[100]), dict(status=["new", "negotiating", "contract", "closed", "cancelled"])),
        "/crm/tasks": (dict(limit=[100]), dict(status=["todo", "in_progress", "done"], priority=["urgent", "high", "medium", "low"])),
        "/crm/reminders": (dict(limit=[100]), dict(is_sent=["true", "false"])),
        "/crm/notes": (dict(limit=[100]), {}),
        "/crm/dpa": (dict(limit=[100]), dict(search=["ZZZ", "سارا", *some("scores", "agent_name", 2)])),
        "/crm/calendar": (dict(date_from=[f"{day(n)}T00:00:00" for n in (-34, -6, 0)], date_to=[f"{day(n)}T00:00:00" for n in (1, 8, 36)]),
                          dict(event_type=values("calendar", "event_type") + ["zzz"])),
        "/filing/files": (dict(limit=[60], offset=[0, 60, 300], archived=["false", "true"]), dict(
            unfiled=yes, binder_id=values("files", "binder_id") + ["999"], tag=sorted({t for r in first["files"] for t in r["tags"]})[:4] + ["ZZZ"],
            search=words + codes + some("files", "seller_name") + written(some("files", "phone_number", 2)) + ["فوری"],
            price_min=money("files", "price"), price_max=money("files", "price"), area_min=["60", "110"], area_max=["90", "150"],
            rooms_min=["2", "3"], district=some("files", "district") + ["سعادت"], property_type=["آپارتمان", "ویلا"],
            listing_type=["buy", "rent"], has_elevator=yes, has_parking=yes, has_storage=yes)),
        "/scraper/jobs": (dict(limit=[20]), dict(category=values("runs", "category") + ["ZZZ"])),
        "/sms/messages": (dict(limit=[50], offset=[0, 50]), dict(
            status=["sent", "failed"], search=["کد", "ZZZ", *some("sms", "receptor", 2)])),
        "/sms/events": (dict(limit=[100]), dict(stage=["send", "test", "settings", "template", "error", "inbound"])),
        "/email/messages": (dict(limit=[50]), dict(status=["sent", "failed"], template=values("emails", "template"))),
        "/ai/log": (dict(limit=[60]), dict(agent=values("calls-to-ai", "agent"), failed_only=yes)),
        "/portal/admin/requests": ({}, dict(status=values("requests", "status") + ["ZZZ"])),
        "/stats/logs": (dict(lines=[200, 300]), dict(level=["ERROR", "WARNING", "INFO"], grep=["rotate", "SAVED", "price", "ZZZ"])),
    }
    asked = {}
    for address, (always, filters) in lists.items():
        def ask(chosen):
            query = {**{k: dice.choice(v) for k, v in always.items()}, **chosen}
            asked[address + ("?" + urlencode(query, safe=":") if query else "")] = True
        for name, choices in always.items():
            for value in choices:
                ask({name: value})
        for name, choices in filters.items():
            for value in choices:
                ask({**{k: v[0] for k, v in always.items()}, name: value})
        for _ in range(how_many if len(filters) > 2 else 4 * len(filters)):
            some_filters = dice.sample(sorted(filters), dice.randint(1, min(4, len(filters))))
            ask({name: dice.choice(filters[name]) for name in some_filters})
    return list(asked)
