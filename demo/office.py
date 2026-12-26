"""
The invented agency behind the live demo: its people, its listings, its
customers and three weeks of its work. Nobody and nothing in here is real.

Every phone number starts with 0912000, every address on the network comes from
the range reserved for documentation, and the dice are loaded: the same office
comes out each time, only its dates move with the day it is filled on.
"""
import json
import random
import uuid
from datetime import datetime, timedelta, timezone
from itertools import count

from sqlalchemy import func, select

from app.auth.permissions import ALL_PERMISSIONS, DEFAULT_ADMIN_PERMISSIONS
from app.models.ai_chat import AiChat
from app.models.ai_usage import AiUsage
from app.models.cookie import Cookie
from app.models.crm_models import (ActivityLog, Binder, Cabinet, CalendarEvent, Contact, Customer,
                                   DailyPerformance, Deal, Note, Reminder, SmsLog, Task)
from app.models.email_log import EmailLog
from app.models.forwarder import ForwarderDevice
from app.models.lead import Lead
from app.models.portal import PropertyRequest, UpgradeTicket
from app.models.property import Category, City, Property
from app.models.proxy import Proxy
from app.models.scrape_schedule import ScrapeSchedule
from app.models.scraping_job import ScrapingJob, ScrapingLog, SkippedListing
from app.models.sms_log import SmsEvent
from app.models.user import User
from demo import outside
from demo.stage import TEHRAN

UTC = timezone.utc
MILLION, BILLION = 10 ** 6, 10 ** 9

OWNER = "owner"             # the panel is recorded signed in as this one
VISITOR = "09120000900"     # …and the customer portal as this one
BOSS = "نیلوفر راد"
AGENCY = "املاک نمونه"

# username, name, title under the name, the Divar account they read with
STAFF = (
    ("kian", "کیان مرادی", "مدیر فروش", None),
    ("sara", "سارا امینی", "مشاور فروش", "09120000003"),
    ("arman", "آرمان نیکو", "مشاور فروش", "09120000004"),
    ("hasti", "هستی بهار", "مشاور رهن و اجاره", None),
)
AGENTS = tuple(name for _, name, _, _ in STAFF)

FIRST_NAMES = ("مهدی", "نرگس", "بهزاد", "مینا", "پویا", "الناز", "سامان", "یلدا", "فرزاد", "نیما",
               "ترانه", "شایان", "رها", "امید", "پریسا", "کاوه", "ستاره", "بابک", "آیدا", "سینا")
LAST_NAMES = ("کاظمی", "رستگار", "فراهانی", "یزدانی", "نوابی", "صالحی", "طاهری", "امیدوار", "شکیبا",
              "بهرامی", "دانش", "افشار", "سپهری", "کریمی", "وفایی", "مهرگان")

# city → how many listings, and its districts with a price in million toman per m²
CITIES = {
    "tehran": (172, (("سعادت‌آباد", 236), ("پونک", 148), ("ونک", 224), ("تهرانپارس", 117),
                     ("صادقیه", 131), ("یوسف‌آباد", 188), ("نارمک", 113), ("جنت‌آباد", 127))),
    "karaj": (58, (("گوهردشت", 68), ("عظیمیه", 84), ("مهرشهر", 61))),
    "isfahan": (44, (("مرداویج", 91), ("شیخ صدوق", 83))),
    "shiraz": (38, (("معالی‌آباد", 87), ("قصردشت", 96))),
    "mashhad": (34, (("احمدآباد", 82), ("وکیل‌آباد", 76))),
}
# how many of them arrived on each day, the last one being today
ARRIVALS = (6, 5, 8, 7, 9, 8, 10, 11, 9, 12, 13, 11, 15, 14, 16, 18, 15, 19, 22, 20, 26, 31, 24, 28)

AREAS = (58, 64, 72, 75, 80, 85, 92, 98, 105, 110, 115, 120, 128, 135, 142, 150, 165, 180)
YEARS = (1388, 1391, 1394, 1396, 1398, 1399, 1400, 1401, 1402, 1403, 1404, 1405)
BEDROOMS = {1: "یک‌خوابه", 2: "دوخوابه", 3: "سه‌خوابه", 4: "چهارخوابه", 5: "پنج‌خوابه"}
SELLING_POINTS = ("نورگیر عالی", "بازسازی کامل", "ویوی ابدی", "کلیدنخورده", "نقشهٔ مهندسی",
                  "دنج و آرام", "دو کله نور", "لابی مجلل", "روبه‌پارک", "تراس بزرگ")

# The photos in demo/images, four of each home.
FLATS = ("oak", "sunny", "garden", "teal", "navy", "noir", "loft", "rug")
HOUSES = ("walnut", "glass", "marble")
SHOTS = ("living", "facade", "kitchen", "bedroom")
COVERS = (1, 3, 0, 1, 2, 0, 2, 3, 0, 1, 2, 0, 1, 3, 0)     # which one an ad leads with, so that neighbours differ

GARDENS = ("استخر روباز", "حیاط مشجر", "روف‌گاردن", "استخر و جکوزی", "آلاچیق و باربیکیو", "حیاط‌سازی مدرن")

TAGS = ("فوری", "کلیدنخورده", "وام‌دار", "سند آماده", "بازدید شد", "مالک منعطف")
OWNER_SAID = (
    "قیمت پای قرارداد جا دارد؛ عصرها جواب می‌دهد.",
    "تا آخر هفته مسافرت است، شنبه زنگ بزنیم.",
    "واحد تخلیه است، کلید دست سرایدار.",
    "وام ۵۰۰ میلیونی دارد و قابل انتقال است.",
    "گفت دو خریدار دیگر هم دیده‌اند.",
)

# name, temperature, budget (billion toman), what they want, district, city, deal
CUSTOMERS = (
    ("پریسا دانش", "hot", 29.5, "120 متر، 3 خواب", "سعادت‌آباد", "تهران", "buy"),
    ("امید فراهانی", "hot", 16.5, "110 متر، 2 خواب", "پونک", "تهران", "buy"),
    ("آیدا بهرامی", "warm", 13, "100 متر، 2 خواب", "تهرانپارس", "تهران", "buy"),
    ("سینا وفایی", "warm", 24, "105 متر، 2 خواب", "ونک", "تهران", "buy"),
    ("یلدا مهرگان", "hot", 8.2, "115 متر، 3 خواب", "گوهردشت", "کرج", "buy"),
    ("بابک افشار", "cold", 9, "95 متر، 2 خواب", "عظیمیه", "کرج", "buy"),
    ("ستاره نوابی", "warm", 1.6, "85 متر، 2 خواب", "سعادت‌آباد", "تهران", "rent"),
    ("شایان طاهری", "hot", 1.1, "75 متر، 2 خواب", "صادقیه", "تهران", "rent"),
    ("رها صالحی", "warm", 11.5, "120 متر، 3 خواب", "مرداویج", "اصفهان", "buy"),
    ("کاوه یزدانی", "cold", 10.8, "110 متر، 2 خواب", "قصردشت", "شیراز", "buy"),
    ("ترانه امیدوار", "warm", 9.4, "105 متر، 2 خواب", "احمدآباد", "مشهد", "buy"),
    ("نیما شکیبا", "warm", 22, "92 متر، 2 خواب", "سعادت‌آباد", "تهران", "buy"),
)

# name, type, category, city, note, tags
CONTACTS = (
    ("ترانه سپهری", "owner", "VIP", "تهران", "مالک واحد ۱۲۰ متری سعادت‌آباد. بعد از ساعت ۴ زنگ بزنیم.", "مالک,عجله دارد"),
    ("بهزاد کریمی", "builder", "VIP", "تهران", "سه پروژهٔ نیمه‌کاره در پونک و جنت‌آباد دارد؛ پیش‌فروش می‌کند.", "سازنده,پیش‌فروش"),
    ("مینا یزدانی", "landlord", "normal", "تهران", "دو واحد اجاره‌ای در صادقیه. مستأجر خانواده می‌خواهد.", "موجر"),
    ("سامان وفایی", "tenant", "normal", "تهران", "قراردادش آخر اسفند تمام می‌شود، دنبال دوخوابه است.", "مستأجر"),
    ("املاک گلستان", "agency", "normal", "کرج", "همکاری پنجاه‌پنجاه روی فایل‌های گوهردشت.", "همکار,کرج"),
    ("پویا نوابی", "seeker", "VIP", "تهران", "خریدار نقدی تا ۳۰ میلیارد، فقط نوساز.", "خریدار نقدی"),
    ("الناز شکیبا", "owner", "normal", "اصفهان", "واحد مرداویج را تا آخر ماه نگه می‌دارد.", "مالک"),
    ("فرزاد بهرامی", "builder", "normal", "شیراز", "پروژهٔ هشت‌واحدی قصردشت، تحویل بهار.", "سازنده"),
    ("نرگس طاهری", "landlord", "cold", "مشهد", "فعلاً قصد اجاره ندارد، اسفند دوباره بپرسیم.", "موجر"),
    ("مهدی افشار", "seeker", "normal", "کرج", "سرمایه‌گذار؛ واحد کوچک با قیمت پایین‌تر از بازار می‌خواهد.", "سرمایه‌گذار"),
    ("املاک باران", "agency", "cold", "تهران", "فایل مشترک در نارمک.", "همکار"),
    ("نیما صالحی", "tenant", "normal", "تهران", "حیوان خانگی دارد؛ با مالک هماهنگ شود.", "مستأجر"),
    ("رها رستگار", "owner", "VIP", "تهران", "سه واحد در ونک دارد و همه را به خود ما می‌سپارد.", "مالک,انحصاری"),
)

