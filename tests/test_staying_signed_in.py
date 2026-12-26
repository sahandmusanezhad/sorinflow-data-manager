"""
Whoever is signed in stays signed in until the application says no.

When the panel opens it asks who is there. Whatever came instead of an answer
was taken for a no, and the sign-in was thrown away: nothing at all, because the
line was down; the 502 of a proxy while the server restarted; the page a network
puts in front of everything. On a phone the panel opens from its own copy, also
without a line, so every lift cost somebody the password. The customers' page
kept the sign-in, and showed the form all the same.

Now it says that nobody answers, and asks again until somebody does.
"""
from pathlib import Path

import pytest

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
SOMEBODY = {"username": "sara", "full_name": "سارا امینی", "role": "admin", "permissions": ["crm", "properties"], "phone": "09120001200"}
TROUBLE = {
    "no line": lambda route: route.abort("internetdisconnected"),
    "a server that restarts": lambda route: route.fulfill(status=502, body="Bad Gateway"),
    "a server that fails": lambda route: route.fulfill(status=500, json={"detail": "Internal server error"}),
    "a page of the network": lambda route: route.fulfill(content_type="text/html", body="<h1>Welcome to the Wi-Fi of this café</h1>"),
    "a refusal on the way": lambda route: route.fulfill(status=403, content_type="text/html", body="<h1>Access denied</h1>"),
}
ANSWERS = {
    **TROUBLE,
    "silence": lambda route: None,
    "hello": lambda route: route.fulfill(json=SOMEBODY),
    "hello, you may open nothing yet": lambda route: route.fulfill(json={**SOMEBODY, "permissions": []}),
    "no": lambda route: route.fulfill(status=401, json={"detail": "Invalid or expired token"}),
    "you have the panel now": lambda route: route.fulfill(status=403, json={"detail": "این بخش برای کاربران عضو سایت است"}),
}
NOBODY_ANSWERS = "ارتباط با سرور برقرار نشد"

# What waits for a second or more waits until the test lets the time pass. And what has been on the screen is noted.
FROM_THE_START = """
    const wait = window.setTimeout, clear = window.clearTimeout;
    window.held = new Map();
    window.setTimeout = (what, ms = 0, ...rest) => {
        if (ms < 1000) return wait(what, ms, ...rest);
        held.set(-held.size - 1, { what, ms, rest });
        return -held.size;
    };
    window.clearTimeout = timer => { if (held.has(timer)) held.get(timer).what = null; else clear(timer); };
    window.seen = new Set();
    document.addEventListener('DOMContentLoaded', () => new MutationObserver(() => {
        for (const id of ['login-username', 'login-step-wait', 'wait-view'])
            if (document.getElementById(id)?.offsetParent) seen.add(id);
    }).observe(document, { subtree: true, childList: true, attributes: true }));
"""


class Page:
    """The panel or the customers' page as somebody opens it who is signed in, and a server that says what the test wants."""

    def __init__(self, browser, file: str, says: list, at: str = "", status=lambda route: route.fulfill(json={"enabled": True})):
        self.says, self.status, self.asked = list(says), status, 0
        self.token, self.again = {"index.html": ("sf_token", "#login-step-wait .btn-login"),
                                  "portal.html": ("sf_portal_token", "#wait-view .btn")}[file]
        self.page = page = browser.new_page()
        page.set_default_timeout(5000)
        page.add_init_script(FROM_THE_START)
        page.route("**/*", self._answer)
        page.goto("http://panel.test/favicon.svg")
        page.evaluate("token => localStorage.setItem(token, 'good')", self.token)
        page.goto(f"http://panel.test/{file}{at}")

    def _answer(self, route):
        path = route.request.url.partition("//panel.test")[2].partition("?")[0]
        file = FRONTEND / path.removeprefix("/dashboard").strip("/")
        if path in ("/api/users/me", "/api/portal/me"):
            self.asked += 1
            ANSWERS[self.says.pop(0) if len(self.says) > 1 else self.says[0]](route)     # the last one from then on
        elif path == "/api/public/auth/status":
            self.status(route)
        elif path == "/api/users/token":
            route.fulfill(json={**SOMEBODY, "access_token": "new"})
        elif file.is_file():
            route.fulfill(path=file)
        else:
            route.abort()

    def signed_in(self) -> bool:
        return self.page.evaluate("token => localStorage.getItem(token) !== null", self.token)

    def shows(self, what: str):
        self.page.wait_for_selector(what, state="visible")

    def has_shown(self, what: str) -> bool:
        return self.page.evaluate("what => seen.has(what)", what)

    def time_passes(self, seconds: int) -> list:
        """What waits for no longer than that gets its turn. Returns how many seconds each of it was to wait."""
        return self.page.evaluate("""most => [...held.values()].filter(it => it.what && it.ms <= most * 1000).map(it => {
            const what = it.what; it.what = null; what(...it.rest); return it.ms / 1000; })""", seconds)

    def asks_again(self) -> list:
        """The question got no answer, and the next one is sent when its time has come."""
        self.page.wait_for_selector(self.again + ":enabled", state="attached")
        return self.time_passes(60)

    def hangs(self):
        """A question is on its way and stays there."""
        self.page.wait_for_function("[...held.values()].some(it => it.what)")


