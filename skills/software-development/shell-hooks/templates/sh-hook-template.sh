#!/usr/bin/env bash
#
# {hook_name} — {one_line_description}
#
# Bash hook template for Hermes shell hooks.
# Reads JSON from stdin, writes JSON to stdout.

set -euo pipefail

# Parse stdin JSON
input_json=$(cat)

# Extract fields using jq (install: apt-get install jq / brew install jq)
hook_event_name=$(echo "$input_json" | jq -r '.hook_event_name // ""')
tool_name=$(echo "$input_json" | jq -r '.tool_name // ""')
tool_input=$(echo "$input_json" | jq -c '.tool_input // {}')
tool_result=$(echo "$input_json" | jq -c '.tool_result // null')
session_id=$(echo "$input_json" | jq -r '.session_id // ""')
cwd=$(echo "$input_json" | jq -r '.cwd // ""')

# Helper: log to stderr (not stdout!)
log() {
    echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] $*" >&2
}

# Precise trigger check
is_my_trigger() {
    local tool_name="$1"
    local tool_input_json="$2"
    
    # Example: only fire on terminal with ffmpeg
    if [[ "$tool_name" == "terminal" ]]; then
        local cmd=$(echo "$tool_input_json" | jq -r '.command // ""')
        if [[ "$cmd" == *ffmpeg* ]]; then
            return 0
        fi
    fi
    
    # Example: write_file to specific directories
    if [[ "$tool_name" == "write_file" || "$tool_name" == "patch" ]]; then
        local path=$(echo "$tool_input_json" | jq -r '.path // .file_path // ""')
        if [[ "$path" == *"/scripts/"* || "$path" == *"/frames/"* ]]; then
            return 0
        fi
    fi
    
    return 1
}

# Main logic
if ! is_my_trigger "$tool_name" "$tool_input"; then
    echo '{"status": "skipped", "reason": "not_my_trigger", "tool": "'"$tool_name"'"}'
    exit 0
fi

# Your hook logic here
log "Hook triggered for $tool_name"

# Example: inject context for pre_tool_call
if [[ "$hook_event_name" == "pre_tool_call" ]]; then
    # Output injection
    cat <<'EOF'
{
  "status": "ok",
  "injection": "Your context text here"
}
EOF
    exit 0
fi

# Example: track phase for post_tool_call
if [[ "$hook_event_name" == "post_tool_call" ]]; then
    # Parse tool result
    local exit_code=$(echo "$tool_result" | jq -r '.exit_code // 0')
    local output=$(echo "$tool_result" | jq -r '.output // ""')
    
    # Detect phase...
    local phase="unknown"
    
    echo "{\"status\": \"ok\", \"phase_completed\": \"$phase\", \"tool\": \"$tool_name\"}"
    exit 0
fi

# Default success
echo '{"status": "ok"}'
exit 0