# day from today, hour, minute, minutes long, kind, title, which customer
APPOINTMENTS = (
    (-2, 17, 0, 60, "meeting", "نشست با مالک", 1), (-1, 11, 0, 60, "visit", "بازدید نارمک", 2),
    (0, 17, 0, 60, "visit", "بازدید ۱۲۰ متری سعادت‌آباد", 0), (0, 19, 0, 45, "call", "تماس با مالک پونک", 1),
    (1, 10, 30, 60, "visit", "بازدید دوخوابهٔ پونک", 1), (2, 11, 0, 90, "meeting", "نشست قرارداد — ونک", 3),
    (2, 17, 30, 45, "showing", "نمایش به خانوادهٔ دانش", 0), (3, 12, 0, 60, "visit", "بازدید گوهردشت", 4),
    (4, 10, 0, 30, "call", "پیگیری وام خریدار", 2), (4, 16, 0, 60, "visit", "بازدید تهرانپارس", 2),
    (5, 18, 0, 90, "meeting", "نشست قرارداد — سعادت‌آباد", 0), (6, 11, 0, 45, "showing", "نمایش واحد مرداویج", 8),
    (7, 17, 0, 60, "visit", "بازدید دوم ونک", 3), (9, 10, 0, 60, "visit", "بازدید عظیمیه", 5),
    (10, 16, 30, 90, "meeting", "تنظیم اجاره‌نامه", 7), (11, 12, 0, 45, "call", "تماس با مالک نارمک", 2),
    (12, 17, 0, 60, "showing", "نمایش قصردشت", 9), (14, 11, 0, 60, "visit", "بازدید احمدآباد", 10),
    (16, 18, 0, 90, "meeting", "تحویل کلید", 6), (18, 10, 0, 45, "visit", "بازدید صادقیه", 7),
    (21, 16, 0, 60, "visit", "بازدید یوسف‌آباد", 11),
)
TASKS = (
    ("استعلام سند واحد سعادت‌آباد", "urgent", "todo", 0, "کد ۱۳۴۵؛ شمارهٔ پلاک ثبتی را از مالک بگیریم."),
    ("عکاسی از سه واحد پونک", "high", "in_progress", 1, "نور صبح بهتر است."),
    ("تمدید آگهی‌های پرطرفدار", "medium", "todo", 2, None),
    ("هماهنگی کارشناس وام", "high", "todo", 3, "برای خانم بهرامی، شعبهٔ تهرانپارس."),
    ("به‌روزرسانی قیمت فایل‌های ونک", "medium", "done", -1, None),
    ("تماس با سه مالک قدیمی", "low", "in_progress", 4, None),
    ("چاپ بروشور فایل‌های انحصاری", "low", "done", -3, None),
    ("بازبینی قرارداد اجارهٔ صادقیه", "medium", "todo", 5, "بند فسخ را با خانم بهار چک کنیم."),
)
# title, status, billion toman, commission paid, buyer and seller in CONTACTS, day of the contract
DEALS = (
    ("فروش ۱۲۰ متری سعادت‌آباد", "negotiating", 27.8, False, 5, 0, None),
    ("فروش دوخوابهٔ پونک", "contract", 15.9, False, 9, 1, 2),
    ("اجارهٔ واحد صادقیه", "closed", 1.1, True, 3, 2, -6),
    ("فروش واحد ونک", "new", 23.6, False, 5, 12, None),
    ("فروش گوهردشت", "negotiating", 7.9, False, 9, 4, None),
    ("فروش واحد مرداویج", "closed", 11.2, True, 5, 6, -13),
    ("اجارهٔ دوخوابهٔ یوسف‌آباد", "closed", 1.4, False, 11, 12, -9),
    ("فروش یک‌خوابهٔ نارمک", "cancelled", 6.3, False, 9, 10, None),
)
REMINDERS = (
    ("زنگ به مالک سعادت‌آباد", 1, 9, "none", "in_app", 0), ("یادآوری بازدید پونک به خریدار", 1, 18, "none", "sms", 9),
    ("جلسهٔ هفتگی تیم فروش", 2, 9, "weekly", "in_app", None), ("پیگیری وام خانم بهرامی", 3, 11, "none", "in_app", None),
    ("تمدید اجارهٔ آقای وفایی", 12, 10, "none", "sms", 3), ("گزارش پایان ماه", 9, 17, "monthly", "in_app", None),
    ("تماس تبریک تحویل کلید", -2, 12, "none", "sms", 5), ("ارسال مدارک به دفترخانه", -4, 10, "none", "in_app", None),
)
NOTES = (
    ("کلید واحد تا جمعه دست سرایدار است؛ قبل از بازدید زنگ بزنیم.", "contact", 0),
    ("خریدار نقدی، ولی فقط ساختمان زیر پنج سال نگاه می‌کند.", "contact", 5),
    ("نصف کمیسیون موقع قولنامه، نصف دیگر روز سند.", "deal", 1),
    ("مالک گفت اگر تا آخر هفته قطعی شود ۲۰۰ میلیون تخفیف می‌دهد.", "deal", 0),
    ("پارکینگ مزاحم دارد. توی توضیح آگهی نوشتیم که بعداً سوءتفاهم نشود.", "property", 4),
    ("سه نفر از دیروز سراغ همین فایل را گرفته‌اند.", "property", 0),
    ("تابلوی مغازه تا دهم آماده می‌شود.", None, None),
    ("برای عید فهرست فایل‌های کلیدنخورده را جدا کنیم.", None, None),
    ("پیش‌فروش پونک: ۴۰٪ نقد، بقیه تا تحویل.", "contact", 1),
)

# name, kind, city, districts, budget (billion), status, words, answer
REQUESTS = (
    ("مینا رستگار", "apartment", "تهران", "سعادت‌آباد، شهرک غرب", 28, "in_review",
     "سه‌خوابه می‌خواهم، طبقهٔ بالا و نورگیر. ترجیحاً نوساز.", "سه مورد نزدیک پیدا کردیم؛ امروز با شما تماس می‌گیریم."),
    ("مینا رستگار", "apartment", "کرج", "عظیمیه", 9, "contacted",
     "برای پدر و مادرم، حتماً آسانسور داشته باشد.", "بازدید پنج‌شنبه ساعت ۱۱ هماهنگ شد."),
    ("پویا سپهری", "apartment", "تهران", "پونک", 15, "new", "دوخوابه با پارکینگ، نزدیک مترو.", None),
    ("الناز کریمی", "villa", "کرج", "مهرشهر", 21, "new", "حیاط‌دار، برای دو خانواده.", None),
    ("سامان دانش", "apartment", "اصفهان", "مرداویج", 11, "contacted", "صد متر به بالا، سند تک‌برگ.",
     "دو واحد معرفی شد."),
    ("آیدا مهرگان", "office", "تهران", "ونک", 19, "in_review", "دفتر کار برای هشت نفر، موقعیت اداری.", None),
)

# agent → (job, model, prompt tokens, answer tokens, dollars)
AI_AGENTS = {
    "reader": ("read", "openai/gpt-4.1-mini", 620, 210, .00058),
    "embed": ("embed", "openai/text-embedding-3-small", 240, 0, .0000048),
    "vision": ("vision", "openai/gpt-4.1-mini", 2400, 160, .00121),
    "explainer": ("write", "gpt-4o-mini", 1850, 420, .00053),
    "need": ("read", "openai/gpt-4.1-mini", 540, 130, .00042),
    "assistant": ("write", "gpt-4o-mini", 2300, 180, .00045),
}
TOMAN_PER_DOLLAR = 118_000
CHATS = (
    ("امروز چند آگهی تازه اومد؟", "امروز ۲۸ آگهی تازه ثبت شد، بیشترشان در تهران. فهرستشان در صفحهٔ «املاک» است.",
     ["today_summary"], 14),
    ("تو سعادت‌آباد سه‌خوابه زیر ۲۸ میلیارد چی داریم؟",
     "بهترینش کد ۱۳۴۵ است: ۱۲۰ متر، طبقهٔ ۴، نوساز و تخلیه، ۲۷٫۸ میلیارد.", ["search_listings"], 55),
    ("کدوم مشتری‌ها منتظر تماس‌اند؟",
     "سه تماس سررسیده داری و چند تطبیق تازه منتظر تصمیم است. اول پریسا دانش (داغ).", ["calls_due", "matches"], 130),
    ("قیمت متری پونک الان چنده؟", "میانهٔ آگهی‌های فروش پونک حدود ۱۵۰ میلیون تومان برای هر متر است.",
     ["price_stats"], 1510),
    ("هفتهٔ قبل چند بازدید داشتیم؟", "هفتهٔ گذشته بیشترین بازدید را سارا امینی ثبت کرده است.", ["team_report"], 2890),
)


