"""
docker-compose.yml, and the nginx in front of the application.

The file published PostgreSQL, Redis and the application to the whole internet
(ports that Docker publishes go past ufw), handed the application nine of the
settings in .env, and started an nginx that died without a certificate and
passed on two of the application's addresses: no photo and no portal behind it.

The second half runs the real nginx image with the volumes and the command
docker-compose.yml gives it, in front of a stand-in that answers with what it
was asked.
"""
import asyncio
import datetime
import http.client
import ipaddress
import re
import shutil
import ssl
import subprocess
import time
import uuid
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
SERVICES = yaml.safe_load((ROOT / "docker-compose.yml").read_text(encoding="utf-8"))["services"]


class TestWhatComposeStarts:

    @pytest.mark.parametrize("name", sorted(set(SERVICES) - {"nginx"}))
    def test_only_nginx_can_be_reached_from_outside(self, name):
        for port in SERVICES[name].get("ports", []):
            assert str(port).startswith("127.0.0.1:"), f"{name} listens to everyone: {port}"

    def test_every_line_of_env_reaches_the_application(self):
        assert ".env" in SERVICES["backend"].get("env_file", [])

    def test_no_setting_is_nailed_down_here(self):
        """`environment` wins over .env, so a plain value there would make the
        line in .env a no-op."""
        nailed = [e for e in SERVICES["backend"]["environment"] if "${" not in e]
        assert nailed == []

    def test_a_start_needs_no_internet(self):
        assert "pip install" not in str(SERVICES["backend"].get("command", ""))

    @pytest.mark.parametrize("caller", ["203.0.113.7", "192.168.1.55", "10.0.0.8"])
    def test_the_application_sees_the_caller_and_not_the_proxy(self, caller):
        """Without it every phone in the office shares one address, and with it
        the limit on SMS codes. The last entry is the one the proxy wrote; the
        one before it is whatever the caller typed, from the office's own
        network too."""
        from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware
        args = str(SERVICES["backend"]["command"]).split()
        got = {}

        async def app(scope, receive, send):
            got["client"] = scope["client"][0]
        mw = ProxyHeadersMiddleware(app, trusted_hosts=args[args.index("--forwarded-allow-ips") + 1])
        asyncio.run(mw({"type": "http", "client": ("172.18.0.5", 40000), "scheme": "http",
                        "headers": [(b"x-forwarded-for", f"6.6.6.6, {caller}".encode())]}, None, None))
        assert got["client"] == caller


class TestTheSampleSettings:

    def test_no_hint_is_read_as_a_value(self):
        """«POSTGRES_PASSWORD=  # openssl rand -hex 24» made the hint itself the
        password, so Compose never stopped to ask for one."""
        from dotenv import dotenv_values
        sample = dotenv_values(ROOT / ".env.example")
        assert {k: v for k, v in sample.items() if v.startswith("#")} == {}
        assert (sample["POSTGRES_PASSWORD"], sample["REDIS_PASSWORD"], sample["API_KEY"]) == ("", "", "")

    def test_the_first_password_is_asked_for(self):
        from dotenv import dotenv_values
        assert dotenv_values(ROOT / ".env.example")["SUPER_ADMIN_PASSWORD"] == ""


# «compose ps» names what runs: what «compose up» was given, or all of it
FAKE_DOCKER = """#!/bin/bash
echo "$*" >> "$CALLS"
case "$*" in
  "compose up "*) shift 4; echo "${@:-db redis backend nginx}" | tr ' ' '\\n' > "$CALLS.up" ;;
  "compose ps "*) cat "$CALLS.up" ;;
esac
"""


