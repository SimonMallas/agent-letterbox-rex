#!/usr/bin/env bash
set -euo pipefail
EDITION="$(cd "$(dirname "$0")/.." && pwd)"
ROOT="$(mktemp -d /tmp/lb-ring-box.XXXXXX)"
trap 'rm -rf "$ROOT"' EXIT
mkdir -p "$ROOT/box/agent/inbox" "$ROOT/config/agent-letterbox"
ID=2026-10-24T140000-chat-bridge-info-hello-0a1b2c3d
printf -- '---\nid: %s\nfrom: chat-bridge\nto: agent\ntype: info\n---\nhello\n' "$ID" > "$ROOT/box/agent/inbox/$ID.md"
printf '%s\n' "$ROOT/box" > "$ROOT/config/agent-letterbox/default-dir"
cat > "$ROOT/adapter" <<'ADAPTER'
#!/usr/bin/env bash
[[ "${LETTERBOX_DIR:-}" == "$EXPECTED_BOX" ]] || exit 1
printf 'doorbell-outcome v=1 outcome=submitted reason=- target=surface:1\n'
ADAPTER
chmod +x "$ROOT/adapter"
out="$(env -u LETTERBOX_DIR XDG_CONFIG_HOME="$ROOT/config" LETTERBOX_DOORBELL="$ROOT/adapter" EXPECTED_BOX="$(cd -P "$ROOT/box" && pwd -P)" "$EDITION/bin/letterbox" ring agent info "$ID")"
[[ "$out" == 'doorbell-outcome v=1 outcome=submitted reason=- target=surface:1' ]] || { echo "FAIL: explicit adapter receives selected box ($out)" >&2; exit 1; }
echo 'PASS: explicit adapter receives selected box'