def fa(value) -> str:
    """Persian digits."""
    return str(value).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


def gallery(home: str, cover: int = 0, how_many: int = 4) -> tuple:
    """The addresses of a home's photos, and what they show."""
    shots = [SHOTS[(cover + n) % len(SHOTS)] for n in range(how_many)]
    return [f"/images/demo/{home}-{shot}.webp" for shot in shots], shots


def seen_by_the_engine(shots: list) -> dict:
    """What the photo reader writes down after looking at the first three."""
    seen = shots[:3]
    return {"exterior_shown": "facade" in seen, "rooms_shown": [s for s in seen if s != "facade"], "photos": len(seen)}


def to_jalali(moment: datetime) -> str:
    from app.services.dpa_service import to_jalali as convert
    return convert(moment)


class Office:
    """One empty database, one agency. `await Office(db).move_in()` fills it."""

    def __init__(self, db, now: datetime = None):
        self.db = db
        self.now = now or datetime.now(UTC)
        self.dice = random.Random(1405)
        self.clock = random.Random(1405)    # for moments of today; how many draws those take depends on the hour
        self._numbers = count(1000)

    # ── small tools ──────────────────────────────────────────────────────────

    def phone(self) -> str:
        return f"0912000{next(self._numbers):04d}"

    def name(self) -> str:
        return f"{self.dice.choice(FIRST_NAMES)} {self.dice.choice(LAST_NAMES)}"

    def chance(self, share: float) -> bool:
        return self.dice.random() < share

    def ago(self, **span) -> datetime:
        return self.now - timedelta(**span)

    def day(self, offset: int, hour: int, minute: int = 0) -> datetime:
        """A clock time in Tehran, `offset` days from today."""
        there = self.now.astimezone(TEHRAN) + timedelta(days=offset)
        return there.replace(hour=hour, minute=minute, second=0, microsecond=0).astimezone(UTC)

    def earlier_today(self) -> datetime:
        """Some moment since midnight. There are few of them when the office is filled at night."""
        gone = int((self.now - self.day(0, 0)).total_seconds() // 60)
        return self.ago(minutes=self.clock.randint(4, max(30, gone - 5)))

    async def add(self, *rows):
        self.db.add_all(rows)
        await self.db.flush()
        return rows

    # ── the move ─────────────────────────────────────────────────────────────

    async def move_in(self) -> dict:
        if await self.db.scalar(select(func.count(Property.id))):
            raise SystemExit("This demo database is already filled. Run with --fresh to empty it and start again.")
        self.cities = {c.slug: c for c in (await self.db.execute(select(City))).scalars()}
        self.categories = {c.slug: c for c in (await self.db.execute(select(Category))).scalars()}

        await self.hire()
        await self.collect_listings()
        await self.file_the_best_ones()
        await self.meet_customers()
        await self.work_the_leads()
        await self.keep_the_diary()
        await self.close_deals()
        await self.score_the_team()
        await self.run_the_scraper()
        await self.plug_in_the_phones()
        await self.open_the_portal()
        await self.put_the_agents_to_work()
        await self.write_to_people()
        await self.choose_settings()
        await self.db.commit()
        await self.let_the_engines_run()
        return {"listings": len(self.listings), "leads": len(self.leads), "customers": len(CUSTOMERS)}

    # ── people ───────────────────────────────────────────────────────────────

    async def hire(self):
        """The owner's account exists already: the application makes the first
        one itself. The others share its password, which is a random one made
        for this run (demo/stage.py)."""
        self.owner = (await self.db.execute(select(User).where(User.username == OWNER))).scalar_one()
        password = self.owner.hashed_password
        self.owner.full_name, self.owner.phone = BOSS, "09120000001"
        self.owner.email, self.owner.email_verified = "niloofar@example.com", True
        self.owner.phone_verified, self.owner.divar_phone = True, "09120000001"
        self.owner.headline = f"مدیر {AGENCY}"
        self.owner.bio = "این دفتر، آدم‌هایش و آگهی‌هایش ساختگی‌اند؛ برای نشان دادن پنل ساخته شده‌اند."
        self.owner.last_login, self.owner.created_at = self.ago(minutes=41), self.ago(days=240)

        self.team = {}
        for i, (username, full_name, headline, divar) in enumerate(STAFF):
            self.team[username] = User(
                username=username, full_name=full_name, role="admin", headline=headline, hashed_password=password,
                email=f"{username}@example.com", email_verified=True, divar_phone=divar,
                phone=f"0912000{i + 2:04d}", phone_verified=True, is_active=True,
                permissions=list(ALL_PERMISSIONS if i == 0 else DEFAULT_ADMIN_PERMISSIONS),
                presence=("available", "available", "busy", "away")[i],
                last_login=self.ago(minutes=35 + 95 * i), created_at=self.ago(days=200 - 30 * i))
        self.visitors = {}
        for i, full_name in enumerate(dict.fromkeys(r[0] for r in REQUESTS)):
            number = f"0912000{900 + i:04d}"
            self.visitors[full_name] = User(
                username=number, phone=number, full_name=full_name, role="visitor", hashed_password=password,
                email=f"visitor{i + 1}@example.com", phone_verified=True, email_verified=i % 2 == 0, is_active=True,
                permissions=[], marketing_opt_in=i % 2 == 0, last_login=self.ago(hours=2 + 19 * i),
                created_at=self.ago(days=3 + 6 * i))
        await self.add(*self.team.values(), *self.visitors.values())

    # ── listings ─────────────────────────────────────────────────────────────

    async def collect_listings(self):
        plan = []
        for slug, (how_many, districts) in CITIES.items():
            for i in range(how_many):
                if slug == "tehran":            # the north-west is where this office works most
                    i = min(int(abs(self.dice.gauss(0, 3.1))), len(districts) - 1)
                plan.append((slug, *districts[i % len(districts)]))
        self.dice.shuffle(plan)

        self.listings = [self.listing(i, *place, at)
                         for i, (place, at) in enumerate(zip(plan, self.arrival_times(len(plan))))]
        self.find_something_to_talk_about()
        self.build_some_houses()
        self.polish_the_star()
        self.cut_some_prices()
        await self.add(*self.listings)
        for first, again in self.twins:
            again.ai_duplicate_of = first.id

    def arrival_times(self, how_many: int) -> list:
        """Oldest first, no two alike: the newest-first order of every list
        rests on these, and a tie would let it change from run to run."""
        days = [ago for ago, n in enumerate(reversed(ARRIVALS)) for _ in range(n)][:how_many]
        days += [self.dice.randint(5, len(ARRIVALS) - 1) for _ in range(how_many - len(days))]
        times = set()
        for ago in days:
            at = self.day(-ago, self.dice.randint(8, 21), self.dice.randint(0, 59)) if ago else self.earlier_today()
            while at in times:
                at -= timedelta(seconds=37)
            times.add(at)
        return sorted(times)

    def listing(self, i: int, city: str, district: str, base: int, at: datetime) -> Property:
        dice = self.dice
        rent = self.chance(.34)
        area = dice.choice(AREAS)
        rooms = 1 if area < 66 else 2 if area < 112 else 3 if area < 170 else 4
        built = dice.choice(YEARS)
        floor = dice.randint(1, 6)
        floors = max(floor, dice.randint(4, 7))
        side = dice.choice(("شمالی", "جنوبی", "شرقی", "غربی"))
        point = dice.choice(SELLING_POINTS)
        document = dice.choice(("تک‌برگ", "تک‌برگ", "تک‌برگ", "منگوله‌دار", "قولنامه‌ای"))
        state = dice.choice(("تخلیه", "ساکن مالک", "دست مستأجر"))
        lift, parking, storage, balcony = (self.chance(p) for p in (.8, .85, .75, .6))

        per_meter = int(base * dice.gauss(1, .055) * (1 + (built - 1398) * .008)) * MILLION
        total = None if rent else round(per_meter * area, -8)
        deposit = round(per_meter * area * .11, -7) if rent else None
        monthly = round(per_meter * area * .0021, -6) if rent else None

        size, sleeps = f"{fa(area)} متر", BEDROOMS[rooms]
        title = ("رهن و اجارهٔ " if rent else "فروش ") + dice.choice((
            f"آپارتمان {fa(area)} متری {sleeps}، {point}", f"{size}، {sleeps}، {point}",
            f"{district}، {size} {sleeps}، {point}", f"{sleeps} {fa(area)} متری، {side}، {point}"))
        has = "، ".join(word for word, yes in (
            ("آسانسور", lift), ("پارکینگ", parking), ("انباری", storage), ("بالکن", balcony)) if yes)
        channel = dice.choices(("phone", "chat_only", "unavailable"), (88, 9, 3))[0]
        agency = self.chance(.24)
        category = self.categories["rent-apartment" if rent else "buy-apartment"]

        pictures, shots = gallery(FLATS[i % len(FLATS)], COVERS[i % len(COVERS)], dice.choice((3, 4, 4)))
        condition = "نوساز" if built >= 1403 else "بازسازی‌شده" if point == "بازسازی کامل" else "معمولی"

        return Property(
            tag_number=f"SMP-{i + 1:05d}", serial_no=1000 + i, divar_id=f"sample{i + 1:05d}",
            url=f"https://divar.ir/v/sample/{i + 1:05d}", title=title,
            description=(f"{size}، {sleeps}، طبقهٔ {fa(floor)} از {fa(floors)}، ساخت {fa(built)}.\n"
                         f"سند {document}{'، ' + has if has else ''}.\n"
                         f"{state}؛ {point}.\n\n(آگهی ساختگی برای نسخهٔ نمایشی)"),
            price=total, total_price=total, price_per_meter=None if rent else per_meter,
            deposit=deposit, rent_price=monthly, area=area, built_area=area, rooms=rooms, year_built=built,
            floor=floor, total_floors=floors, has_elevator=lift, has_parking=parking, has_storage=storage,
            has_balcony=balcony, building_direction=side, unit_status=state, document_type=document,
            usage_type="مسکونی", city_id=self.cities[city].id, city_name=self.cities[city].name, district=district,
            category_id=category.id, category_name=category.name, property_type="آپارتمان",
            listing_type="rent" if rent else "buy", phone_number=self.phone() if channel == "phone" else None,
            contact_channel=channel, seller_name=self.name(), advertiser_type="agency" if agency else "personal",
            agency_suspected=not agency and self.chance(.05), quality_score=round(dice.uniform(.72, 1), 2),
            owner_phone="09120000001", is_active=True, posted_at=at - timedelta(minutes=dice.randint(8, 240)),
            scraped_at=at, created_at=at, updated_at=at, features=[], amenities=[],
            has_images=True, images=pictures, thumbnail_url=pictures[0], images_downloaded=True,
            image_hashes=[dice.getrandbits(64) - 2 ** 63 for _ in range(3)],
            image_quality={"count": len(pictures), "scored": len(pictures), "best": 92,
                           "worst": dice.randint(61, 80), "average": dice.randint(76, 90), "problems": {}},
            ai_read_at=at + timedelta(minutes=2), ai_embedded_at=at + timedelta(minutes=5),
            ai_photos_at=at + timedelta(minutes=6), ai_embedding=[0.0], ai_embed_version=1,
            ai_facts={
                "kind": "apartment", "floor": floor, "total_floors": floors, "year_built": built,
                "document": document if document != "منگوله‌دار" else "نامشخص", "condition": condition,
                "has_elevator": lift, "has_parking": parking, "has_storage": storage, "has_balcony": balcony,
                "vacant": state == "تخلیه" or None, "negotiable": self.chance(.5) or None,
                "convertible": (rent and self.chance(.6)) or None, "exchange": (not rent and self.chance(.2)) or None,
                "suitable_for": ["خانواده"] if rooms > 1 else ["زوج جوان"],
                "red_flags": ["دست مستأجر"] if state == "دست مستأجر" else [], "model": AI_AGENTS["reader"][1],
                "summary": f"{sleeps}ٔ {fa(area)} متری در {district}، ساخت {fa(built)}؛ {point} و {state}.",
                "confidence": {k: round(dice.uniform(.86, .99), 2)
                               for k in ("kind", "floor", "year_built", "document", "condition", "vacant")}},
            ai_photo_tags={
                "condition": "renovated" if condition != "معمولی" else "normal", "furnished": True,
                "quality": dice.choice((3, 4, 4, 5)), "notes": "", "model": AI_AGENTS["vision"][1],
                **seen_by_the_engine(shots)})

    def build_some_houses(self):
        """Outside Tehran one ad in five is a house with a garden. They are made
        from flats, with dice of their own, so that nothing else changes."""
        dice = random.Random(320)
        elsewhere = [p for p in self.listings[:-1] if p.city_name != self.cities["tehran"].name]
        for n, p in enumerate(dice.sample(elsewhere, len(elsewhere) // 5)):
            rent = p.listing_type == "rent"
            grown = dice.choice((220, 240, 260, 280, 300, 320, 350, 380)) / p.area
            p.area = p.built_area = round(p.area * grown)
            p.land_area = round(p.area * dice.uniform(1.1, 1.9), -1)
            p.rooms = 3 if p.area < 250 else 4 if p.area < 340 else 5
            if rent:
                p.deposit, p.rent_price = round(p.deposit * grown, -7), round(p.rent_price * grown, -6)
            else:
                p.price = p.total_price = round(p.price_per_meter * p.area, -8)
            p.floor, p.total_floors, p.has_elevator = None, 2, False
            p.has_parking = p.has_storage = p.has_balcony = True
            p.property_type = "ویلایی"
            category = self.categories["rent-villa" if rent else "buy-villa"]
            p.category_id, p.category_name = category.id, category.name

            sleeps, garden = BEDROOMS[p.rooms], dice.choice(GARDENS)
            p.title = f"{'رهن و اجارهٔ' if rent else 'فروش'} ویلای {fa(p.area)} متری دوبلکس، {p.district}، {garden}"
            p.description = (f"{fa(p.area)} متر بنا در زمین {fa(p.land_area)} متری، دوبلکس، {sleeps}، ساخت {fa(p.year_built)}.\n"
                             f"سند {p.document_type}، پارکینگ، انباری، تراس.\n"
                             f"{p.unit_status}؛ {garden}.\n\n(آگهی ساختگی برای نسخهٔ نمایشی)")
            p.images, shots = gallery(HOUSES[n % len(HOUSES)], dice.choice((1, 1, 0)))
            p.thumbnail_url = p.images[0]
            p.image_quality = {**p.image_quality, "count": 4, "scored": 4}
            p.ai_facts = {**p.ai_facts, "kind": "house", "floor": None, "total_floors": 2,
                          "has_elevator": False, "has_parking": True, "has_storage": True, "has_balcony": True,
                          "suitable_for": ["خانوادهٔ پرجمعیت"],
                          "summary": f"ویلای دوبلکس {fa(p.area)} متری با {garden} در {p.district}، {sleeps}، {p.unit_status}."}
            p.ai_photo_tags = {**p.ai_photo_tags, **seen_by_the_engine(shots)}

    def find_something_to_talk_about(self):
        """Bargains, the same flat posted twice and weak galleries, so that the
        pages that look for them have something to find."""
        dice = self.dice
        tehran = [p for p in self.listings[:-1] if p.city_name == "تهران" and p.listing_type == "buy"]
        for p, share in zip(dice.sample(tehran, 7), (.71, .76, .79, .82, .83, .85, .86)):
            p.price_per_meter = int(p.price_per_meter * share)
            p.price = p.total_price = round(p.price_per_meter * p.area, -8)
        self.twins = list(zip(dice.sample(tehran[:60], 4), dice.sample(tehran[60:], 4)))
        for first, again in self.twins:
            for field in ("district", "area", "built_area", "rooms", "floor", "total_floors", "year_built"):
                setattr(again, field, getattr(first, field))
            again.image_hashes, again.images = list(first.image_hashes), list(first.images)
            again.thumbnail_url = first.thumbnail_url
            again.price_per_meter = int(first.price_per_meter * dice.uniform(1.03, 1.12))
            again.price = again.total_price = round(again.price_per_meter * again.area, -8)
            again.title = f"فروش {first.district}، {fa(first.area)} متر {BEDROOMS[first.rooms]}، فرصت خرید"
        problems = ({"blurry": 3}, {"exposure": 2}, {"small": 3}, {"blurry": 1, "exposure": 2}, {"small": 2}, {"blurry": 2})
        for p, found in zip(dice.sample(self.listings[:-1], len(problems)), problems):
            p.image_quality = {**p.image_quality, "best": 71, "worst": dice.randint(18, 39),
                               "average": dice.randint(41, 55), "problems": found}

    def polish_the_star(self):
        """The newest listing, the one every screenshot of the project opens."""
        star = self.star = self.listings[-1]
        just_now = self.ago(minutes=3)
        category = self.categories["buy-apartment"]
        pictures, shots = gallery("oak")
        facts = dict(
            title="فروش آپارتمان ۱۲۰ متری سه‌خوابه، سعادت‌آباد، نورگیر عالی",
            description=("۱۲۰ متر، سه خواب، طبقهٔ چهارم از پنج.\n"
                         "سند تک‌برگ، آسانسور، پارکینگ سندی و انباری.\n"
                         "فوری و تخلیه، قابل مذاکره پای قرارداد. معاوضه با واحد کوچک‌تر هم بررسی می‌شود.\n\n"
                         "(آگهی ساختگی برای نسخهٔ نمایشی)"),
            city_id=self.cities["tehran"].id, city_name=self.cities["tehran"].name, district="سعادت‌آباد",
            neighborhood="علامه شمالی", listing_type="buy", category_id=category.id, category_name=category.name,
            area=120, built_area=120, rooms=3, floor=4, total_floors=5, year_built=1402,
            price_per_meter=232 * MILLION, price=27_840 * MILLION, total_price=27_840 * MILLION,
            deposit=None, rent_price=None, has_elevator=True, has_parking=True, has_storage=True, has_balcony=True,
            document_type="تک‌برگ", unit_status="تخلیه", building_direction="جنوبی", contact_channel="phone",
            phone_number="09120001200", seller_name="ترانه سپهری", advertiser_type="personal", agency_suspected=False,
            quality_score=.98, images=pictures, thumbnail_url=pictures[0],
            image_quality={"count": 4, "scored": 4, "best": 96, "worst": 84, "average": 91, "problems": {}},
            scraped_at=just_now, created_at=just_now, updated_at=just_now, posted_at=self.ago(minutes=26),
            ai_facts={
                "kind": "apartment", "floor": 4, "total_floors": 5, "year_built": 1402, "document": "تک‌برگ",
                "condition": "نوساز", "has_elevator": True, "has_parking": True, "has_storage": True,
                "negotiable": True, "exchange": True, "vacant": True, "suitable_for": ["خانواده"], "red_flags": [],
                "model": AI_AGENTS["reader"][1],
                "summary": "سه‌خوابهٔ نوساز و تخلیه در سعادت‌آباد؛ مالک عجله دارد و معاوضه با واحد کوچک‌تر را هم می‌پذیرد.",
                "confidence": {"kind": .99, "floor": .97, "document": .96, "vacant": .94, "exchange": .9, "negotiable": .95}},
            ai_photo_tags={
                "condition": "renovated", "furnished": True, "quality": 5, "notes": "نور و کادر خوب",
                "model": AI_AGENTS["vision"][1], **seen_by_the_engine(shots)})
        for field, value in facts.items():
            setattr(star, field, value)

    def cut_some_prices(self):
        reachable = [p for p in self.listings if p.phone_number and p is not self.star]
        for n, p in enumerate(self.dice.sample(reachable, 11)):
            before = 1 / (1 - self.dice.choice((.04, .05, .06, .07, .09, .12)))
            p.price_changed_at = self.ago(hours=1.4 + 3.1 * n)
            move = {"at": p.price_changed_at.isoformat()}
            if p.listing_type == "rent":
                move |= {"deposit": p.deposit, "rent_price": p.rent_price,
                         "from": {"deposit": round(p.deposit * before, -7), "rent_price": p.rent_price}}
            else:
                p.previous_price = round(p.total_price * before, -8)
                move |= {"total_price": p.total_price, "from": {"total_price": p.previous_price}}
            p.price_history = [move]

    async def file_the_best_ones(self):
        """Cabinets hold binders, binders hold folders."""
        sale, rent, wanted = await self.add(
            Cabinet(name="فروش مسکونی", color="#fbbf24", icon="bi-house-door", sort_order=0),
            Cabinet(name="رهن و اجاره", color="#34d399", icon="bi-key", sort_order=1),
            Cabinet(name="متقاضی‌ها", color="#a78bfa", icon="bi-people", sort_order=2))

        async def binder(cabinet, name, color, order=0, parent=None, kind="property", deal="buy"):
            return (await self.add(Binder(cabinet_id=cabinet.id, name=name, color=color, sort_order=order, kind=kind,
                                          deal_type=deal, parent_id=parent.id if parent else None)))[0]

        north_west = await binder(sale, "سعادت‌آباد و پونک", "#38bdf8")
        under_20 = await binder(sale, "زیر ۲۰ میلیارد", "#38bdf8", parent=north_west)
        new_built = await binder(sale, "نوساز", "#a78bfa", 1, parent=north_west)
        east = await binder(sale, "شرق تهران", "#fb923c", 1)
        urgent = await binder(sale, "فوری و زیر قیمت", "#f87171", 2)
        two_rooms = await binder(rent, "دوخوابه‌ها", "#2dd4bf", deal="rent")
        convertible = await binder(rent, "قابل تبدیل", "#a3e635", 1, deal="rent")
        await binder(wanted, "خریدار نقدی", "#e879f9", kind="demand")
        await binder(wanted, "منتظر بازدید", "#f472b6", 1, kind="demand")

        def put(rows, folder):
            for p in rows:
                if p.binder_id is None:
                    p.binder_id, p.created_by = folder.id, self.dice.choice(AGENTS)
                    p.tags = ",".join(self.dice.sample(TAGS, self.dice.randint(1, 2)))
                    p.is_pinned = self.chance(.2)

        newest = list(reversed(self.listings))
        tehran = [p for p in newest if p.city_name == "تهران" and p.listing_type == "buy"]
        near = [p for p in tehran if p.district in ("سعادت‌آباد", "پونک")]
        to_let = [p for p in newest if p.listing_type == "rent"]
        put([self.star, *[p for p in near if p.year_built >= 1402][:7]], new_built)
        put([p for p in near if p.total_price < 20 * BILLION][:9], under_20)
        put(near[:16], north_west)
        put([p for p in tehran if p.district in ("تهرانپارس", "نارمک")][:14], east)
        put(tehran[8:60:6], urgent)
        put([p for p in to_let if p.rooms == 2][:21], two_rooms)
        put(to_let[:40:4], convertible)

    # ── customers, contacts, leads ───────────────────────────────────────────

    async def meet_customers(self):
        self.customers = []
        for i, (name, warmth, budget, specs, district, city, deal) in enumerate(CUSTOMERS):
            seen = self.dice.sample([p for p in self.listings if p.city_name == city and p.listing_type == deal], 2)
            self.customers.append(Customer(
                full_name=name, mobile1=self.phone(), temperature=warmth, consultant_name=AGENTS[i % len(AGENTS)],
                source=self.dice.choice(("in_person", "divar", "referral")), budget_max=int(budget * BILLION),
                desired_specs=specs, desired_district=district, desired_city=city, desired_type="apartment",
                deal_type=deal, payment_methods=self.dice.choice(("cash", "cash,loan", "has_property,cash", "barter")),
                red_lines="طبقهٔ همکف" if i % 3 == 0 else None,
                notes="برای بازدید، عصرها راحت‌تر است." if i % 2 else "تصمیم را با خانواده می‌گیرد.",
                showings=[{"file_code": fa(p.serial_no), "description": f"{p.district}، {fa(p.area)} متر",
                           "feedback": word, "next_step": step} for p, word, step in zip(
                    seen, ("نور خوب بود، قیمت بالا", "نقشه را پسندید"), ("archive", "second_visit"))][:1 + i % 2],
                followups=[{"date": to_jalali(self.day(1 + i % 5, 12)), "time": fa(f"{16 + i % 4}:30"),
                            "action": self.dice.choice(("تماس و ارسال دو فایل تازه", "هماهنگی بازدید دوم", "پرسیدن دربارهٔ وام"))}],
                created_at=self.ago(days=2 * i + 1, minutes=7 * i)))
        self.contacts = [Contact(
            name=name, phone=self.phone(), phone2=self.phone() if i % 4 == 0 else None, contact_type=kind,
            category=category, city=city, notes=note, tags=tags,
            email=f"contact{i + 1}@example.com" if i % 3 == 0 else None, created_at=self.ago(days=3 * i + 2, minutes=11 * i))
            for i, (name, kind, category, city, note, tags) in enumerate(CONTACTS)]
        await self.add(*self.customers, *self.contacts)
        for c in self.customers:
            self.log("customer", c, "created", "پروفایل مشتری ساخته شد", c.consultant_name, c.created_at)
            self.log("customer", c, "note", self.dice.choice(("بودجه را دوباره پرسیدم؛ همان است.",
                                                             "دو فایل برایش فرستادم.", "برای آخر هفته بازدید می‌خواهد.")),
                     c.consultant_name, c.created_at + timedelta(hours=self.dice.randint(2, 20)))

    def log(self, kind: str, row, action: str, detail: str, actor: str, at: datetime):
        self.db.add(ActivityLog(entity_type=kind, entity_id=row.id, action=action, detail=detail, actor=actor,
                                created_at=min(at, self.ago(minutes=1))))

    async def work_the_leads(self):
        dice = self.dice
        statuses = (["new"] * 34 + ["contacted"] * 26 + ["qualified"] * 14 + ["visit"] * 9 + ["contract_meeting"] * 4
                    + ["closed"] * 6 + ["rented"] * 3 + ["rejected"] * 8)
        self.leads, arrived_today = [], self.listings[-ARRIVALS[-1]:]
        for p in self.listings:
            if not p.phone_number or (p is not self.star and self.chance(.3)):
                continue
            status = "new" if p in arrived_today else dice.choice(statuses)
            if status in ("rented", "closed") and (p.listing_type == "rent") != (status == "rented"):
                status = "qualified"        # a flat for sale is not let, nor the other way round
            lead = Lead(
                property_id=p.id, phone_number=p.phone_number, seller_name=p.seller_name, city_name=p.city_name,
                category_name=p.category_name, listing_type=p.listing_type, price=p.total_price or p.deposit,
                area=p.area, property_url=p.url, property_title=p.title, status=status,
                assigned_to=None if status == "new" and self.chance(.6) else dice.choice(AGENTS),
                call_attempts=0 if status == "new" else dice.randint(1, 3),
                notes=dice.choice(OWNER_SAID) if status != "new" and self.chance(.5) else None,
                created_at=p.created_at + timedelta(minutes=1),
                updated_at=min(p.created_at + timedelta(hours=dice.randint(1, 30)), self.now))
            if status == "contacted":
                lead.next_call_at, lead.last_call_outcome = self.ago(hours=-dice.randint(3, 70)), "callback"
            if status == "rented":
                lead.rented_at = lead.updated_at
            self.leads.append(lead)
        # three callbacks the owner is late for
        for lead, hours, said in zip([x for x in self.leads if x.status == "contacted"][-3:], (.6, 1.9, 3.2), OWNER_SAID):
            lead.assigned_to, lead.next_call_at = BOSS, self.ago(hours=hours)
            lead.notes, lead.call_attempts = said, 1
        await self.add(*self.leads)

        names = {"contacted": "تماس گرفته", "qualified": "واجد شرایط", "visit": "بازدید", "contract_meeting": "جلسهٔ قرارداد",
                 "closed": "بسته‌شده", "rented": "اجاره رفته", "rejected": "رد شده"}
        for lead in self.leads:
            if lead.status == "new":
                continue
            who, at = lead.assigned_to or BOSS, lead.created_at + timedelta(minutes=dice.randint(9, 50))
            for attempt in range(lead.call_attempts):
                last = attempt == lead.call_attempts - 1
                said = "پاسخ نداد" if not last else "علاقه‌ای ندارد" if lead.status == "rejected" else "پاسخ داد"
                self.log("lead", lead, "call", said, who, at)
                lead.last_call_at = min(at, self.now)
                at += timedelta(minutes=dice.randint(25, 300))
            self.log("lead", lead, "status_change", f"وضعیت به «{names[lead.status]}» تغییر کرد", who, at)

        outcomes = (["پاسخ داد"] * 6 + ["پاسخ نداد"] * 4 + ["خواست دوباره تماس بگیریم"] * 3
                    + ["بازدید گذاشتیم"] * 2 + ["علاقه‌ای ندارد", "مشغول بود"])
        for agent, calls in zip((BOSS, *AGENTS), (9, 21, 26, 17, 14)):
            for _ in range(calls):
                self.log("lead", dice.choice(self.leads), "call", dice.choice(outcomes), agent, self.earlier_today())

    # ── the working day ──────────────────────────────────────────────────────

    async def keep_the_diary(self):
        for offset, hour, minute, length, kind, title, who in APPOINTMENTS:
            start, customer = self.day(offset, hour, minute), self.customers[who]
            await self.add(CalendarEvent(
                title=title, event_type=kind, start_at=start, end_at=start + timedelta(minutes=length),
                location=customer.desired_district, customer_id=customer.id, customer_name=customer.full_name,
                customer_phone=customer.mobile1, owner_name=self.name(), owner_phone=self.phone(),
                assigned_to=customer.consultant_name, created_by=BOSS,
                status="done" if offset < 0 else "scheduled", outcome="خوب پیش رفت؛ منتظر جواب." if offset < 0 else None,
                property_id=self.star.id if "۱۲۰ متری" in title else None))
            self.log("customer", customer, "event", f"«{title}» در تقویم ثبت شد", BOSS, self.ago(hours=5 + 3 * (offset + 2)))
        await self.add(*[Task(title=title, priority=priority, status=status, due_date=self.day(due, 18),
                              description=more, assigned_to=AGENTS[i % len(AGENTS)], created_at=self.ago(days=2, minutes=i))
                         for i, (title, priority, status, due, more) in enumerate(TASKS)])
        await self.add(*[Reminder(title=title, remind_at=self.day(due, hour), repeat=repeat, channel=channel,
                                  contact_id=self.contacts[who].id if who is not None else None,
                                  sms_to=self.contacts[who].phone if channel == "sms" else None, is_sent=due < 0,
                                  created_at=self.ago(days=5, minutes=i))
                         for i, (title, due, hour, repeat, channel, who) in enumerate(REMINDERS)])

    async def close_deals(self):
        self.deals = []
        for i, (title, status, amount, paid, buyer, seller, signed) in enumerate(DEALS):
            rent, amount = "اجاره" in title, int(amount * BILLION)
            self.deals.append(Deal(
                title=title, deal_type="rent" if rent else "buy", status=status, amount=amount,
                commission=int(amount * (.02 if rent else .005)), commission_paid=paid,
                buyer_contact_id=self.contacts[buyer].id, seller_contact_id=self.contacts[seller].id,
                property_id=self.star.id if i == 0 else None,
                contract_date=self.day(signed, 12) if signed is not None else None,
                close_date=self.day(signed + 3, 12) if status == "closed" else None,
                notes="منتظر جواب بانک برای وام." if status == "contract" else None,
                created_at=self.ago(days=4 * i + 2, minutes=i)))
        await self.add(*self.deals)
        for deal in self.deals:
            self.log("deal", deal, "created", "معامله ثبت شد", BOSS, deal.created_at)
            if deal.status != "new":
                self.log("deal", deal, "status_change", "وضعیت معامله به‌روز شد", BOSS, deal.created_at + timedelta(hours=26))
        about = {"contact": self.contacts, "deal": self.deals, "property": list(reversed(self.listings))}
        for i, (words, kind, which) in enumerate(NOTES):
            link = {f"{kind}_id": about[kind][which].id} if kind else {}
            await self.add(Note(content=words, created_by=(BOSS, *AGENTS)[i % 5], created_at=self.ago(hours=3 + 9 * i), **link))

    async def score_the_team(self):
        dice = self.dice
        said = ("تماس‌ها خوب بود؛ فردا روی دو بازدید داغ تمرکز کن.", "گزارش CRM دیر ثبت شد، همان روز بنویس.",
                "عالی. همین ریتم را نگه دار.", "بعد از هر بازدید همان‌جا قدم بعدی را مشخص کن.")
        for n, (agent, pace, role) in enumerate(zip(AGENTS, (1.25, 1.1, .9, .8), ("closer", "hunter", "hunter", "closer"))):
            for days in range(22):
                if days and self.chance(.12):
                    continue
                at = self.ago(days=days)
                offers, closed = dice.choice((0, 0, 1, 1, 2)), dice.choice((0, 0, 0, 1))
                await self.add(DailyPerformance(
                    agent_name=agent, role=role, date_jalali=to_jalali(at), target_points=100,
                    new_files=int(dice.randint(1, 5) * pace), showings_count=int(dice.randint(1, 4) * pace),
                    offers_count=offers, closed_count=closed,
                    base_tasks={task: self.chance(.8) for task, _ in DailyPerformance.BASE_TASKS},
                    auto_activities={"call": int(dice.randint(6, 22) * pace), "showing": dice.randint(0, 3),
                                     "new_file": dice.randint(0, 4)},
                    activities={"offer": offers} if offers else {}, mentor_feedback=dice.choice(said),
                    rca="خریدار منتظر وام است." if self.chance(.3) else None, created_at=at - timedelta(seconds=n)))

    # ── the machine room ─────────────────────────────────────────────────────

    async def run_the_scraper(self):
        """Four Divar accounts, six runs — one of them under way — and two that
        start by themselves."""
        sara, arman = self.team["sara"], self.team["arman"]
        accounts = ((self.owner, "09120000001", 41), (self.owner, "09120000011", 18),
                    (sara, "09120000003", 27), (arman, "09120000004", 9))
        await self.add(*[Cookie(
            phone_number=number, owner_user_id=user.id, token="sample", is_valid=True, reveals=reveals,
            cookies=[{"name": "sid", "value": f"sample-{i}", "domain": ".divar.ir", "path": "/"}],
            last_used_at=self.ago(minutes=12 + 50 * i), last_checked_at=self.ago(minutes=6 + i),
            expires_at=self.ago(days=4 * i - 30), created_at=self.ago(days=60 - i))
            for i, (user, number, reveals) in enumerate(accounts)])

        done = "همهٔ آگهی‌های درخواستی بررسی شد"
        first, second = "09120000001", "09120000011"
        #        minutes ago, took, city, what, of, new, updated, failed, accounts
        runs = ((2980, 18, "mashhad", "buy-apartment", 60, 12, 43, 1, [first]),
                (2700, 16, "shiraz", "buy-apartment", 60, 9, 45, 0, ["09120000004"]),
                (1500, 17, "isfahan", "buy-apartment", 60, 11, 44, 0, ["09120000003"]),
                (1160, 41, "tehran", "rent-apartment", 150, 31, 97, 2, [first, second]),
                (312, 22, "karaj", "buy-apartment", 80, 13, 58, 0, [first]),
                (19, None, "tehran", "buy-apartment", 120, 24, 41, 1, [first, second]))
        jobs = []
        for minutes, took, city, what, total, new, updated, failed, used in runs:
            jobs.append(ScrapingJob(
                job_id=uuid.UUID(int=self.dice.getrandbits(128), version=4), city_id=self.cities[city].id,
                category_id=self.categories[what].id, status="completed" if took else "running",
                total_pages=8, scraped_pages=8 if took else 5, total_items=total, scraped_items=total if took else 77,
                new_items=new, updated_items=updated, failed_items=failed, divar_phone=used[-1], accounts_used=used,
                divar_count=total, config={"owner_user_id": self.owner.id, "city": city, "category": what, "max_items": total},
                finish_reason=done if took else None, started_at=self.ago(minutes=minutes),
                completed_at=self.ago(minutes=minutes - took) if took else None, created_at=self.ago(minutes=minutes)))
        await self.add(*jobs)

        def told(job, minutes, stage, message):
            self.db.add(ScrapingLog(job_id=job.job_id, level="warning" if stage == "challenge" else "info", message=message,
                                    details={"stage": stage}, created_at=self.ago(minutes=minutes)))
        for line in (
                (19, "start", "اسکرپ شروع شد"),
                (18.6, "session", "نشست 0912•••0001 معتبر است — شماره‌ها در دسترس‌اند"),
                (17.9, "page", "۱۲۰ آگهی با این فیلترها پیدا شد"),
                (14.2, "page", "۲۵ از ۱۲۰ بررسی شد — ۸ تازه، ۱۳ به‌روزرسانی"),
                (10.8, "session", "سهم این حساب پر شد؛ چرخش به 0912•••0011"),
                (10.1, "challenge", "دیوار کد خواست"),
                (9.98, "session", "کد از گوشی «شیائومی دفتر» رسید و وارد شد — ۵٫۲ ثانیه"),
                (6.0, "page", "۵۰ از ۱۲۰ بررسی شد — ۱۵ تازه، ۲۸ به‌روزرسانی"),
                (3.4, "item", "قیمت آگهی ۱۱۸۴ پایین آمد: ۱۶٫۹ ← ۱۵٫۷ میلیارد"),
                (0.4, "page", "۷۷ از ۱۲۰ بررسی شد — ۲۴ تازه، ۴۱ به‌روزرسانی")):
            told(jobs[-1], *line)
        for job, (minutes, took, _, _, total, new, updated, _, _) in zip(jobs[:-1], runs):
            told(job, minutes, "start", "اسکرپ شروع شد")
            told(job, minutes - 1, "session", "نشست معتبر است — شماره‌ها در دسترس‌اند")
            told(job, minutes - took / 2, "page", f"{fa(total // 2)} از {fa(total)} بررسی شد")
            told(job, minutes - took, "finish", f"{done} — {fa(new)} تازه، {fa(updated)} به‌روزرسانی")
        reasons = (("category", None), ("chat_only", None), ("deposit", "ودیعه بالاتر از سقف فیلتر"),
                   ("area", "متراژ کمتر از کمینهٔ فیلتر"), ("failed", "صفحه باز نشد"))
        for n in range(11):
            reason, detail = reasons[(n * 2) % 5 if n % 3 else 0]
            job = jobs[-1] if n < 7 else jobs[3]
            self.db.add(SkippedListing(
                job_id=job.job_id, divar_id=f"sample9{n:04d}", url=f"https://divar.ir/v/sample/9{n:04d}", reason=reason,
                title=f"آپارتمان {fa(self.dice.choice(AREAS))} متری، {self.dice.choice(SELLING_POINTS)}", detail=detail,
                created_at=job.created_at + timedelta(minutes=1 + n, seconds=n)))

        def every_day(name, city, what, total, hour, minute, last, result):
            today = self.day(0, hour, minute)
            return ScrapeSchedule(
                owner_user_id=self.owner.id, name=name, hour=hour, minute=minute, enabled=True,
                config={"owner_user_id": self.owner.id, "city": city, "category": what, "max_items": total, "max_age_hours": 24},
                next_run_at=today if today > self.now else self.day(1, hour, minute),
                last_run_at=last, last_result={"status": "started", "detail": result}, created_at=self.ago(days=40))
        await self.add(
            every_day("تهران — خرید، هر صبح", "tehran", "buy-apartment", 120, 7, 40, jobs[-1].created_at, "۲۴ آگهی تازه"),
            every_day("کرج — خرید", "karaj", "buy-apartment", 80, 13, 10, jobs[-2].created_at, "۱۳ آگهی تازه"))
        await self.add(*[Proxy(
            address=f"203.0.113.{20 + i}", port=3128, protocol="http", is_active=True, is_working=works,
            last_checked=self.ago(minutes=9), success_count=140 - 11 * i, fail_count=i * 2, avg_response_time=seconds,
            exit_country=country, exit_ip=f"203.0.113.{20 + i}", is_hosting=country != "IR", created_at=self.ago(days=12, minutes=i))
            for i, (country, works, seconds) in enumerate((
                ("IR", True, .42), ("IR", True, .51), ("DE", True, 1.12), ("NL", True, 1.31), ("IR", False, 0)))])

    async def plug_in_the_phones(self):
        """The Android phones that hand Divar's codes to the scraper."""
        await self.add(
            ForwarderDevice(
                device_id="0a11ce5a3b1e0001", user_id=self.owner.id, secret="0" * 64, label="شیائومی دفتر",
                sim_phone="09120000001", sim_phone2="09120000011", last_seen_at=self.ago(seconds=20), battery=86,
                network="wifi", app_version="3.4.0", last_code_at=self.ago(minutes=10), codes_forwarded=63,
                created_at=self.ago(days=34)),
            ForwarderDevice(
                device_id="0a11ce5a3b1e0002", user_id=self.team["sara"].id, secret="0" * 64, label="سامسونگ سارا",
                sim_phone="09120000003", last_seen_at=self.ago(seconds=35), battery=54, network="mobile",
                app_version="3.4.0", last_code_at=self.ago(hours=25), codes_forwarded=21, created_at=self.ago(days=21)))
        for minutes, phone, reason, waited in (
                (10, "شیائومی دفتر", "matched", 5200), (300, "شیائومی دفتر", "matched", 4100),
                (1165, "شیائومی دفتر", "matched", 6300), (1500, "سامسونگ سارا", "matched", 2900),
                (1720, "شیائومی دفتر", "parked_early", 1200), (2705, "شیائومی دفتر", "matched", 4700),
                (2990, "سامسونگ سارا", "matched", 3800)):
            self.db.add(SmsEvent(
                stage="inbound", level="info", created_at=self.ago(minutes=minutes),
                message=(f"کد دیوار از «{phone}» رسید و در مرورگر وارد شد" if reason == "matched"
                         else f"کد از «{phone}» پیش از درخواست رسید و نگه داشته شد"),
                details=json.dumps({"reason": reason, "code": "••••••", "latency_ms": waited}, ensure_ascii=False)))

    async def open_the_portal(self):
        for i, (name, kind, city, districts, budget, status, words, answer) in enumerate(REQUESTS):
            person = self.visitors[name]
            await self.add(PropertyRequest(
                user_id=person.id, contact_name=name, contact_phone=person.phone, deal_type="buy", property_kind=kind,
                city=city, districts=districts, budget_max=budget * BILLION, area_min=90, area_max=140, rooms_min=2,
                needs_parking=True, needs_elevator=i % 2 == 0, description=words, status=status, admin_note=answer,
                handled_by=BOSS if answer else None, created_at=self.ago(hours=3 + 17 * i)))
        people = list(self.visitors.values())
        await self.add(
            UpgradeTicket(user_id=people[1].id, contact_phone=people[1].phone, status="pending",
                          message="مشاور املاک در پونک هستم و می‌خواهم فایل‌هایم را در پنل ثبت کنم.", created_at=self.ago(hours=6)),
            UpgradeTicket(user_id=people[2].id, contact_phone=people[2].phone, status="pending",
                          message="برای همکاری با دفتر کرج به پنل نیاز دارم.", created_at=self.ago(hours=31)))

    async def put_the_agents_to_work(self):
        calls_so_far = count()

        def used(agent, at, error=None):
            job, model, asked, answered, dollars = AI_AGENTS[agent]
            size = self.dice.uniform(.7, 1.35)
            cost = 0 if error else dollars * size
            self.db.add(AiUsage(
                agent=agent, job=job, model=model, prompt_tokens=int(asked * size),
                created_at=min(at, self.ago(seconds=20)) - timedelta(milliseconds=next(calls_so_far)),   # no two at once
                completion_tokens=0 if error else int(answered * size), cost_usd=cost, cost_toman=cost * TOMAN_PER_DOLLAR,
                ms=int(self.dice.uniform(700, 3800)) if job != "embed" else self.dice.randint(160, 420),
                ok=error is None, error=error))

        for p in self.listings:
            for agent, minutes in (("reader", 2), ("embed", 5), ("vision", 6)):
                used(agent, p.created_at + timedelta(minutes=minutes, seconds=self.dice.randint(0, 50)))
        for days in range(22):
            for agent, calls in (("explainer", 9), ("need", 3), ("assistant", 6)):
                for _ in range(self.dice.randint(calls // 2, calls)):
                    used(agent, self.day(-days, self.dice.randint(9, 21), self.dice.randint(0, 59)) if days
                         else self.earlier_today())
        for days, agent in ((2, "vision"), (6, "explainer"), (11, "reader")):
            used(agent, self.day(-days, 14, 12), "ReadTimeout: مدل در ۴۵ ثانیه جواب نداد")
        await self.add(*[AiChat(chat_id=outside.CHAT, who="نیلوفر", question=question, answer=answer, tools=tools, ok=True,
                                ms=self.dice.randint(1800, 4200), created_at=self.ago(minutes=minutes))
                         for question, answer, tools, minutes in CHATS])

    async def write_to_people(self):
        """Text messages, e-mails and what happened to them."""
        dice = self.dice
        letters = (
            ("reminder", None, f"یادآوری: بازدید شما فردا ساعت ۱۷ در سعادت‌آباد. {AGENCY}"),
            ("manual", None, f"سلام، فایل تازه‌ای مطابق خواستهٔ شما رسید. کد ۱۳۴۵. {AGENCY}"),
            ("otp", None, "کد ورود شما: ••••••"),
            ("broadcast", "فایل‌های آخر هفته", f"۱۲ فایل تازهٔ نوساز در پونک و سعادت‌آباد. برای بازدید زنگ بزنید. {AGENCY}"),
            ("manual", None, f"وقت نشست قرارداد: پنج‌شنبه ساعت ۱۱. {AGENCY}"))
        for i in range(46):
            kind, campaign, words = letters[3 if 18 <= i < 30 else i % 5 if i % 5 != 3 else 1]
            lost = i in (7, 26, 39)
            # The broadcast left in one go; everything else is spread over the days.
            at = self.ago(hours=52, seconds=2 * i) if campaign else self.ago(hours=2 + 6.5 * i, minutes=i)
            await self.add(SmsLog(
                to_number=self.phone(), message=words, status="failed" if lost else "sent", provider="kavenegar",
                response="گیرنده پیام‌های تبلیغاتی را بسته است" if lost else None, sent_at=at, cost=0 if lost else 420,
                message_id=f"80000{i:04d}", delivery_status=None if lost else 10 if i % 6 else 4,
                delivery_text=None if lost else "رسیده به گیرنده" if i % 6 else "ارسال به مخابرات",
                delivery_checked_at=at + timedelta(minutes=9), sent_by=BOSS if campaign else dice.choice(AGENTS),
                campaign=campaign, kind=kind))
        for minutes, stage, level, message, details in (
                (55, "send", "info", "ارسال شد — 0912***1312", {"kind": "manual", "cost": 420}),
                (190, "credit", "info", "ماندهٔ حساب: ۱٬۸۴۰٬۰۰۰ ریال", {}),
                (410, "send", "warning", "ناموفق — 0912***1319",
                 {"kind": "manual", "reason": "گیرنده پیام‌های تبلیغاتی را بسته است"}),
                (1480, "template", "info", "الگوی کد ورود تأیید شد", {"template": "sample-login"}),
                (3110, "send", "info", "پیام گروهی به ۱۲ نفر رفت", {"kind": "broadcast"}),
                (4300, "test", "info", "ارسال شد — 0912***0001", {"kind": "test", "cost": 420}),
                (4310, "settings", "info", "تنظیمات پیامک عوض شد: خط فرستنده، امضا", {})):
            self.db.add(SmsEvent(stage=stage, level=level, message=message, actor=BOSS if stage != "credit" else None,
                                 route="verify" if stage in ("test", "template") else "sms" if stage == "send" else None,
                                 details=json.dumps(details, ensure_ascii=False) if details else None,
                                 created_at=self.ago(minutes=minutes)))
        subjects = {"login_code": "کد ورود شما", "welcome": "به سورین‌فلو خوش آمدید",
                    "request_received": "درخواست شما ثبت شد", "ticket_decision": "نتیجهٔ درخواست دسترسی",
                    "notification": "فایل‌های تازهٔ این هفته", "test": "ایمیل آزمایشی"}
        order = ("login_code", "request_received", "welcome", "login_code", "notification", "notification", "notification",
                 "ticket_decision", "login_code", "request_received", "welcome", "login_code", "test", "notification")
        for i, template in enumerate(order):
            lost = i == 5
            await self.add(EmailLog(
                to_email=f"visitor{i % 5 + 1}@example.com", subject=subjects[template], template=template,
                status="failed" if lost else "sent", error="صندوق گیرنده پر است" if lost else None,
                message_id=None if lost else f"<sample-{i:02d}@example.com>",
                sent_by=OWNER if template in ("notification", "test") else None, created_at=self.ago(hours=4 + 13 * i, minutes=i)))

    async def choose_settings(self):
        from app.crm import digest
        from app.services import backup_service, email_service, secret_box, sms_service
        locked = secret_box.encrypt("sample-not-a-real-secret")
        for key, value in {
            sms_service.KEY_API_KEY: locked,
            sms_service.KEY_SENDER: "2000500000",
            sms_service.KEY_OTP_TEMPLATE: "sample-login",
            sms_service.KEY_SIGNATURE: AGENCY,
            email_service.KEY_HOST: "smtp.example.com",
            email_service.KEY_PORT: "587",
            email_service.KEY_USER: "office@example.com",
            email_service.KEY_PASSWORD: locked,
            email_service.KEY_FROM_EMAIL: "office@example.com",
            email_service.KEY_FROM_NAME: AGENCY,
            backup_service.KEY_TOKEN: locked,
            backup_service.KEY_CHAT: outside.CHAT,
            backup_service.KEY_LAST: json.dumps(outside.offsite(self.now), ensure_ascii=False),
            digest.KEY_LAST: self.ago(hours=8).astimezone(TEHRAN).date().isoformat(),     # it goes out at eight
        }.items():
            await secret_box.put(self.db, key, value, OWNER)

    async def let_the_engines_run(self):
        """The matches and the price drops are not invented: the project's own
        engines find them. The cursors say how much they had read before."""
        from app.ai import embeddings, listing_reader, photo_tagger
        from app.crm import match_engine, price_watch
        from app.services import secret_box

        last = self.listings[-1].id
        await secret_box.put(self.db, match_engine.KEY_CURSOR, str(last - 95), OWNER)
        for reader in (listing_reader, embeddings, photo_tagger):
            await secret_box.put(self.db, reader.KEY_CURSOR, str(last), OWNER)
        await self.db.commit()
        await match_engine.run_once(self.db, notify=False)
        await price_watch.run_once(self.db, notify=False)

        # It has made a customer out of every request from the portal, all of them just now.
        for request in (await self.db.execute(select(PropertyRequest).where(PropertyRequest.customer_id.isnot(None)))).scalars():
            customer = await self.db.get(Customer, request.customer_id)
            customer.created_at = request.created_at + timedelta(minutes=2)
        await self.db.commit()
