#!/bin/bash
# SorinFlow — Server Setup Script
# Everything a new server needs before the application itself: swap, firewall and
# k3s (scripts/bootstrap.sh), the Secret, PostgreSQL, Redis, and Traefik with
# Let's Encrypt.
#
# Run on: Ubuntu 22.04 or newer, as root
# Usage: SERVER_IP=<public address> DOMAIN=<your domain> bash scripts/server-setup.sh
set -e

SERVER_IP="${SERVER_IP:?set SERVER_IP to the public address of this server}"
DOMAIN="${DOMAIN:-sorinflow.com}"
GITHUB_REPO="https://github.com/sahandmusanezhad/sorinflow-data-manager.git"

echo "======================================"
echo "  SorinFlow Server Setup"
echo "  Server: $SERVER_IP | Domain: $DOMAIN"
echo "======================================"

# ── 1. System update ─────────────────────────────────────────────────────────
echo "[1/4] Updating system..."
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq && apt-get upgrade -y -qq
apt-get install -y -qq curl git

# ── 2. Clone project ──────────────────────────────────────────────────────────
echo "[2/4] Cloning project..."
if [ ! -d /opt/sorinflow ]; then
    git clone "$GITHUB_REPO" /opt/sorinflow
fi
cd /opt/sorinflow

# ── 3. Swap, firewall and k3s ─────────────────────────────────────────────────
echo "[3/4] Preparing the server..."
SERVER_IP="$SERVER_IP" DOMAIN="$DOMAIN" bash scripts/bootstrap.sh
export KUBECONFIG=/etc/rancher/k3s/k3s.yaml

# ── 4. Secret and manifests ───────────────────────────────────────────────────
echo "[4/4] Applying the Secret and the manifests..."
echo ""
echo ">>> Applying Kubernetes namespace and secrets..."
kubectl apply -f k8s/00-namespace.yaml

echo ""
echo ">>> Creating the sorinflow-secrets Secret..."

# Generated, never hardcoded. This file is in a public repo, so anything written
# literally here is a published credential.
#
# Idempotent on purpose. POSTGRES_PASSWORD is baked into the database when its
# volume is first initialised, so regenerating it on a second run would hand the
# app a password the existing PVC has never heard of and every connection would
# fail. If the Secret already exists it is left alone; rotating it is a
# deliberate, ordered operation (see docs/SECRETS.md).
if kubectl get secret sorinflow-secrets -n sorinflow >/dev/null 2>&1; then
  echo "    Secret already exists — leaving it untouched."
  echo "    To rotate, follow the runbook in docs/SECRETS.md (the database password"
  echo "    must be changed inside Postgres first, or the app cannot connect)."
else
  # hex, not base64, for anything interpolated into a URL: +, / and = would
  # need escaping inside DATABASE_URL and REDIS_URL.
  PG_PW=$(openssl rand -hex 24)
  REDIS_PW=$(openssl rand -hex 24)
  APP_SECRET=$(openssl rand -base64 48 | tr -d '\n')
  APP_API_KEY=$(openssl rand -hex 32)
  # The first account. The app does not start on an empty database without it.
  ADMIN_PW=$(openssl rand -hex 12)

  kubectl create secret generic sorinflow-secrets -n sorinflow \
    --from-literal=POSTGRES_USER="sorinflow" \
    --from-literal=POSTGRES_PASSWORD="$PG_PW" \
    --from-literal=POSTGRES_DB="divar_scraper" \
    --from-literal=REDIS_PASSWORD="$REDIS_PW" \
    --from-literal=SECRET_KEY="$APP_SECRET" \
    --from-literal=API_KEY="$APP_API_KEY" \
    --from-literal=SUPER_ADMIN_PASSWORD="$ADMIN_PW" \
    --from-literal=DATABASE_URL="postgresql+asyncpg://sorinflow:$PG_PW@postgres:5432/divar_scraper" \
    --from-literal=REDIS_URL="redis://:$REDIS_PW@redis:6379/0"

  echo "    Secret created with freshly generated values."
fi

echo ""
echo ">>> Applying the manifests..."
kubectl apply -f k8s/02b-postgres-init-configmap.yaml
kubectl apply -f k8s/02-postgres.yaml
kubectl apply -f k8s/03-redis.yaml
kubectl apply -f k8s/06-traefik-acme.yaml
sed "s/host: sorinflow\.com$/host: $DOMAIN/" k8s/05-ingress.yaml | kubectl apply -f -
# Note: 04-backend.yaml comes last, with the application's image

echo ""
echo "======================================"
echo "  Setup complete!"
echo "======================================"
echo ""
echo "NEXT STEPS:"
echo ""
echo "1. Point DNS:"
echo "   $DOMAIN  A  $SERVER_IP"
echo ""
echo "2. Bring the application's image and start it: with the deploy workflow, or"
echo "   by hand. docs/operations.md has both, and what to change in k8s/ for a"
echo "   domain of your own."
echo ""
echo "3. Sign in as admin. This prints the first password:"
echo "   kubectl get secret sorinflow-secrets -n sorinflow -o jsonpath='{.data.SUPER_ADMIN_PASSWORD}' | base64 -d; echo"
echo ""
echo "kubectl get pods -n sorinflow   # check status"
