#!/bin/sh
set -e

# KAN-34: single entrypoint that auto-detects a usable NVIDIA GPU and picks
# the right Compose files - plain `docker compose up` has no "use GPU if
# present, else skip" mechanism, which is why docker-compose.gpu.yml (KAN-21)
# is a separate opt-in overlay rather than baked into the base file.
cd "$(dirname "$0")"

gpu_capable() {
  # Both checks matter: nvidia-smi alone only proves a GPU+driver exist, not
  # that Docker can actually reach it - a host with a GPU but no NVIDIA
  # Container Toolkit installed would otherwise be wrongly treated as ready.
  command -v nvidia-smi >/dev/null 2>&1 \
    && nvidia-smi >/dev/null 2>&1 \
    && docker info --format '{{.Runtimes}}' 2>/dev/null | grep -q nvidia
}

if gpu_capable; then
  echo "Compatible NVIDIA GPU + Docker nvidia runtime detected - starting in GPU mode."
  if docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build; then
    exit 0
  fi
  # Detection passed but startup itself still failed (e.g. a flaky/
  # misconfigured toolkit) - fall back rather than leaving the system down.
  echo "GPU-mode startup failed - falling back to CPU-only mode." >&2
fi

echo "Starting in CPU-only mode."
docker compose -f docker-compose.yml up -d --build
