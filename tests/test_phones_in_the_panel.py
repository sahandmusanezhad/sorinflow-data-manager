"""
«فرستندهٔ پیامک» — the page where somebody connects a phone.

Its guide was about one app, built by one person and downloaded from their
account. An office that has an app of its own says so, and its phones are set up
by a scan. Everybody else gets a free app, and the values to copy into it.
"""
import asyncio
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.api.routes import forwarder as routes
from app.config import get_settings
from app.models.forwarder import ForwarderDevice
from app.services import forwarder

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
FREE_APP = ["https://f-droid.org/packages/tech.bogomolov.incomingsmsgateway/",
            "https://github.com/bogkonstantin/android_income_sms_gateway_webhook"]
FROM_HERE, ITS_RELEASES = "/downloads/sorinflow-forwarder.apk", "https://github.com/an-office/its-app/releases/latest"

GUIDE = """() => {
    const box = document.getElementById('fw-guide-body');
    return {
        text: box.textContent.replace(/\\s+/g, ' '),
        links: [...box.querySelectorAll('a')].map(a => a.getAttribute('href')),
        copied: [...box.querySelectorAll('.fw-copy input')].map(input => input.value),
        scan: Boolean(box.querySelector('#fw-setup-qrcode')?.children.length),
    };
}"""


@pytest.fixture
def panel(chrome):
    """The real page with its own scripts, and a server that knows nothing but what the test puts into `says`."""
    says = {}

    def answer(route):
        path = route.request.url.partition("//panel.test/")[2].partition("?")[0]
        if path in says:
            route.fulfill(json=says[path])
        elif (FRONTEND / path).is_file():
            route.fulfill(path=FRONTEND / path)
        else:
            route.abort()

    page = chrome.new_page()
    page.says = says
    page.route("**/*", answer)
    page.goto("http://panel.test/index.html")
    yield page
    page.close()


def phone(**what) -> ForwarderDevice:
    return ForwarderDevice(**{"id": 1, "device_id": "0123456789abcdef", "secret": "s" * 64, "is_active": True, "label": "گوشی دفتر",
                              "sim_phone": "09120000001", "codes_forwarded": 0, **what})


@pytest.mark.parametrize("battery, says", [(80, "آفلاین"), (None, "آخرین پیام ۳۰ دقیقه پیش")])
def test_a_phone_without_a_heartbeat_shows_when_it_was_last_heard(panel, battery, says):
    """Nobody knows whether it is on. That it was heard half an hour ago is known."""
    seen = datetime.now(timezone.utc) - timedelta(minutes=30)
    device = phone(battery=battery, last_seen_at=seen, last_code_at=seen, codes_forwarded=3)
    panel.says["api/forwarder/devices"] = {"devices": [{**device.to_dict(), "health": forwarder.health(device)}]}
    panel.evaluate("loadForwarders()")
    assert panel.evaluate("document.querySelector('#forwarder-table .badge').textContent") == says


@pytest.fixture
def guide(panel, tmp_path, monkeypatch):
    """The guide on the page, with what the server really says about a phone."""
    def opened(file="", repo="", **what) -> dict:
        async def mine(*_):
            return phone(**what)
        if file:
            (tmp_path / "sorinflow-forwarder.apk").write_bytes(b"PK")
            (tmp_path / "VERSION").write_text(file, encoding="utf-8")
        monkeypatch.setattr(get_settings(), "downloads_path", str(tmp_path))
        monkeypatch.setattr(get_settings(), "forwarder_app_repo", repo)
        monkeypatch.setattr(routes, "_mine", mine)
        with ThreadPoolExecutor(1) as elsewhere:            # Playwright's own loop runs here
            says = elsewhere.submit(lambda: asyncio.run(routes.device_config(1, db=None, user=SimpleNamespace(divar_phone="")))).result()
        panel.says["api/forwarder/devices/1/config"] = says
        panel.evaluate("fwGuide(1)")
        return {**panel.evaluate(GUIDE), "says": says}
    return opened


