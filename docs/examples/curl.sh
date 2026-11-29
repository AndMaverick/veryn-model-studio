#!/bin/bash
# Examples against the local API. Start Studio first.
B=http://127.0.0.1:8765
curl -s $B/api/health
curl -s $B/api/model | python3 -m json.tool | head -30
# validate a specification you already have
curl -s $B/api/validate -d @validate_request.json   # {"spec": {...}, "brief": {...}}
# render a valid specification to HTML
curl -s $B/api/render -d @validate_request.json | python3 -c "import sys,json;print(json.load(sys.stdin)['html'][:300])"
