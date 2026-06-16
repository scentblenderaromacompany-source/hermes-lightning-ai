# Config Schema Reference

Complete reference for `~/.hermes/config.yaml` hooks section.

---

## Full Hooks Configuration Schema

```yaml
hooks:
  pre_tool_call:
    - command: "string"       # Required: full command to execute
      matcher: "regex"        # Optional: tool name regex (default: ".*")
      timeout: 30             # Optional: seconds (default: 30, max: 300)
  post_tool_call:
    - command: "string"
      matcher: "regex"
      timeout: 60
  transform_tool_result:
    - command: "string"
      matcher: "regex"
      timeout: 30
  pre_llm_call:
    - command: "string"
      timeout: 30             # No matcher for LLM hooks
  post_llm_call:
    - command: "string"
      timeout: 30
  transform_llm_output:
    - command: "string"
      timeout: 30
  pre_api_request:
    - command: "string"
      timeout: 30
  post_api_request:
    - command: "string"
      timeout: 30
  api_request_error:
    - command: "string"
      timeout: 30
  on_session_start:
    - command: "string"
      timeout: 30
  on_session_end:
    - command: "string"
      timeout: 30
  on_session_finalize:
    - command: "string"
      timeout: 30
  on_session_reset:
    - command: "string"
      timeout: 30
  pre_gateway_dispatch:
    - command: "string"
      timeout: 30
  pre_approval_request:
    - command: "string"
      timeout: 30
  post_approval_response:
    - command: "string"
      timeout: 30
  subagent_start:
    - command: "string"
      timeout: 30
  subagent_stop:
    - command: "string"
      timeout: 30

hooks_auto_accept: true       # Skip TTY prompt on first run (default: false)
```

---

## Field Reference

### command (required)
Full command to execute. Can include arguments.

**Examples:**
```yaml
- command: "python3 ~/.hermes/agent-hooks/my_hook.py"
- command: "/usr/local/bin/my-hook"
- command: "bash ~/.hermes/agent-hooks/scripts/my_hook.sh"
- command: "python3 -m my_module.hook"
```

**Best practices:**
- Use absolute paths or `~/.hermes/agent-hooks/...`
- Make scripts executable: `chmod +x hook.py`
- Include shebang: `#!/usr/bin/env python3`

### matcher (optional, pre/post_tool_call only)
Regex pattern to match against `tool_name`.

**Default:** `".*"` (matches all tools)

**Examples:**
```yaml
# Only terminal commands
matcher: "terminal"

# Terminal or write_file
matcher: "terminal|write_file"

# Any ffmpeg command (matches terminal with ffmpeg)
matcher: ".*"

# Specific tools only
matcher: "terminal|web_search|execute_code"
```

**Note:** Matcher is ONLY honored for `pre_tool_call` and `post_tool_call`. For other hooks, it's ignored (these hooks don't have a tool_name to match against).

### timeout (optional)
Maximum seconds to wait for hook completion.

**Defaults:**
- `pre_tool_call`: 30s
- `post_tool_call`: 60s
- `transform_tool_result`: 30s
- `transform_llm_output`: 30s
- LLM hooks (`pre_llm_call`, etc.): 30s
- API hooks: 30s
- Session hooks: 30s

**Limits:** Min 1s, Max 300s (5 minutes). Values outside clamped.

**Long-running hooks:**
```yaml
- command: "python3 ~/.hermes/agent-hooks/render_hook.py"
  timeout: 600  # 10 minutes for render hooks
```

### hooks_auto_accept (optional)
**Type:** boolean
**Default:** `false`

When `true`, skips TTY consent prompt on first run. Equivalent to `--accept-hooks` CLI flag.

**Recommended:** Set to `true` for automated environments (CI, scheduled tasks).

---

## Complete Example

