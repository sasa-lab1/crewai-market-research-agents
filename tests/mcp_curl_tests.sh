#!/usr/bin/env bash
# Test each MCP research tool with curl.
# Start the server first:  python -m gtm_crew.mcp_server
# Usage:                   bash tests/mcp_curl_tests.sh [MCP_URL]

MCP_URL="${1:-${MCP_SERVER_URL:-http://127.0.0.1:8000/mcp}}"
PY="${PYTHON:-python}"
PASS=0; FAIL=0

# call <id> <json-rpc method> <params-json>  -> prints the JSON-RPC response
call() {
  curl -s --max-time 90 "$MCP_URL" \
    -H 'Content-Type: application/json' \
    -H 'Accept: application/json, text/event-stream' \
    -d "{\"jsonrpc\":\"2.0\",\"id\":$1,\"method\":\"$2\",\"params\":$3}"
}

# check <name> <response> <python expression over r (the tool result, or the raw response)>
check() {
  local name="$1" resp="$2" expr="$3"
  if echo "$resp" | "$PY" -c "
import sys, json
resp = json.load(sys.stdin)
r = resp
try:
    r = json.loads(resp['result']['content'][0]['text'])
except (KeyError, IndexError, ValueError):
    pass
assert $expr, r
" 2>/tmp/mcp_check_err; then
    echo "PASS  $name"; PASS=$((PASS+1))
  else
    echo "FAIL  $name"; sed 's/^/      /' /tmp/mcp_check_err | tail -3; FAIL=$((FAIL+1))
  fi
}

echo "MCP server: $MCP_URL"

# 1. Handshake
R=$(call 1 initialize '{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"curl-test","version":"1"}}')
check "initialize returns server info" "$R" "r['result']['serverInfo']['name'] == 'gtm-research'"

# 2. Tool discovery
R=$(call 2 tools/list '{}')
check "tools/list has web_search, fetch_page, check_links" "$R" \
  "{t['name'] for t in r['result']['tools']} == {'web_search', 'fetch_page', 'check_links'}"

# 3. fetch_page: a real pricing page
R=$(call 3 tools/call '{"name":"fetch_page","arguments":{"url":"https://otter.ai/pricing"}}')
check "fetch_page reads a live page" "$R" "r['ok'] and r['status'] == 200 and len(r['text']) > 200 and r['retrieved_at']"

# 4. fetch_page: a missing page is reported, not raised
R=$(call 4 tools/call '{"name":"fetch_page","arguments":{"url":"https://example.com/this-page-does-not-exist"}}')
check "fetch_page reports a 404 cleanly" "$R" "r['ok'] is False and r['status'] == 404"

# 5. fetch_page: an unreachable host is reported, not raised
R=$(call 5 tools/call '{"name":"fetch_page","arguments":{"url":"https://no-such-host.invalid/"}}')
check "fetch_page reports a DNS failure cleanly" "$R" "r['ok'] is False and r['status'] is None"

# 6. check_links: one good, one broken, one duplicate
R=$(call 6 tools/call '{"name":"check_links","arguments":{"urls":["https://www.fireflies.ai/pricing","https://example.com/nope-404","https://www.fireflies.ai/pricing"]}}')
check "check_links flags the broken link and de-duplicates" "$R" \
  "r['checked'] == 2 and r['broken'] == ['https://example.com/nope-404']"

# 7. web_search: results with a key, a clear error without one
R=$(call 7 tools/call '{"name":"web_search","arguments":{"query":"otter.ai pricing","num_results":3}}')
check "web_search returns results (or a clear missing-key error)" "$R" \
  "(len(r['results']) > 0 and r['results'][0]['url']) or 'SERPAPI_API_KEY' in r.get('error', '')"

# 8. Bad input: unknown tool
R=$(call 8 tools/call '{"name":"no_such_tool","arguments":{}}')
check "unknown tool returns an error" "$R" "resp.get('error') or resp['result'].get('isError')"

echo "----"
echo "$PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ]
