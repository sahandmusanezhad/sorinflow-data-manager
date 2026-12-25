"""The scripts that put SorinFlow on a server.

They run once a year, as root, on a machine nobody has a second one of, so a
fault in them is found at the worst moment. Here they run for real, with the
commands that would change the machine replaced by ones that write down what
they were asked.
"""
import re
import shutil
import subprocess
import sys
import types
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"

# one write, so that the two ends of a pipe do not land inside each other
RECORDER = """#!/bin/bash
printf '%s\\n' "${0##*/} $*" >> "$CALLS"
"""
# kubectl also keeps the text it was handed. And it is as late as a new k3s: that
# one answers before its node has signed up, and before Traefik has brought the
# types k8s/05-ingress.yaml is written in. Both are there when asked again.
KUBECTL = RECORDER + """
late() { [ -e "$CALLS.$1" ] || { touch "$CALLS.$1"; return 1; }; }
there() { [ -e "$CALLS.$1" ] || { echo "error: no $1" >&2; exit 1; }; }
case "$*" in
  "get nodes"*) late node && echo "here Ready" ;;
  "wait "*" node --all "*) there node ;;
  "get crd middlewares.traefik.io"*) late type || exit 1 ;;
  "wait "*" crd/middlewares.traefik.io "*) there type ;;
  *05-ingress.yaml*) there type ;;
  "get secret"*) exit "${SECRET_THERE:-1}" ;;
  *"-f -"*) text=$(cat); echo "$text" >> "$CALLS"; case "$text" in *"kind: Middleware"*) there type ;; esac ;;
  "create "*) printf 'kind: %s\\n' "$2" ;;
esac
exit 0
"""


def _backend():
    """What k8s/04-backend.yaml calls things."""
    docs = yaml.safe_load_all((ROOT / "k8s/04-backend.yaml").read_text(encoding="utf-8"))
    d = next(x for x in docs if x["kind"] == "Deployment")
    box = d["spec"]["template"]["spec"]["containers"][0]
    return d["metadata"]["namespace"], d["metadata"]["name"], box["name"], box["image"].rsplit(":", 1)[0]


@pytest.fixture
def machine(tmp_path):
    """A folder that stands in for the server, with commands that only write
    down what they were asked. Nothing outside the folder is touched."""
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    (tmp_path / "root").mkdir()

    def command(name, body=RECORDER):
        (bin_ / name).write_text(body)
        (bin_ / name).chmod(0o755)

    def moved(text):
        for there, here in (("/opt/sorinflow", "opt"), ("/tmp/sorin-new", "new"), ("/root/", "root/"),
                            ("/etc/rancher", "rancher"), ("/var/lib/rancher", "volumes")):
            text = text.replace(there, f"{tmp_path}/{here}")
        return text

    # what «git clone» brings: this very tree
    origin = tmp_path / "origin"
    shutil.copytree(ROOT / "k8s", origin / "k8s")
    (origin / "scripts").mkdir()
    for path in SCRIPTS.glob("*.sh"):
        (origin / "scripts" / path.name).write_text(moved(path.read_text(encoding="utf-8")), encoding="utf-8")

    for name in ("apt-get", "ufw", "docker", "k3s", "timedatectl"):
        command(name)
    command("systemctl", RECORDER + '[ "$1" != is-active ]')
    command("sleep", "#!/bin/bash\n")
    command("swapon", "#!/bin/bash\necho /swapfile\n")
    command("curl", "#!/bin/bash\necho 'echo installing k3s'\n")
    command("kubectl", KUBECTL)
    command("git", RECORDER + f"""
case "$1" in
  clone) cp -r "{origin}" "${{@: -1}}" ;;
  rev-parse) echo abc1234 ;;
esac
""")

    def run(script, **env):
        r = subprocess.run(["bash", "-c", moved(script)], cwd=tmp_path, stdin=subprocess.DEVNULL,
                           capture_output=True, text=True, timeout=60,
                           env={"PATH": f"{bin_}:/usr/local/bin:/usr/bin:/bin", "HOME": str(tmp_path),
                                "CALLS": str(tmp_path / "calls"), **env})
        calls = tmp_path / "calls"
        r.calls = calls.read_text(encoding="utf-8") if calls.exists() else ""
        return r

    run.opt = tmp_path / "opt"
    run.folder = tmp_path
    run.origin = origin
    return run


@pytest.fixture
def scripts(monkeypatch):
    """The Python ones. paramiko is not in the test environment, and not used here."""
    monkeypatch.setitem(sys.modules, "paramiko", types.SimpleNamespace(SSHClient=object))
    monkeypatch.syspath_prepend(str(SCRIPTS))
    for name in ("_ssh", "deploy_server", "deploy_remote"):
        monkeypatch.delitem(sys.modules, name, raising=False)
    import importlib
    return importlib.import_module


