#!/usr/bin/env bash
# Builds the place and publishes it via Roblox Open Cloud.
# The API key (x-api-key) is injected by the session's network proxy;
# elsewhere pass it with: ROBLOX_API_KEY=... ./publish.sh
set -euo pipefail
cd "$(dirname "$0")"
UNIVERSE_ID=${UNIVERSE_ID:-10339623115}
PLACE_ID=${PLACE_ID:-115723141931778}
python3 build.py
curl -sS -f -X POST \
  "https://apis.roblox.com/universes/v1/${UNIVERSE_ID}/places/${PLACE_ID}/versions?versionType=Published" \
  -H "Content-Type: application/xml" \
  ${ROBLOX_API_KEY:+-H "x-api-key: ${ROBLOX_API_KEY}"} \
  --data-binary @CryptoMiner.rbxlx
echo
