#!/bin/sh
set -e

: "${LLM_MODEL:=llama3.2:3b}"

ollama serve &
SERVE_PID=$!

# Wait for the server socket before touching the CLI - `ollama list` fails
# fast while the daemon is still starting up.
until ollama list >/dev/null 2>&1; do
  sleep 1
done

# Only pull if the model isn't already cached in the volume - this is what
# makes every run after the first fully offline (KAN-12).
if ! ollama list | grep -q "$LLM_MODEL"; then
  echo "Model $LLM_MODEL not found locally, pulling..."
  ollama pull "$LLM_MODEL"
else
  echo "Model $LLM_MODEL already present, skipping pull."
fi

wait "$SERVE_PID"
