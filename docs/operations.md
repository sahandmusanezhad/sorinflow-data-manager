# Operations

How to run SorinFlow for a real office: install it, keep it healthy, back it up and
bring it back. To look around first, use the
[sample stack](../README.md#run-it) instead.

- [Two ways to run it](#two-ways-to-run-it)
- [Docker Compose](#docker-compose)
- [Kubernetes](#kubernetes)
- [Deploys from GitHub](#deploys-from-github)
- [Put your own name on it](#put-your-own-name-on-it)
- [Backups](#backups)
- [Watch it](#watch-it)
- [What to keep in mind](#what-to-keep-in-mind)

## Two ways to run it

| | Docker Compose | Kubernetes (k3s) |
|---|---|---|
| Good for | one office, one server, updates by hand | one server that updates itself from GitHub |
| HTTPS | a proxy you put in front, or nginx with your certificate | Traefik, with Let's Encrypt |
| Nightly snapshot of the database | yes | yes |
| Encrypted bundle of the whole server | no | yes |

Both run one copy of the application, because running scrapes live in its memory. The
Kubernetes manifests are sized for a server with 8 GB of memory. A browser runs inside
the application, so it may use up to 4 GB of them.

## Docker Compose

**1. Get the code and start it:**

```bash
git clone https://github.com/sahandmusanezhad/sorinflow-data-manager.git
cd sorinflow-data-manager
```

```bash
./start.sh db redis backend
```

The first run writes `.env` with fresh passwords, builds the image and waits until the
application is ready. Later runs keep `.env` and rebuild only what changed. The database,
Redis and the application listen on the server itself only. That matters: ports that
Docker publishes go past the `ufw` firewall.

> [!NOTE]
> On a server outside Iran, create `docker-compose.override.yml` first, with the lines
> below. `docker-compose.yml` points the application at two Iranian DNS servers, and this
> takes them out again. Git ignores the file. It needs Docker Compose 2.24 or newer.
>
> ```yaml
> services:
>   backend:
>     dns: !reset []
> ```

**2. Put your own domain in `.env`** and start again. Every line of that file reaches the
application, and [configuration.md](configuration.md) explains them all.

```bash
sed -i "s|^DOMAIN=.*|DOMAIN=panel.example.com|" .env
./start.sh db redis backend
```

**3. Put HTTPS in front.** Any proxy will do that passes every address on to port 8000.
With [Caddy](https://caddyserver.com) on the server, this is the whole `Caddyfile`:

```text
panel.example.com {
    reverse_proxy 127.0.0.1:8000
}
```

**4. Sign in** at `https://panel.example.com/dashboard/` as `admin`, with the password
that this prints, and change it in your profile:

```bash
grep SUPER_ADMIN_PASSWORD .env
```

> [!NOTE]
> Do you have a certificate already? Then the `nginx` service can take Caddy's place. Put
> `fullchain.pem` and `privkey.pem` in `nginx/ssl/` and run `./start.sh` without the three
> names. Without those two files it serves plain HTTP, which will do for a first look and
> for nothing else.

Everyday commands:

| To | Run |
|---|---|
| Follow the log | `docker compose logs -f backend` |
| Restart | `docker compose restart backend` |
| Update | `git pull`, then `./start.sh db redis backend` |
| Stop, and keep the data | `docker compose down` |
| Delete the database for good | `docker compose down -v`. The files in `data/` stay. |

## Kubernetes

The manifests in [`k8s/`](../k8s) describe everything: the application, PostgreSQL,
Redis, their volumes, and Traefik with Let's Encrypt. They were written for
[k3s](https://k3s.io) on one server.

**1. Prepare the server.** On Ubuntu 22.04 or newer, as root, this adds 4 GB of swap, a
firewall with ports 22, 80, 443 and 6443 open, and k3s:

```bash
SERVER_IP=203.0.113.10 DOMAIN=panel.example.com bash scripts/bootstrap.sh
```

[`scripts/provision-host.sh`](../scripts/provision-host.sh) then caps the system journal
and raises the limits that a busy node runs into. With `--check` it only reports.

**2. Change what is yours** in the manifests:

| File | Change |
|---|---|
| `05-ingress.yaml` | `sorinflow.com` to your domain, in two places |
| `04-backend.yaml` | `DOMAIN` to your domain, `image` to your own image, `KAVENEGAR_PUSH_APP_ID` to your own app or `""`, and `PUBLIC_AUTH_ENABLED` to `"false"` until you can send codes by SMS or e-mail |

**3. Create the Secret.** Every value the application needs lives in one Secret, never in
a file in git. Write it to a temporary file outside the repository:

```bash
umask 077
PG=$(openssl rand -hex 24); RD=$(openssl rand -hex 24)
cat > /root/sorinflow.env <<EOF
POSTGRES_USER=sorinflow
POSTGRES_PASSWORD=$PG
POSTGRES_DB=divar_scraper
DATABASE_URL=postgresql+asyncpg://sorinflow:$PG@postgres:5432/divar_scraper
REDIS_PASSWORD=$RD
REDIS_URL=redis://:$RD@redis:6379/0
SECRET_KEY=$(openssl rand -hex 32)
API_KEY=
SUPER_ADMIN_PASSWORD=$(openssl rand -hex 12)
EOF
```

```bash
kubectl apply -f k8s/00-namespace.yaml
kubectl create secret generic sorinflow-secrets -n sorinflow --from-env-file=/root/sorinflow.env
```

Note the last password, then delete the file. [SECRETS.md](SECRETS.md) covers adding
and changing values later.

**4. Start the database, then the application.**

```bash
kubectl apply -f k8s/02b-postgres-init-configmap.yaml -f k8s/02-postgres.yaml -f k8s/03-redis.yaml
kubectl rollout status statefulset/postgres -n sorinflow
```

```bash
kubectl apply -f k8s/06-traefik-acme.yaml -f k8s/04-backend.yaml -f k8s/05-ingress.yaml
kubectl rollout status deployment/backend -n sorinflow
```

Then sign in at `https://panel.example.com/dashboard/` as `admin`.

Traefik asks Let's Encrypt for a certificate when it starts, and the domain has to point
at the server by then. It does not keep asking. If the domain came later, start Traefik
again, and the certificate is there within a minute:

```bash
kubectl rollout restart deployment/traefik -n kube-system
```

The image has to be somewhere the server can reach it. [The deploy
workflow](#deploys-from-github) builds one and carries it there. To do it by hand, on the
server:

```bash
docker build -t ghcr.io/you/sorinflow-data-manager:latest .
docker save ghcr.io/you/sorinflow-data-manager:latest | k3s ctr -n k8s.io images import -
```

**The same with scripts.** On the server, `server-setup.sh` does steps 1 and 3 and starts
the database, Redis and Traefik. What is left is the application itself:

```bash
SERVER_IP=203.0.113.10 DOMAIN=panel.example.com bash scripts/server-setup.sh
```

From your own computer, over SSH, `deploy_server.py` does that on an empty server and
applies `04-backend.yaml` too. After that, `deploy_remote.py` builds `main` on the server
and rolls it out, for which the server needs Docker. Both need `pip install paramiko`:

```bash
SORIN_HOST=203.0.113.10 SORIN_PW='the root password' python scripts/deploy_server.py
SORIN_HOST=203.0.113.10 SORIN_PW='the root password' python scripts/deploy_remote.py
```

All of this was tried from start to finish in containers with an empty Ubuntu 22.04 and
k3s 1.36, with Let's Encrypt's own test server for the certificate.

## Deploys from GitHub

[`deploy.yml`](../.github/workflows/deploy.yml) tests the code, checks the locked
packages for known vulnerabilities, builds the image, and rolls it out through a runner
on your own server. If the new version does not become ready, it goes back to the
previous image by itself.

**It is off.** It never starts on a push. A person starts it from the Actions tab, and it
builds nothing until you have done all of this:

1. A server is running as described [above](#kubernetes).
2. A [self-hosted runner](https://docs.github.com/en/actions/hosting-your-own-runners)
   is installed on it with the label `sorinflow`. It has to run as root, because it loads
   images into k3s and reads its configuration.
3. The repository variable `DEPLOY_ENABLED` is `true`, under Settings → Secrets and
   variables → Actions → Variables.
4. In a fork, the image name is yours in `deploy.yml` and in `k8s/04-backend.yaml`.

These repository secrets are optional. Each one that is set is copied into the cluster on
every deploy: `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL`, `LIARA_API_TOKEN` and
`DR_BACKUP_PASSPHRASE`.

> [!CAUTION]
> Do not attach your server to a public repository. Anyone can open a pull request that
> changes a workflow, and a self-hosted runner would run it as root on your machine.
> GitHub advises the same. Deploy from a private copy.

## Put your own name on it

Every link in an e-mail or a Telegram message starts with your `DOMAIN`. Two texts still
carry the name, the address and the contact details of the code's first home. Write your
own:

| What people see | Where |
|---|---|
| The landing page | `frontend/landing.html` |
| The text for language models at `/llms.txt` | `_LLMS_TXT` in `app/main.py` |

## Backups

### The nightly snapshot

Every night at 00:00 UTC, which is 03:30 in Tehran, the application writes all tables to
one compressed file in `data/backups/` and keeps the last 14. It seals a copy with a key
made from `SECRET_KEY` and sends it to Telegram, if you set that up.

Set it up in the panel under **بکاپ و نسخهٔ خارج از سرور**: paste the bot's token, press
«پیدا کن» to find the chat, save, and press «همین حالا بکاپ بگیر و بفرست». The card shows
the last delivery as a green or a red line. Where Telegram is not reachable, a small
[Cloudflare Worker](../deploy/telegram-relay/README.fa.md) can carry it, or a proxy.

**Bring one back** into an empty database. With Docker Compose, on a new server with the
same `SECRET_KEY` in `.env`:

```bash
docker compose up -d --wait db redis
```

```bash
docker compose exec db sh -c \
  'dropdb --force -U "$POSTGRES_USER" "$POSTGRES_DB" && createdb -U "$POSTGRES_USER" "$POSTGRES_DB"'
```

```bash
docker compose run --rm -v ./scripts:/app/scripts backend \
  python scripts/restore_backup.py data/backups/sorinflow-backup-YYYYMMDD-HHMM.json.gz
```

```bash
docker compose up -d --build db redis backend
```

The second command matters. A new database already holds a list of cities, and the
restore stops at the first row that exists. **It deletes what is in the database**, so run
it on the new server, never on the old one. The sealed copy from Telegram (`.json.gz.enc`)
works in the same place, with the same `SECRET_KEY`.

The snapshot has the tables only. Photos, Divar sessions and avatars live in `data/`, so
copy that folder as well.

### The whole server

On Kubernetes, [`scripts/dr_backup.sh`](../scripts/dr_backup.sh) also builds a bundle that
can rebuild a lost server without asking any provider for a new key. A timer on the host
runs it at 04:00 Tehran, and «همین حالا» on the panel's second backup card runs it at once.

| In the bundle | Not in it |
|---|---|
| the full database, with its roles and a row count of every table | photos of listings, which can be collected again |
| the Secret with every key | the browser's caches |
| Divar sessions, browser profiles and avatars | the nightly snapshots |
| the HTTPS certificate | the office's own forwarder app |

It is encrypted with `DR_BACKUP_PASSPHRASE`, split into parts of 45 MB, and sent to the
same Telegram chat with a list of checksums. Keep the passphrase somewhere else than the
server: without it the bundle cannot be opened.

Install the timer with [`scripts/install_dr_backup.sh`](../scripts/install_dr_backup.sh).
The deploy workflow does it on every run.

**Bring it back:** download every part and the manifest into one folder, then

```bash
bash scripts/dr_restore.sh path/to/the/folder
```

checks every part, opens the bundle and prints the command for the new server:

```bash
bash scripts/new_server.sh path/to/the/folder/restored-DATE
```

That script installs k3s and puts back the certificate, the Secret, the database and the
files. The application itself comes last: run `deploy_remote.py` from your own computer or
the deploy workflow, or load the image by hand and apply `k8s/04-backend.yaml`. The steps
are also written down [in Persian](DR.fa.md).

One thing to know before you run it: it clones this repository for the manifests, so
change `REPO` at its top if yours is another one. How you sign in over SSH stays as it is.

[`test_dr_roundtrip.py`](../tests/test_dr_roundtrip.py) runs the whole way on every push:
build, encrypt, split, send to a stand-in for Telegram, download, check, open, restore and
compare the rows. Try it once with your own data too. A backup counts after it has been
restored.

## Watch it

| Look at | For |
|---|---|
| `/health` | the process is up |
| `/ready` | it can also reach PostgreSQL and Redis. Answers 503 when it cannot. |
| `/metrics` | numbers for Prometheus, with `METRICS_TOKEN` in the `X-Metrics-Token` header |
| **پایش سامانه** in the panel | memory, disk, database, errors from people's browsers |
| The log | every request and every decision of a run, with phone numbers masked |

To close the site for a while, use maintenance mode in the panel. Visitors get a notice,
you get a link that lets you in, and the phone's SMS codes keep arriving.

## What to keep in mind

- **A restart interrupts running scrapes.** The panel marks them as failed and offers to
  continue them. Update when none is running.
- **One copy only.** Do not raise the number of replicas or Uvicorn workers. See
  [what lives in memory](architecture.md#what-lives-in-memory).
- **Divar sessions are not encrypted.** They are in the `cookies` table and in
  `data/cookies/`. Whoever can read them can use the account, so protect the database,
  the `data/` folder and every copy of them.
- **`SECRET_KEY` opens the sealed backups** and the keys saved in the panel. Keep a copy
  of it away from the server.
- **Removing a lead removes its listing too**, with its photos and notes.
- **The database keeps up by itself.** The application brings its tables up to date at
  every start. To go back to an older version, restore the snapshot from before the
  update.