class TestStartScript:
    """start.sh with a docker that only writes down what it was asked."""

    @pytest.fixture
    def folder(self, tmp_path):
        for name in ("start.sh", ".env.example"):
            shutil.copy(ROOT / name, tmp_path / name)
        bin_ = tmp_path / "bin"
        bin_.mkdir()
        for name, body in (("docker", FAKE_DOCKER), ("curl", "#!/bin/bash\n"), ("sleep", "#!/bin/bash\n")):
            (bin_ / name).write_text(body)
            (bin_ / name).chmod(0o755)
        return tmp_path

    @staticmethod
    def _run(folder, *names):
        return subprocess.run(["bash", "start.sh", *names], cwd=folder, capture_output=True, text=True, timeout=60,
                              env={"PATH": f"{folder / 'bin'}:/usr/local/bin:/usr/bin:/bin", "HOME": str(folder),
                                   "CALLS": str(folder / "calls")})

    def test_the_first_run_writes_fresh_passwords_and_finishes(self, folder):
        from dotenv import dotenv_values
        r = self._run(folder)
        assert r.returncode == 0, r.stdout + r.stderr
        env = dotenv_values(folder / ".env")
        fresh = [env[k] for k in ("POSTGRES_PASSWORD", "REDIS_PASSWORD", "SECRET_KEY", "SUPER_ADMIN_PASSWORD")]
        assert all(re.fullmatch("[0-9a-f]{24,64}", v) for v in fresh) and len(set(fresh)) == 4
        assert (folder / ".env").stat().st_mode & 0o077 == 0
        assert "compose up" in (folder / "calls").read_text()
        assert env["SUPER_ADMIN_PASSWORD"] not in r.stdout      # it would stay in the terminal's history

    def test_a_second_run_keeps_them(self, folder):
        """PostgreSQL reads its password once, when the volume is made."""
        self._run(folder)
        before = (folder / ".env").read_text()
        assert self._run(folder).returncode == 0
        assert (folder / ".env").read_text() == before

    def test_the_address_it_shows_is_one_that_answers(self, folder):
        assert "http://localhost/dashboard/" in self._run(folder).stdout
        alone = self._run(folder, "db", "redis", "backend")
        assert "compose up -d --build db redis backend\n" in (folder / "calls").read_text()
        assert "http://localhost:8000/dashboard/" in alone.stdout


STANDIN = """
server {
    listen 8000;
    client_max_body_size 0;
    default_type text/plain;
    location / { return 200 "$request_method $request_uri\\n$http_x_forwarded_for\\n$http_x_forwarded_proto\\n$http_host\\n"; }
}
"""


def _docker(*args, check=True):
    r = subprocess.run(["docker", *args], capture_output=True, text=True, timeout=180)
    assert not check or r.returncode == 0, r.stderr
    return (r.stdout + r.stderr).strip()


