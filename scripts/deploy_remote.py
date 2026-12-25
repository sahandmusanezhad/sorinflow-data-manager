"""
Remote deploy helper over SSH via paramiko (password or key auth).

Usage:
    SORIN_HOST=203.0.113.10 SORIN_PW=<password> python scripts/deploy_remote.py

On first run it installs the local SSH public key into the server's
authorized_keys so subsequent runs can use key-based auth (no password).
Then it builds the image of origin/main on the server, loads it into k3s, rolls
it out and streams the output. The server needs Docker for the build.
"""
import os
import shlex
import sys
from pathlib import Path

import paramiko

HOST = os.environ.get("SORIN_HOST", "")  # no default: never somebody else's server
USER = os.environ.get("SORIN_USER", "root")  # k3s takes images from root only
PORT = int(os.environ.get("SORIN_PORT", "22"))

PUBKEY_PATH = Path.home() / ".ssh" / "id_rsa.pub"

# The image as k8s/04-backend.yaml names it. The tag is the commit: when a tag
# stays the same, Kubernetes sees no change and keeps the old pod.
IMAGE = "ghcr.io/sahandmusanezhad/sorinflow-data-manager"

DEPLOY_CMD = (
    "set -eo pipefail; export KUBECONFIG=/etc/rancher/k3s/k3s.yaml; "
    "cd /tmp/sorin-new 2>/dev/null || git clone "
    "https://github.com/sahandmusanezhad/sorinflow-data-manager.git /tmp/sorin-new; "
    "cd /tmp/sorin-new; git fetch origin; git reset --hard origin/main; "
    f"IMAGE={IMAGE}:$(git rev-parse --short HEAD); "
    'docker build -t "$IMAGE" .; '
    'docker save "$IMAGE" | k3s ctr -n k8s.io images import -; '
    'kubectl set image deployment/backend backend="$IMAGE" -n sorinflow; '
    # new_server.sh leaves it at 0, and a rollout of nothing succeeds
    "kubectl scale deployment/backend --replicas=1 -n sorinflow; "
    "kubectl rollout status deployment/backend -n sorinflow --timeout=600s"
)


def connect() -> paramiko.SSHClient:
    if not HOST:
        print("ERROR: set SORIN_HOST to the server's address", file=sys.stderr)
        sys.exit(2)
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    pw = os.environ.get("SORIN_PW")
    key_file = Path.home() / ".ssh" / "id_rsa"
    # Try key-based auth first (silent if it works), fall back to password
    try:
        client.connect(HOST, port=PORT, username=USER,
                       key_filename=str(key_file), timeout=20,
                       allow_agent=False, look_for_keys=False)
        print("[deploy] connected via SSH key")
        return client
    except Exception as e:
        print(f"[deploy] key auth failed ({e}); trying password")
    if not pw:
        print("ERROR: key auth failed and SORIN_PW not set", file=sys.stderr)
        sys.exit(2)
    # Try plain password auth
    try:
        client.connect(HOST, port=PORT, username=USER, password=pw, timeout=20,
                       allow_agent=False, look_for_keys=False)
        print("[deploy] connected via password")
        return client
    except paramiko.AuthenticationException:
        print("[deploy] password auth failed; trying keyboard-interactive")

    # Fall back to keyboard-interactive (many servers use this instead of 'password')
    transport = paramiko.Transport((HOST, PORT))
    transport.start_client(timeout=20)

    def handler(title, instructions, prompt_list):
        return [pw for _ in prompt_list]

    try:
        transport.auth_interactive(USER, handler)
    except paramiko.SSHException:
        # Some paramiko versions need auth_interactive_dumb
        transport.auth_interactive_dumb(USER, handler)
    if not transport.is_authenticated():
        print("ERROR: all auth methods failed", file=sys.stderr)
        sys.exit(3)
    client._transport = transport
    print("[deploy] connected via keyboard-interactive")
    return client


def install_pubkey(client: paramiko.SSHClient) -> None:
    if not PUBKEY_PATH.exists():
        print("[deploy] no local pubkey to install; skipping")
        return
    pub = PUBKEY_PATH.read_text().strip()
    # Add the key only if it isn't already present
    cmd = (
        "mkdir -p ~/.ssh && chmod 700 ~/.ssh && touch ~/.ssh/authorized_keys && "
        f"grep -qF '{pub}' ~/.ssh/authorized_keys || echo '{pub}' >> ~/.ssh/authorized_keys; "
        "chmod 600 ~/.ssh/authorized_keys && echo PUBKEY_OK"
    )
    _, stdout, stderr = client.exec_command(cmd, timeout=30)
    out = stdout.read().decode(errors="replace").strip()
    err = stderr.read().decode(errors="replace").strip()
    if "PUBKEY_OK" in out:
        print("[deploy] public key installed (future deploys are passwordless)")
    else:
        print(f"[deploy] pubkey install issue: out={out} err={err}")


def run_deploy(client: paramiko.SSHClient) -> int:
    print("[deploy] starting deploy — streaming output...\n" + "-" * 60)
    chan = client.get_transport().open_session()
    chan.get_pty()
    chan.exec_command(f"bash -lc {shlex.quote(DEPLOY_CMD)}")
    while data := chan.recv(4096):     # waits, and ends when the server hangs up
        sys.stdout.write(data.decode(errors="replace"))
        sys.stdout.flush()
    code = chan.recv_exit_status()
    print("\n" + "-" * 60 + f"\n[deploy] exit code = {code}")
    return code


def main() -> int:
    client = connect()
    try:
        install_pubkey(client)
        return run_deploy(client)
    finally:
        client.close()


if __name__ == "__main__":
    sys.exit(main())