@pytest.fixture
def opened(chrome):
    pages = []

    def open_page(*about, **more) -> Page:
        pages.append(Page(chrome, *about, **more))
        return pages[-1]
    yield open_page
    for page in pages:
        page.page.close()


class TestThePanel:

    @pytest.mark.parametrize("trouble", TROUBLE)
    def test_no_answer_is_not_a_no(self, opened, trouble):
        panel = opened("index.html", [trouble])
        panel.asks_again()
        panel.shows("#login-step-wait")
        assert NOBODY_ANSWERS in panel.page.inner_text(".login-card")
        assert panel.signed_in() and not panel.has_shown("login-username")

    def test_a_question_that_hangs_is_called_off(self, opened):
        """And before that, the page doesn't stay empty for longer than a few seconds."""
        panel = opened("index.html", ["silence", "hello"])
        panel.hangs()
        assert not panel.has_shown("login-step-wait")
        panel.time_passes(5)
        panel.shows("#login-step-wait")
        panel.time_passes(20)
        panel.asks_again()
        panel.shows("#main-app")
        assert not panel.has_shown("login-username")

    def test_one_lost_answer_is_not_worth_a_word(self, opened):
        panel = opened("index.html", ["no line", "hello"])
        panel.asks_again()
        panel.shows("#main-app")
        assert not panel.has_shown("login-step-wait") and not panel.has_shown("login-username")

    def test_it_opens_by_itself_where_it_was_asked_to(self, opened):
        panel = opened("index.html", ["no line", "a server that restarts", "hello"], at="#/crm")
        panel.asks_again()
        panel.shows("#login-step-wait")
        panel.asks_again()
        panel.shows("#section-crm")
        assert panel.asked == 3 and not panel.has_shown("login-username")

    def test_or_where_somebody_wants_to_go_meanwhile(self, opened):
        panel = opened("index.html", ["no line", "no line", "hello"], at="#/crm")
        panel.asks_again()
        panel.shows("#login-step-wait")
        panel.page.evaluate("location.hash = '#/properties'")
        panel.page.wait_for_timeout(50)
        assert panel.page.is_visible("#login-step-wait") and not panel.has_shown("login-username")
        panel.asks_again()
        panel.shows("#section-properties")

    def test_the_pauses_grow_and_never_end(self, opened):
        panel = opened("index.html", ["no line"])
        assert [panel.asks_again() for _ in range(8)] == [[1], [2], [4], [8], [16], [30], [30], [30]]

    @pytest.mark.parametrize("sign", ["the button", "the line is back"])
    def test_it_need_not_wait(self, opened, sign):
        panel = opened("index.html", ["no line", "no line", "hello"])
        panel.asks_again()
        panel.shows("#login-step-wait .btn-login:enabled")
        panel.page.click("#login-step-wait .btn-login") if sign == "the button" else panel.page.evaluate("dispatchEvent(new Event('online'))")
        panel.shows("#main-app")

    def test_it_is_opened_once(self, opened):
        panel = opened("index.html", ["no line", "no line", "hello"])
        panel.asks_again()
        panel.shows("#login-step-wait .btn-login:enabled")
        panel.page.evaluate("() => { window.times = 0; const real = showMainApp; showMainApp = () => { times++; real(); }; }")
        panel.page.evaluate("for (let i = 0; i < 3; i++) dispatchEvent(new Event('online'))")
        panel.time_passes(4)
        panel.shows("#main-app")
        panel.page.evaluate("dispatchEvent(new Event('online'))")
        panel.page.wait_for_timeout(100)
        assert panel.page.evaluate("times") == 1

    def test_somebody_else_can_sign_in(self, opened):
        """And an answer that was still on its way doesn't bring back who has just left."""
        panel = opened("index.html", ["no line", "no line", "hello"])
        panel.asks_again()
        panel.shows("#login-step-wait .btn-login:enabled")
        panel.page.evaluate("""() => { const ask = fetch;
            window.fetch = async what => { const answer = await ask(what); await new Promise(done => window.arrives = done); return answer; }; }""")
        panel.asks_again()
        panel.page.wait_for_function("!!window.arrives")
        panel.page.click("#login-step-wait .auth-link-btn")
        panel.shows("#login-username")
        panel.page.evaluate("arrives()")
        panel.page.wait_for_timeout(100)
        assert panel.page.is_visible("#login-username") and not panel.page.is_visible("#main-app")
        assert not panel.page.is_visible("#login-step-wait") and NOBODY_ANSWERS not in panel.page.inner_text(".login-card")
        assert not panel.signed_in() and panel.time_passes(60) == [], "it goes on asking about somebody who has left"

    def test_only_a_no_asks_for_the_password(self, opened):
        panel = opened("index.html", ["no", "hello"], at="#/crm")
        panel.shows("#login-username")
        assert not panel.signed_in() and not panel.has_shown("login-step-wait")
        self.sign_in(panel)
        panel.shows("#section-crm")

    def test_nor_does_the_panel_open_empty_after_the_password(self, opened):
        """The password was right, and then nobody said what this account may open: that was a panel without a menu."""
        panel = opened("index.html", ["no", "no line", "a server that restarts", "hello"])
        panel.shows("#login-username")
        self.sign_in(panel)
        panel.asks_again()
        panel.shows("#login-step-wait")
        assert panel.signed_in() and not panel.page.is_visible("#main-app")
        panel.asks_again()
        panel.shows("#nav-link-crm")

    def test_who_may_open_nothing_yet_gets_their_own_page(self, opened):
        """The way to the first screen went round in circles, and that was taken for a no as well."""
        panel = opened("index.html", ["hello, you may open nothing yet"])
        panel.shows("#section-profile")
        assert panel.signed_in() and not panel.has_shown("login-username")

    def test_an_older_page_opens_with_the_newer_script(self, opened):
        """After an update a browser may have the one from its cache and the other from the server."""
        panel = opened("index.html", ["hello"])
        panel.shows("#main-app")
        panel.page.evaluate("async () => { document.getElementById('login-step-wait').remove(); await openPanel(); }")
        assert panel.asked == 2 and panel.page.is_visible("#main-app")

    @staticmethod
    def sign_in(panel):
        panel.page.fill("#login-username", "sara")
        panel.page.fill("#login-password", "anything")
        panel.page.click("#login-btn")