```yaml
model:
  default: "gemini"
  provider: "custom"
  base_url: "http://127.0.0.1:20128/v1"

hooks:
  pre_tool_call:
    - command: "python3 ~/.hermes/agent-hooks/music-video/mv_pre_tool.py"
      matcher: ".*"
      timeout: 30
    - command: "python3 ~/.hermes/agent-hooks/mem0_pre_tool.py"
      matcher: ".*"
      timeout: 30

  post_tool_call:
    - command: "python3 ~/.hermes/agent-hooks/mem0_post_tool.py"
      matcher: ".*"
      timeout: 60
    - command: "python3 ~/.hermes/agent-hooks/music-video/mv_post_tool.py"
      matcher: ".*"
      timeout: 60
    - command: "python3 ~/.hermes/agent-hooks/music-video/hf_lint.py"
      matcher: ".*"
      timeout: 30
    - command: "python3 ~/.hermes/agent-hooks/music-video/hf_render.py"
      matcher: ".*"
      timeout: 60
    - command: "python3 ~/.hermes/agent-hooks/music-video/modal_post_deploy.py"
      matcher: ".*"
      timeout: 60
    - command: "python3 ~/.hermes/agent-hooks/music-video/modal_state.py"
      matcher: ".*"
      timeout: 30

  transform_tool_result:
    - command: "python3 ~/.hermes/agent-hooks/music-video/mv_transform_tool_result.py"
      matcher: ".*"
      timeout: 30

  pre_llm_call:
    - command: "python3 ~/.hermes/agent-hooks/music-video/mv_pre_llm_call.py"
      timeout: 30

  post_llm_call:
    - command: "python3 ~/.hermes/agent-hooks/music-video/mv_post_llm_call.py"
      timeout: 30

  transform_llm_output:
    - command: "python3 ~/.hermes/agent-hooks/music-video/mv_transform_llm_output.py"
      timeout: 30

  pre_llm_call:
    - command: "python3 ~/.hermes/agent-hooks/music-video/mv_pre_llm_call.py"
      timeout: 30

  # Modal deployment hooks
  pre_tool_call:
    - command: "python3 ~/.hermes/agent-hooks/music-video/modal_pre_deploy.py"
      matcher: ".*"
      timeout: 30

  post_tool_call:
    - command: "python3 ~/.hermes/agent-hooks/music-video/modal_deploy.py"
      matcher: ".*"
      timeout: 600    # Long timeout for deployment
    - command: "python3 ~/.hermes/agent-hooks/music-video/modal_post_deploy.py"
      matcher: ".*"
      timeout: 60
    - command: "python3 ~/.hermes/agent-hooks/music-video/modal_state.py"
      matcher: ".*"
      timeout: 30

  # LLM hooks
  pre_llm_call:
    - command: "python3 ~/.hermes/agent-hooks/music-video/mv_pre_llm_call.py"
      timeout: 30

  post_llm_call:
    - command: "python3 ~/.hermes/agent-hooks/music-video/mv_post_llm_call.py"
      timeout: 30

  transform_llm_output:
    - command: "python3 ~/.hermes/agent-hooks/music-video/mv_transform_llm_output.py"
      timeout: 30

hooks_auto_accept: true
```

---

## Registration Methods

### Method 1: CLI (interactive)

```bash
# Add hook
hermes config set hooks.pre_tool_call.0.command "python3 ~/.hermes/agent-hooks/my_hook.py"
hermes config set hooks.pre_tool_call.0.matcher "terminal"
hermes config set hooks.pre_tool_call.0.timeout 30

# Enable auto-accept
hermes config set hooks_auto_accept true

# Verify
hermes hooks list
hermes hooks doctor
```

### Method 2: Direct YAML edit

```bash
# Edit directly
vim ~/.hermes/config.yaml

# Or use Python
python3 -c "
import yaml
with open('~/.hermes/config.yaml') as f:
    cfg = yaml.safe_load(f)
cfg['hooks']['pre_tool_call'].append({'command': 'python3 ~/hook.py', 'matcher': '.*', 'timeout': 30})
cfg['hooks_auto_accept'] = True
with open('~/.hermes/config.yaml', 'w') as f:
    yaml.dump(cfg, f, default_flow_style=False, sort_keys=False)
"
```

---

## Validation Rules

### Parsing (`_parse_hooks_block`)

1. `hooks` must be a dict (or missing/empty = no hooks)
2. Each event key must be in `VALID_HOOKS`
3. Each event value must be a list
4. Each list entry must be a dict with `command` (required, non-empty string)
4. `matcher` must be string (if present)
5. `timeout` must be int ≥1, ≤300
6. Unknown events → warning + skip
6. Malformed entries → warning + skip