class TestTheGuideIsAboutTheAppTheOfficeHas:

    def test_without_one_of_its_own_that_is_a_free_app(self, guide):
        is_ = guide()
        assert is_["links"] == FREE_APP
        assert "SMS to URL Forwarder" in is_["text"] and "SorinFlow Forwarder" not in is_["text"]
        assert not is_["scan"] and "QR" not in is_["text"], "this app cannot scan"
        contact, login = is_["says"]["rules"]
        for value in (is_["says"]["endpoints"]["inbound"], contact["text_filter"], contact["template"], login["text_filter"], login["template"]):
            assert value in is_["copied"]
        assert json.loads(is_["copied"][3]) == is_["says"]["headers"]

    @pytest.mark.parametrize("file, repo, links", [
        ("v3.1.1", "an-office/its-app", [FROM_HERE, ITS_RELEASES]),
        ("v3.1.1", "", [FROM_HERE]),                        # put there by hand
        ("", "an-office/its-app", [ITS_RELEASES]),          # the first copy is still to come
    ])
    def test_its_own_app_is_set_up_by_a_scan(self, guide, file, repo, links):
        is_ = guide(file=file, repo=repo)
        assert is_["links"] == links
        assert "SorinFlow Forwarder" in is_["text"] and is_["scan"]
        assert ("v3.1.1" in is_["text"]) == bool(file)

    @pytest.mark.parametrize("repo", ["", "an-office/its-app"])
    def test_a_phone_with_two_sims_needs_both_rules_twice(self, guide, repo):
        is_ = guide(repo=repo, sim_phone2="09120000011")
        assert [rule["template"] for rule in is_["says"]["rules_sim2"]] == is_["copied"][-2:]
        assert "SIM 1 ← 09120000001" in is_["text"] and "SIM 2 ← 09120000011" in is_["text"]
        assert ("QR" in is_["text"]) == bool(repo)

    @pytest.mark.parametrize("repo", ["", "an-office/its-app"])
    def test_each_number_stands_next_to_its_own_sim(self, panel, guide, repo):
        """The line is read from the right. «SIM 1» and «SIM 2» changed places in it, and each stood at the other's number."""
        guide(repo=repo, sim_phone2="09120000011")
        seen = panel.evaluate("""words => {
            const box = document.getElementById('fw-guide-body'), note = [...box.querySelectorAll('.fw-note')].find(n => n.textContent.includes('SIM 2'));
            document.body.replaceChildren(box);
            return words.map(word => {
                const texts = document.createTreeWalker(note, NodeFilter.SHOW_TEXT), place = document.createRange();
                while (!texts.nextNode().data.includes(word));
                const at = texts.currentNode.data.indexOf(word);
                place.setStart(texts.currentNode, at); place.setEnd(texts.currentNode, at + word.length);
                const { left, top } = place.getBoundingClientRect();
                return { word, left, top };
            });
        }""", ["SIM 1", "09120000001", "SIM 2", "09120000011"])
        assert max(it["top"] for it in seen) - min(it["top"] for it in seen) < 5, "they are all on one line"
        assert [it["word"] for it in sorted(seen, key=lambda it: -it["left"])] == ["SIM 1", "09120000001", "SIM 2", "09120000011"]

    def test_nobody_is_sent_to_scan_what_is_not_there(self, panel, guide):
        """A new key or number means setting the phone up again. How, the guide knows."""
        says = guide()["says"]
        panel.says |= {"api/forwarder/devices/1/rotate": {}, "api/forwarder/devices/1": {}, "api/forwarder/devices": {"devices": []}}
        said = panel.evaluate("""async () => {
            const said = [];
            window.showToast = (title, words) => said.push(words);
            window.askConfirm = async () => true;
            window.askText = async about => { said.push(about.note); return '09120000002'; };
            await fwRotate(1);
            await fwEditPhone(1);
            return said;
        }""")
        assert says and len(said) == 3
        assert [words for words in said if "اسکن" in words or "QR" in words] == []