class TestThePageOfTheCustomers:

    @pytest.mark.parametrize("trouble", TROUBLE)
    def test_no_answer_is_not_a_no(self, opened, trouble):
        portal = opened("portal.html", [trouble])
        portal.shows("#wait-view")
        assert NOBODY_ANSWERS in portal.page.inner_text("#wait-view")
        assert portal.signed_in() and not portal.page.is_visible("#li-id")

    def test_a_question_that_hangs_is_called_off(self, opened):
        portal = opened("portal.html", ["silence", "hello"], status=ANSWERS["silence"])
        portal.hangs()
        assert not portal.page.is_visible("#li-id") and not portal.has_shown("wait-view")
        portal.time_passes(5)
        portal.shows("#wait-view")
        portal.time_passes(20)
        portal.asks_again()
        portal.shows("#portal-view")

    def test_it_opens_by_itself(self, opened):
        portal = opened("portal.html", ["no line", "a server that restarts", "hello"])
        assert [portal.asks_again(), portal.asks_again()] == [[1], [2]]
        portal.shows("#portal-view")
        assert not portal.page.is_visible("#wait-view")

    @pytest.mark.parametrize("sign", ["the button", "the line is back"])
    def test_it_need_not_wait(self, opened, sign):
        portal = opened("portal.html", ["no line", "hello"])
        portal.shows("#wait-view .btn:enabled")
        portal.page.click("#wait-view .btn") if sign == "the button" else portal.page.evaluate("dispatchEvent(new Event('online'))")
        portal.shows("#portal-view")

    def test_somebody_else_can_sign_in(self, opened):
        portal = opened("portal.html", ["no line"])
        portal.shows("#wait-view .btn:enabled")
        portal.page.click("#wait-view .btn.ghost")
        portal.shows("#li-id")
        assert not portal.page.is_visible("#wait-view") and not portal.signed_in() and portal.time_passes(60) == []

    def test_only_a_no_shows_the_form(self, opened):
        portal = opened("portal.html", ["no"])
        portal.shows("#li-id")
        assert not portal.signed_in() and not portal.has_shown("wait-view")

    def test_who_has_the_panel_now_is_told_so(self, opened):
        portal = opened("portal.html", ["you have the panel now"])
        portal.shows("#li-id")
        assert "این بخش برای کاربران عضو سایت است" in portal.page.inner_text("#auth-msg") and not portal.has_shown("wait-view")

    def test_an_older_page_opens_with_the_newer_script(self, opened):
        portal = opened("portal.html", ["hello"])
        portal.shows("#portal-view")
        portal.page.evaluate("async () => { document.getElementById('wait-view').remove(); await showPortal(); }")
        assert portal.asked == 2 and portal.page.is_visible("#portal-view")

    def test_a_failure_is_not_a_sign_up_that_comes_soon(self, opened):
        portal = opened("portal.html", ["hello"], status=TROUBLE["a server that fails"])
        portal.shows("#portal-view")
        portal.page.wait_for_timeout(100)
        assert portal.page.is_visible("#portal-view")