@pytest.mark.parametrize("path", sorted([*SCRIPTS.glob("*.sh"), *SCRIPTS.glob("*.py")]), ids=lambda p: p.name)
def test_a_manifest_that_is_named_exists(path):
    """server-setup.sh applied k8s/06-cert-issuer.yaml, which is not there, and
    stopped with the ingress still to come."""
    named = set(re.findall(r"k8s/[\w.-]+\.yaml", path.read_text(encoding="utf-8")))
    assert {n for n in named if not (ROOT / n).exists()} == set()


def test_a_new_server_can_get_its_certificate():
    """Two things kept HTTPS from starting on a new server. Let's Encrypt
    refuses an address at example.com. And a new Traefik asks for its
    certificate within a second, while port 80 still leads to the pod it
    replaces, which knows nothing of the question: 404, and it never asks
    again. Tried with Let's Encrypt's own test server."""
    doc = yaml.safe_load((ROOT / "k8s/06-traefik-acme.yaml").read_text(encoding="utf-8"))
    acme = yaml.safe_load(doc["spec"]["valuesContent"])["certificatesResolvers"]["letsencrypt"]["acme"]
    assert not re.search(r"@example\.(com|net|org)$", acme.get("email", ""))
    assert acme["httpChallenge"].get("delay", 0) >= 20      # the old pod is gone after about 12


def test_no_script_changes_how_people_sign_in_to_the_server():
    """new_server.sh switched SSH sign-in with a password on, for root too. Who
    runs it is signed in already: whatever way that was, it goes on working."""
    found = {p.name for p in SCRIPTS.iterdir() if p.is_file() and re.search(
        r"PasswordAuthentication|PermitRootLogin|sshd_config", p.read_text(encoding="utf-8"))}
    assert found == set()


def test_bootstrap_ends_when_the_cluster_is_really_ready(machine):
    """What comes next is applying the manifests, by hand or by a script."""
    r = machine((SCRIPTS / "bootstrap.sh").read_text(encoding="utf-8") +
                "\nkubectl apply -f k8s/05-ingress.yaml", SERVER_IP="203.0.113.10")
    assert r.returncode == 0 and "BOOTSTRAP_OK" in r.stdout, r.stdout + r.stderr


def test_a_backup_without_a_certificate_still_gives_a_whole_server(machine):
    """With one, new_server.sh waits for Traefik to put it in place. Without
    one nothing waited, and the ingress could come before the types it needs."""
    here = machine.folder
    for name in ("provision-host.sh", "install_dr_backup.sh"):      # they have their own tests
        (machine.origin / "scripts" / name).write_text("echo done\n")
    (here / "rancher/k3s").mkdir(parents=True)
    (here / "rancher/k3s/k3s.yaml").touch()
    (here / "volumes/k3s/storage/pvc-1_sorinflow_data-pvc").mkdir(parents=True)
    bundle = here / "bundle"
    (bundle / "db").mkdir(parents=True)
    (bundle / "k8s").mkdir()
    for name in ("divar_scraper.dump", "globals.sql", "row-counts.txt"):
        (bundle / "db" / name).touch()
    (bundle / "k8s/sorinflow-secrets.env").write_text("POSTGRES_USER=u\nPOSTGRES_DB=d\n")
    (bundle / "cookies.json").write_text("[]")
    subprocess.run(["tar", "-cf", "data-pvc.tar", "cookies.json"], cwd=bundle, check=True)

    r = machine(f"set -- {bundle}\n" + (SCRIPTS / "new_server.sh").read_text(encoding="utf-8"))
    assert r.returncode == 0 and "DONE" in r.stdout, r.stdout + r.stderr
    assert (here / "volumes/k3s/storage/pvc-1_sorinflow_data-pvc/cookies.json").exists()
    assert "05-ingress.yaml" in r.calls