def _certificate(folder: Path):
    """A throwaway one, as nginx/ssl/ would hold it."""
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "panel.example.com")])
    now = datetime.datetime(2024, 1, 1)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
            .serial_number(1).not_valid_before(now).not_valid_after(now + datetime.timedelta(days=36500))
            .sign(key, hashes.SHA256()))
    (folder / "fullchain.pem").write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    (folder / "privkey.pem").write_bytes(key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    (folder / "privkey.pem").chmod(0o600)      # as certbot leaves it: for root only


class Site:
    """nginx as docker-compose.yml starts it, on a network of its own."""

    def __init__(self, tmp: Path, certificate: bool):
        self.id = f"sf-nginx-{uuid.uuid4().hex[:8]}"
        self.image = SERVICES["nginx"]["image"]
        self.standin = tmp / "standin.conf"
        self.standin.write_text(STANDIN)
        self.ssl = tmp / "ssl"
        self.ssl.mkdir()
        if certificate:
            _certificate(self.ssl)

    def application(self):
        _docker("run", "-d", "--name", f"{self.id}-app", "--network", self.id, "--network-alias", "backend",
                "-v", f"{self.standin}:/etc/nginx/conf.d/default.conf:ro", self.image)

    def __enter__(self):
        try:
            return self._start()
        except BaseException:
            self.__exit__()
            raise

    def _start(self):
        _docker("network", "create", self.id)
        self.application()
        volumes = []
        for v in SERVICES["nginx"]["volumes"]:
            host, inside = v.split(":", 1)
            volumes += ["-v", f"{self.ssl if host == './nginx/ssl' else ROOT / host}:{inside}"]
        _docker("run", "-d", "--name", self.id, "--network", self.id, "-p", "127.0.0.1::80", "-p", "127.0.0.1::443",
                *volumes, self.image, *str(SERVICES["nginx"].get("command", "")).split())
        self._wait()
        return self

    def __exit__(self, *_):
        _docker("rm", "-f", self.id, f"{self.id}-app", check=False)
        _docker("network", "rm", self.id, check=False)

    def _wait(self):
        for _ in range(60):
            if _docker("inspect", "-f", "{{.State.Running}}", self.id) != "true":
                pytest.fail("nginx stopped: " + _docker("logs", "--tail", "5", self.id))
            try:
                return self.ask("/")
            except OSError:
                time.sleep(0.25)
        pytest.fail("nginx never answered")

    def port(self, tls=False):
        return int(_docker("port", self.id, "443" if tls else "80").splitlines()[0].rsplit(":", 1)[1])

    def ask(self, path, method="GET", body=None, headers=None, tls=False):
        port = self.port(tls)
        c = (http.client.HTTPSConnection("127.0.0.1", port, timeout=10, context=ssl._create_unverified_context())
             if tls else http.client.HTTPConnection("127.0.0.1", port, timeout=10))
        try:
            c.request(method, path, body=body, headers={"Host": "panel.example.com", **(headers or {})})
            r = c.getresponse()
            return r.status, r.read().decode(), dict(r.getheaders())
        finally:
            c.close()


@pytest.fixture(scope="module")
def plain(tmp_path_factory):
    assert shutil.which("docker"), "docker is required for the nginx test"
    with Site(tmp_path_factory.mktemp("plain"), certificate=False) as s:
        yield s


@pytest.fixture(scope="module")
def secure(tmp_path_factory):
    assert shutil.which("docker"), "docker is required for the nginx test"
    with Site(tmp_path_factory.mktemp("secure"), certificate=True) as s:
        yield s


# one of each kind the application serves itself
ADDRESSES = ["/", "/dashboard/", "/dashboard/js/app.js?v=1", "/images/12/photo.webp", "/portal",
             "/downloads/sorinflow-forwarder.apk", "/api/properties?page=2", "/health", "/ready",
             "/robots.txt", "/maintenance-access?key=abc"]


class TestNginxWithoutACertificate:

    @pytest.mark.parametrize("path", ADDRESSES)
    def test_every_address_reaches_the_application(self, plain, path):
        status, body, _ = plain.ask(path)
        assert (status, body.split("\n")[0]) == (200, f"GET {path}")

    def test_the_callers_address_is_written_last(self, plain):
        """verification.client_ip() believes the last entry: the only one the
        caller cannot write."""
        _, body, _ = plain.ask("/api/me", headers={"X-Forwarded-For": "6.6.6.6"})
        forged, real = body.split("\n")[1].split(", ")
        assert forged == "6.6.6.6" and ipaddress.ip_address(real).is_private

    def test_the_largest_photo_the_application_takes_gets_through(self, plain):
        limit = re.search(r"len\(raw\) > (\d+) \* 1024 \* 1024",
                          (ROOT / "app/api/routes/crm.py").read_text(encoding="utf-8"))
        status, _, _ = plain.ask("/api/crm/leads/image", "POST", b"x" * (int(limit[1]) * 1024 * 1024 + 2048))
        assert status == 200


class TestTheBrakeOnTheApi:
    """It counts per address, and an office of ten shares one."""

    @staticmethod
    def _at_once(site, n):
        """Every line is open before the first request leaves. The brake lets so
        many through per second, and a busy computer that asks one by one is too
        slow to meet it."""
        port = site.port()
        lines = [http.client.HTTPConnection("127.0.0.1", port, timeout=30) for _ in range(n)]
        try:
            for line in lines:
                line.connect()
            for i, line in enumerate(lines):
                line.request("GET", f"/api/properties?page={i}", headers={"Host": "panel.example.com"})
            return [line.getresponse().status for line in lines]
        finally:
            for line in lines:
                line.close()

    def test_an_office_moving_quickly_through_the_panel_is_not_stopped(self, plain):
        assert set(self._at_once(plain, 150)) == {200}

    def test_a_flood_is_slowed_and_told_why(self, plain):
        """429 and not nginx's own 503, which the panel shows as maintenance."""
        assert set(self._at_once(plain, 450)) == {200, 429}


class TestNginxWithACertificate:

    def test_the_application_is_served_over_https(self, secure):
        status, body, headers = secure.ask("/portal", tls=True)
        assert (status, body.split("\n")[0], body.split("\n")[2]) == (200, "GET /portal", "https")
        assert "max-age" in headers["Strict-Transport-Security"]

    def test_plain_http_only_shows_the_way_there(self, secure):
        status, _, headers = secure.ask("/dashboard/?a=1")
        assert (status, headers["Location"]) == (301, "https://panel.example.com/dashboard/?a=1")

    def test_an_updated_application_is_found_again(self, secure):
        """`up --build` gives it a new container, often with a new address."""
        _docker("rm", "-f", f"{secure.id}-app")
        _docker("run", "-d", "--name", f"{secure.id}-squatter", "--network", secure.id, secure.image)
        try:
            secure.application()
            for _ in range(30):
                status, body, _ = secure.ask("/ready", tls=True)
                if (status, body.split("\n")[0]) == (200, "GET /ready"):
                    return
                time.sleep(1)
            pytest.fail(f"still {status}")
        finally:
            _docker("rm", "-f", f"{secure.id}-squatter", check=False)
