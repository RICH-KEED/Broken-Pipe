#!/usr/bin/env bash
# One-shot VPS setup for NEXUS backend.
# Run from /home/azureuser/Broken-Pipe/backend:
#   bash scripts/setup_vps.sh

set -e

BACKEND_DIR="$(cd "$(dirname "$0")/.." && pwd)"
echo "==> Backend dir: $BACKEND_DIR"

# ── 1. Docker ────────────────────────────────────────────────────────────────
if ! command -v docker &>/dev/null; then
  echo "==> Installing Docker..."
  curl -fsSL https://get.docker.com | sh
  sudo usermod -aG docker "$USER"
  echo "    Docker installed. You may need to log out and back in for group changes."
else
  echo "==> Docker already installed: $(docker --version)"
fi

# ── 2. Python 3.11 ───────────────────────────────────────────────────────────
if ! command -v python3.11 &>/dev/null; then
  echo "==> Installing Python 3.11..."
  sudo apt-get update -qq
  sudo apt-get install -y python3.11 python3.11-venv python3-pip
else
  echo "==> Python already installed: $(python3.11 --version)"
fi

# ── 3. Ollama ─────────────────────────────────────────────────────────────────
if ! command -v ollama &>/dev/null; then
  echo "==> Installing Ollama..."
  curl -fsSL https://ollama.com/install.sh | sh
else
  echo "==> Ollama already installed: $(ollama --version)"
fi

echo "==> Pulling embedding model (nomic-embed-text:v1.5)..."
ollama pull nomic-embed-text:v1.5

# ── 4. Python venv + dependencies ────────────────────────────────────────────
echo "==> Setting up Python venv..."
cd "$BACKEND_DIR"
python3.11 -m venv .venv
.venv/bin/pip install --upgrade pip -q
.venv/bin/pip install -r requirements.txt -q
echo "    Dependencies installed."

# ── 5. Start Redis via Docker Compose ────────────────────────────────────────
echo "==> Starting Redis..."
docker compose up -d
echo "    Redis started."

# ── 6. Firewall: open port 9000 ──────────────────────────────────────────────
echo "==> Opening port 9000..."
sudo ufw allow 9000/tcp || true

# ── 7. Install and enable systemd service ────────────────────────────────────
echo "==> Installing nexus.service..."
sudo cp "$BACKEND_DIR/nexus.service" /etc/systemd/system/nexus.service
sudo systemctl daemon-reload
sudo systemctl enable nexus
sudo systemctl restart nexus
echo "    nexus.service enabled and started."

# ── 8. Status check ──────────────────────────────────────────────────────────
echo ""
echo "==> Status:"
sudo systemctl status nexus --no-pager -l

echo ""
echo "==> Done! Backend running on http://20.197.12.145:9000"
echo "    Health check: curl http://20.197.12.145:9000/healthz"
echo "    Logs:         sudo journalctl -u nexus -f"
