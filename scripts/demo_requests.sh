#!/usr/bin/env bash
set -euo pipefail
BASE_URL="${BASE_URL:-http://localhost:8000}"
TOKEN=$(curl -sS -X POST "$BASE_URL/auth/token" -H 'content-type: application/json' -d '{"username":"developer","password":"developer123"}' | python -c 'import json,sys; print(json.load(sys.stdin)["access_token"])')
curl -sS "$BASE_URL/api/v1/tools" -H "authorization: Bearer $TOKEN"
echo
curl -sS -X POST "$BASE_URL/api/v1/tools/calculator/execute" -H "authorization: Bearer $TOKEN" -H 'content-type: application/json' -d '{"arguments":{"expression":"8 * (4 + 1)"}}'
echo
