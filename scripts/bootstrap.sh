#!/usr/bin/env bash
# Bootstrap the SorinFlow server: swap, firewall, k3s (single node).
# Idempotent — safe to re-run. Runs as root on Ubuntu.
set -euo pipefail

SERVER_IP="${SERVER_IP:?set SERVER_IP to the public address of this server}"
DOMAIN="${DOMAIN:-sorinflow.com}"

echo "==== [1/4] Swap (server has little RAM, no swap) ===="
if ! swapon --show | grep -q '/swapfile'; then
  fallocate -l 4G /swapfile
  chmod 600 /swapfile
  mkswap /swapfile >/dev/null
  swapon /swapfile
  grep -q '/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
  echo "swap enabled (4G)"
else
  echo "swap already present"
fi

echo "==== [2/4] Base packages + firewall ===="
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq curl git ufw >/dev/null
ufw allow 22/tcp   >/dev/null
ufw allow 80/tcp   >/dev/null
ufw allow 443/tcp  >/dev/null
ufw allow 6443/tcp >/dev/null   # k3s API (optional external kubectl)
ufw --force enable >/dev/null
echo "firewall: 22/80/443/6443 allowed"

echo "==== [3/4] Install k3s (Traefik + local-path built in) ===="
if ! systemctl is-active --quiet k3s; then
  curl -sfL https://get.k3s.io | \
    INSTALL_K3S_EXEC="--tls-san ${SERVER_IP} --tls-san ${DOMAIN} --write-kubeconfig-mode 644" \
    sh -
else
  echo "k3s already active"
fi
export KUBECONFIG=/etc/rancher/k3s/k3s.yaml
grep -q 'KUBECONFIG=/etc/rancher/k3s' /root/.bashrc || \
  echo 'export KUBECONFIG=/etc/rancher/k3s/k3s.yaml' >> /root/.bashrc

echo "==== [4/4] Wait for node Ready, and for Traefik ===="
# k3s answers before its node has signed up, and kubectl wait gives up at once
# when there is nothing to wait for.
for _ in $(seq 1 60); do
  kubectl get nodes --no-headers 2>/dev/null | grep -q . && break
  sleep 2
done
kubectl wait --for=condition=Ready node --all --timeout=180s
# Traefik arrives a little later, and k8s/05-ingress.yaml needs a type it brings.
for _ in $(seq 1 60); do
  kubectl get crd middlewares.traefik.io >/dev/null 2>&1 && break
  sleep 5
done
kubectl wait --for=condition=Established crd/middlewares.traefik.io --timeout=30s
kubectl get nodes -o wide
echo "BOOTSTRAP_OK"
