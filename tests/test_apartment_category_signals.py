"""
An apartment ad does not have to say «آپارتمان».

«۸۵ متری، ۲ خوابه، طبقه سوم» is an ordinary Divar title and names no
property type at all. The rent-apartment accept list held only property-type
words, so titles like that were rejected as off-category and their listings
dropped — from a search Divar had already filtered by category.

The residential lists have accepted these same signals for exactly this
reason since they were widened; the apartment lists were never given them.

The guard still has a job: Divar injects promoted and related ads into a
result page, and a job ad or a plot of land does not advertise «۲ خوابه».
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./_cat.db")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/9")
os.environ.setdefault("SECRET_KEY", "0123456789abcdef0123456789abcdef")
os.environ.setdefault("LOGS_PATH", "/tmp")
os.environ.setdefault("IMAGES_PATH", "/tmp")

from app.scraper.divar_scraper import DivarScraper  # noqa: E402

PATTERNS = DivarScraper.CATEGORY_URL_PATTERNS


def accepted(category, url="https://divar.ir/v/abc123", title=""):
    """The check scrape_property_detail makes, on the same haystack."""
    haystack = f"{url} {title}"
    return any(p in haystack for p in PATTERNS[category])


class TestTitlesThatWereBeingDropped:
    def test_a_bare_metrage_and_room_count(self):
        assert accepted("rent-apartment", title="۸۵ متری، ۲ خوابه، طبقه سوم")

    def test_a_floor_without_a_property_type(self):
        assert accepted("rent-apartment", title="طبقه دوم، فول امکانات")

    def test_a_newly_built_unit(self):
        assert accepted("rent-apartment", title="نوساز، کلید نخورده")

    def test_the_persian_spelling_of_سرویس(self):
        assert accepted("rent-apartment", title="۲ سویس بهداشتی")

    def test_the_same_titles_under_buy(self):
        assert accepted("buy-apartment", title="۱۰۵ متری ۲ خوابه طبقه ۴")


class TestWhatItStillAccepted:
    def test_the_property_type_itself(self):
        assert accepted("rent-apartment", title="اجاره آپارتمان ۹۰ متری")

    def test_the_slug_in_the_url(self):
        assert accepted("rent-apartment",
                        url="https://divar.ir/v/اجاره-آپارتمان-۸۰-متری/abc")

    def test_the_unit_wording(self):
        assert accepted("rent-apartment", title="اجاره واحد ۱۲۵ متر")

    def test_the_housing_wording(self):
        assert accepted("rent-apartment", title="اجاره-مسکن دانشجویی")


class TestTheGuardStillGuards:
    """Divar injects promoted and related ads; those are what this rejects."""

    def test_a_job_ad(self):
        assert not accepted("rent-apartment", title="استخدام نیروی خدماتی")

    def test_a_plot_of_land(self):
        assert not accepted("rent-apartment", title="زمین ۲۰۰ متری با سند")

    def test_a_shop(self):
        assert not accepted("rent-apartment", title="مغازه ۲۵ متری بر خیابان")

    def test_a_car(self):
        assert not accepted("rent-apartment", title="پراید ۱۳۹۰ سفید")

    def test_a_garden(self):
        assert not accepted("rent-apartment", title="باغ ۵۰۰ متری با درخت")


class TestItMatchesWhatResidentialAlreadyTrusts:
    SIGNALS = ("سرویس", "سویس", "خوابه", "طبقه", "نوساز")

    def test_rent_apartment_now_carries_them(self):
        assert set(self.SIGNALS) <= set(PATTERNS["rent-apartment"])

    def test_buy_apartment_now_carries_them(self):
        assert set(self.SIGNALS) <= set(PATTERNS["buy-apartment"])

    def test_residential_carried_them_all_along(self):
        """The precedent this change follows, pinned so it stays one."""
        assert set(self.SIGNALS) <= set(PATTERNS["rent-residential"])
        assert set(self.SIGNALS) <= set(PATTERNS["buy-residential"])

    def test_no_generic_size_word_was_added(self):
        """«متری» appears in shop and land titles too; adding it would turn
        the guard off rather than widen it."""
        assert "متری" not in PATTERNS["rent-apartment"]
        assert "متری" not in PATTERNS["buy-apartment"]