class TestServerSetup:

    @staticmethod
    def _script():
        return (SCRIPTS / "server-setup.sh").read_text(encoding="utf-8")

    def _run(self, machine, **env):
        r = machine(self._script(), SERVER_IP="203.0.113.10", **env)
        assert r.returncode == 0, r.stdout + r.stderr
        return r

    def test_it_reaches_the_end_without_asking_anything(self, machine):
        r = self._run(machine)
        applied = re.findall(r"k8s/([\w.-]+\.yaml)", r.calls)
        assert {"02-postgres.yaml", "03-redis.yaml", "06-traefik-acme.yaml"} <= set(applied)
        assert "sorinflow-ingress-https" in r.calls

    def test_the_secret_holds_the_first_password(self, machine):
        """Without it the application refuses to start on the new database."""
        r = self._run(machine)
        assert re.search(r"SUPER_ADMIN_PASSWORD=[0-9a-f]{24}\b", r.calls)

    def test_a_second_run_leaves_the_secret_alone(self, machine):
        r = self._run(machine, SECRET_THERE="0")
        assert "create secret generic" not in r.calls

    def test_the_site_gets_the_domain_it_was_told(self, machine):
        r = self._run(machine, DOMAIN="panel.example.com")
        assert r.calls.count("host: panel.example.com") == 2 and "host: sorinflow.com" not in r.calls
        assert "panel.example.com" in r.stdout and "sorinflow.com" not in r.stdout.lower()

    def test_no_key_to_the_cluster_is_printed(self, machine):
        """It printed the whole kubeconfig, for a GitHub secret nothing reads."""
        r = self._run(machine)
        assert "k3s.yaml" not in r.stdout and "KUBE_CONFIG" not in r.stdout


class TestDeployServer:

    @pytest.fixture
    def secret_script(self, scripts):
        return scripts("deploy_server").SECRET_SCRIPT

    @staticmethod
    def _kept(machine):
        lines = (machine.opt / ".secrets.env").read_text(encoding="utf-8").split()
        return dict(line.split("=", 1) for line in lines)

    def test_a_new_server_gets_a_first_password(self, machine, secret_script):
        machine.opt.mkdir()
        r = machine(secret_script)
        assert r.returncode == 0, r.stderr
        password = self._kept(machine)["SUPER_ADMIN_PASSWORD"]
        assert re.fullmatch("[0-9a-f]{24}", password)
        assert f"SUPER_ADMIN_PASSWORD={password}" in r.calls
        assert password not in r.stdout

    def test_a_server_from_before_gets_one_too_and_keeps_the_rest(self, machine, secret_script):
        """PostgreSQL took its password when its volume was made."""
        machine.opt.mkdir()
        old = "POSTGRES_PASSWORD=p\nREDIS_PASSWORD=r\nSECRET_KEY=s\nAPI_KEY=a\n"
        (machine.opt / ".secrets.env").write_text(old)
        assert machine(secret_script).returncode == 0
        first = self._kept(machine)
        assert (machine.opt / ".secrets.env").read_text().startswith(old)
        assert re.fullmatch("[0-9a-f]{24}", first["SUPER_ADMIN_PASSWORD"])
        assert machine(secret_script).returncode == 0
        assert self._kept(machine) == first


class TestDeployRemote:

    def test_it_deploys_to_the_deployment_there_is(self, machine, scripts):
        """It pushed to a registry on the server that no script starts, and
        named a deployment from before k8s/04-backend.yaml."""
        remote = scripts("deploy_remote")
        namespace, deployment, container, image = _backend()
        r = machine(remote.DEPLOY_CMD)
        assert r.returncode == 0, r.stderr
        tag = f"{image}:abc1234"
        assert f"docker build -t {tag} ." in r.calls
        assert f"docker save {tag}" in r.calls and "k3s ctr -n k8s.io images import -" in r.calls
        assert f"kubectl set image deployment/{deployment} {container}={tag} -n {namespace}" in r.calls
        assert f"kubectl rollout status deployment/{deployment} -n {namespace}" in r.calls

    def test_it_starts_what_a_rebuilt_server_left_switched_off(self, machine, scripts):
        """new_server.sh scales the application to 0 while it restores the
        data. A rollout of nothing is «successfully rolled out» at once, and
        the site stays down."""
        calls = machine(scripts("deploy_remote").DEPLOY_CMD).calls
        assert "--replicas=1" in calls
        assert calls.index("--replicas=1") < calls.index("kubectl rollout status")

    def test_the_command_reaches_the_server_in_one_piece(self, scripts, monkeypatch):
        """In double quotes the sign-in shell filled in every $(…) before the
        script had started."""
        remote = scripts("deploy_remote")
        monkeypatch.setattr(remote, "DEPLOY_CMD", "cd /; echo $(pwd)")
        sent = []

        class Channel:
            def get_pty(self): pass
            def exec_command(self, cmd): sent.append(cmd)
            def recv(self, size): return b""
            def recv_exit_status(self): return 0

        client = types.SimpleNamespace(get_transport=lambda: types.SimpleNamespace(open_session=Channel))
        assert remote.run_deploy(client) == 0
        out = subprocess.run(["bash", "-c", sent[0]], cwd="/tmp", capture_output=True, text=True)
        assert out.stdout.strip() == "/"

    def test_it_signs_in_as_root_like_the_others(self, scripts, monkeypatch):
        """k3s takes images from root alone."""
        monkeypatch.delenv("SORIN_USER", raising=False)
        assert scripts("deploy_remote").USER == scripts("_ssh").USER == "root"
