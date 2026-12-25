#!/bin/bash

# ===========================================
# SorinFlow Divar Scraper - Startup Script
# ===========================================
# The first run writes .env with fresh passwords, builds the image and starts
# everything. Later runs keep .env and rebuild only what changed.
#
#   ./start.sh                    everything, with nginx on ports 80 and 443
#   ./start.sh db redis backend   the same without nginx, for another proxy

set -euo pipefail
cd "$(dirname "$0")"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}"
echo "=============================================="
echo "  SorinFlow Divar Scraper - Setup & Deploy"
echo "=============================================="
echo -e "${NC}"

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo -e "${RED}Docker is not installed. Please install Docker first.${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Docker is installed${NC}"

# Check if Docker Compose is available
if ! docker compose version &> /dev/null; then
    echo -e "${RED}Docker Compose is not available. Please install Docker Compose.${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Docker Compose is available${NC}"

# Create .env file if not exists. Never again after that: PostgreSQL takes its
# password once, when its volume is made, and a new one would lock us out.
if [ ! -f .env ]; then
    (umask 077; sed \
        -e "s|^POSTGRES_PASSWORD=.*|POSTGRES_PASSWORD=$(openssl rand -hex 24)|" \
        -e "s|^REDIS_PASSWORD=.*|REDIS_PASSWORD=$(openssl rand -hex 24)|" \
        -e "s|^SECRET_KEY=.*|SECRET_KEY=$(openssl rand -hex 32)|" \
        -e "s|^SUPER_ADMIN_PASSWORD=.*|SUPER_ADMIN_PASSWORD=$(openssl rand -hex 12)|" \
        .env.example > .env)
    echo -e "${GREEN}✓ Created .env with fresh passwords${NC}"
    echo -e "${YELLOW}⚠ Put your own domain in it: the DOMAIN line${NC}"
fi

# Build what changed and start. Returns once the database and Redis are healthy.
echo -e "${BLUE}Building and starting...${NC}"
docker compose up -d --build "$@"

# Wait for the application: the first start also creates the tables
echo -e "${BLUE}Waiting for the application...${NC}"
ready=no
for _ in $(seq 1 60); do
    if curl -fs http://127.0.0.1:8000/ready &> /dev/null; then
        ready=yes
        break
    fi
    sleep 2
done

if [ "$ready" = no ]; then
    echo -e "${RED}✗ The application is not ready. Its log says why:${NC}"
    echo "  docker compose logs --tail 50 backend"
    exit 1
fi

echo -e "${GREEN}✓ PostgreSQL, Redis and the application are ready${NC}"

# Display access information
if docker compose ps --services --status running | grep -qx nginx; then
    url=http://localhost
else
    url=http://localhost:8000
fi
echo ""
echo -e "${GREEN}=============================================="
echo "  Deployment Complete!"
echo "=============================================="
echo -e "${NC}"
echo -e "Access your application:"
echo -e "  ${BLUE}Dashboard:${NC} $url/dashboard/"
echo -e "  ${BLUE}API Docs:${NC}  $url/api/docs"
echo ""
echo -e "Sign in as ${GREEN}admin${NC}. This prints the password:"
echo "  grep SUPER_ADMIN_PASSWORD .env"
echo ""
echo -e "${YELLOW}Next Steps:${NC}"
echo "  1. Before anyone else uses it: HTTPS, see docs/operations.md"
echo "  2. Login to Divar at /dashboard → Authentication"
echo "  3. Configure proxies if needed"
echo "  4. Start scraping jobs"
echo ""
echo -e "View logs: ${BLUE}docker compose logs -f backend${NC}"
echo -e "Stop:      ${BLUE}docker compose down${NC}"
echo ""