### Error Messages

| Issue | Message |
|-------|---------|
| Unknown event | `unknown hook event 'X' in hooks: config (valid: ...)` |
| Not a list | `hooks.X must be a list of hook definitions; got dict` |
| Missing command | `hooks.X[N] is missing a non-empty 'command' field` |
| Bad matcher | `hooks.X[N].matcher must be a string regex; ignoring` |
| Bad timeout | `hooks.X[N].timeout must be an int (got X); using default 30s` |
| Timeout < 1 | `hooks.X[N].timeout must be >=1; using default 30s` |
| Timeout > 300 | `hooks.X[N].timeout=X exceeds max 300s; clamping` |

---

## Allowlist / Consent

### Files
- `~/.hermes/shell-hooks-allowlist.json` — persisted approvals

### Format
```json
{
  "approvals": [
    {
      "approved_at": "2026-06-16T06:34:16.035491Z",
      "command": "python3 /home/user/.hermes/agent-hooks/my_hook.py",
      "event": "pre_tool_call",
      "script_mtime_at_approval": "2026-06-16T06:26:16.435488Z"
    }
  ]
}
```

### Approval Flow

1. First run → TTY prompt (unless `hooks_auto_accept: true` or `--accept-hooks`)
2. User approves → record in allowlist with current script mtime
3. Subsequent runs → check allowlist, skip if mtime unchanged
4. Script modified → warn, require re-approval

### CLI Commands

```bash
# List hooks with approval status
hermes hooks list

# Test hook
hermes hooks test pre_tool_call --accept-hooks

# Revoke approval
hermes hooks revoke "python3 ~/.hermes/agent-hooks/my_hook.py"

# Full health check
hermes hooks doctor
```

---

## Complete Config.yaml Template

```yaml
# ~/.hermes/config.yaml

model:
  default: "gemini"
  provider: "custom"
  base_url: "http://127.0.0.1:20128/v1"

# Toolsets to load
toolsets:
  - hermes-cli

hooks:
  # Music Video Pipeline
  pre_tool_call:
    - command: "python3 ~/.hermes/agent-hooks/music-video/mv_pre_tool.py"
      matcher: ".*"
      timeout: 30
  post_tool_call:
    - command: "python3 ~/.hermes/agent-hooks/music-video/mv_post_tool.py"
      matcher: ".*"
      timeout: 60
    - command: "python3 ~/.hermes/agent-hooks/music-video/hf_lint.py"
      matcher: ".*"
      timeout: 30
    - command: "python3 ~/.hermes/agent-hooks/music-video/hf_render.py"
      matcher: ".*"
      timeout: 60

  # Transform hooks
  transform_tool_result:
    - command: "python3 ~/.hermes/agent-hooks/music-video/mv_transform_tool_result.py"
      matcher: ".*"
      timeout: 30

  # LLM hooks
  pre_llm_call:
    - command: "python3 ~/.hermes/agent-hooks/music-video/mv_pre_llm_call.py"
      timeout: 30
  post_llm_call:
    - command: "python3 ~/.hermes/agent-hooks/music-video/mv_post_llm_call.py"
      timeout: 30
  transform_llm_output:
    - command: "python3 ~/.hermes/agent-hooks/music-video/mv_transform_llm_output.py"
      timeout: 30

  # Modal deployment
  pre_tool_call:
    - command: "python3 ~/.hermes/agent-hooks/music-video/modal_pre_deploy.py"
      matcher: ".*"
      timeout: 30
  post_tool_call:
    - command: "python3 ~/.hermes/agent-hooks/music-video/modal_deploy.py"
      matcher: ".*"
      timeout: 600
    - command: "python3 ~/.hermes/agent-hooks/music-video/modal_post_deploy.py"
      matcher: ".*"
      timeout: 60
    - command: "python3 ~/.hermes/agent-hooks/music-video/modal_state.py"
      matcher: ".*"
      timeout: 30

hooks_auto_accept: true

# Asset paths
memory:
  memory_enabled: true
  provider: mem0
  mem0:
    user_id: boss
    agent_id: hermes
    rerank: true
    version: v2.1
```