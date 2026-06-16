---
name: shell-hooks
description: "Develop, test, and deploy Hermes shell hooks (pre_tool_call, post_tool_call, transform_llm_output, etc.) with precise trigger conditions, schema validation, and lifecycle management."
version: 1.2.0
author: Hermes Agent
license: MIT
tags: [hooks, shell, automation, hermes-agent, pre_tool_call, post_tool_call, transform_tool_result, pre_llm_call, post_llm_call, transform_llm_output, on_session_start, on_session_end]
related_skills: [hermes-agent-skill-authoring, content-ceo, music-video-generation]
---

# Hermes Shell Hooks Development

## Overview

Hermes shell hooks are executable scripts (Python, bash, etc.) that intercept agent events via **stdin/stdout JSON wire protocol**. They run as subprocesses and can inject context, validate commands, transform results, or persist state.

This skill covers: **authoring**, **registering**, **testing**, and **debugging** hooks with precise trigger conditions — not generic "run on everything" patterns.

---

## When to Use

- Need to inject context before LLM calls (`pre_llm_call`)
- Must validate/fix FFmpeg commands before execution (`transform_tool_result`)
- Want to persist phase completions to SQLite (`post_tool_call`)
- Need to lint HyperFrames JSON on save (`post_tool_call` → `hf_lint`)
- Trigger ComfyUI Modal deploy on HyperFrames creation (`post_tool_call` → `hf_render`)
- Audit Modal deploy lifecycle with SQLite history (`modal_state`)

---

## Hook Types & Wire Protocol

All shell hooks receive **stdin JSON** and return **stdout JSON**.

### Common Input Fields

```json
{
  "hook_event_name": "pre_tool_call",
  "tool_name": "terminal",
  "tool_input": {"command": "ffmpeg ..."},
  "tool_result": {...},  // post hooks only
  "session_id": "20260616_...",
  "cwd": "/home/user",
  "extra": {"task_id": "...", "turn_id": "..."}
}
```

### Expected Output

| Hook Type | Success Output | Block/Transform Output |
|-----------|----------------|------------------------|
| `pre_tool_call` | `{"status":"ok","injection":"..."}` | `{"action":"block","message":"..."}` |
| `post_tool_call` | `{"status":"ok","phase":"audio_synthesis"}` | (observer only) |
| `transform_tool_result` | `{"transformed":false}` | `{"transformed":true,"result":"..."}` |
| `pre_llm_call` | `{}  (skipped)` | `{"context":"injected text"}` |
| `post_llm_call` | `{"status":"ok"}` | (observer) |
| `transform_llm_output` | `{"transformed":false}` | `{"transformed":true,"result":"..."}` |

---

## Precise Trigger Design

**Anti-pattern: `matcher: ".* "` fires on everything.**

**Pattern: Match specific tool + args + output signatures.**

```python
def _is_mv_ffmpeg(cmd: str) -> bool:
    """Only true for music video pipeline ffmpeg commands."""
    if "ffmpeg" not in cmd:
        return False
    return any(re.search(p, cmd) for p in [
        r"zoompan", r"drawtext", r"concat", r"filter_complex",
        r"loudnorm", r"dynaudnorm", r"acompressor",
        r"libx264.*crf", r"-vsync\s+cfr", r"-movflags.*faststart",
    ])
```

---

## Project Structure

```
skills/software-development/shell-hooks/
├── SKILL.md
├── references/
│   ├── wire-protocol.md        # stdin/stdout JSON schema
│   ├── trigger-patterns.md     # common match patterns
│   ├── hook-types.md           # all 16 VALID_HOOKS reference
│   └── config-schema.md        # ~/.hermes/config.yaml hooks section
├── templates/
│   ├── py-hook-template.py     # Python hook boilerplate
│   ├── sh-hook-template.sh     # Bash hook boilerplate
│   └── config.yaml-snippet.yaml
├── scripts/
│   ├── test-hook.py            # CLI test runner
│   └── lint-hook.py            # static analysis
└── hooks/                      # example hooks
    ├── mv_pre_tool.py
    ├── mv_post_tool.py
    ├── hf_lint.py
    └── modal_deploy.py
```

---

## Authoring a Hook: Step-by-Step

### 1. Choose the Right Event

| Goal | Event |
|------|-------|
| Inject context before LLM | `pre_llm_call` |
| Block dangerous command | `pre_tool_call` (return `{"action":"block"}`) |
| Validate/fix command result | `transform_tool_result` |
| Transform LLM response | `transform_llm_output` |
| Track phase completions | `post_tool_call` |
| Persist after LLM | `post_llm_call` |
| Session lifecycle | `on_session_start/end/finalize/reset` |

### 2. Use the Template

```python
#!/usr/bin/env python3
"""Hook Name — One-line purpose."""
import json, os, sys, re
from pathlib import Path
from typing import Any, Dict, Optional

def _load_config():
    # load from ~/.hermes/your-hook.json + env
    ...

def _is_trigger(tool_name, tool_args):
    # PRECISE condition — NOT ".*"
    ...

def main(payload: Optional[Dict] = None) -> Dict[str, Any]:
    if payload and "tool_input" in payload:
        tool_name = payload.get("tool_name", "")
        tool_args = payload.get("tool_input", {})
    else:
        tool_name = (payload or {}).get("tool_name", "")
        tool_args = (payload or {}).get("tool_args", {})

    if not _is_trigger(tool_name, tool_args):
        return {"status": "skipped", "reason": "not_my_trigger"}

    # ... do work ...
    return {"status": "ok", ...}

if __name__ == "__main__":
    try:
        input_data = sys.stdin.read()
        payload = json.loads(input_data) if input_data else {}
        result = main(payload)
        print(json.dumps(result))
    except Exception as e:
        print(json.dumps({"status": "error", "reason": str(e)}))
```

---

## Registration

### Method 1: `hermes config set` (interactive)

```bash
hermes config set hooks.pre_tool_call.0.command "python3 ~/.hermes/agent-hooks/my_hook.py"
hermes config set hooks.pre_tool_call.0.matcher "terminal"
hermes config set hooks.pre_tool_call.0.timeout 30
hermes config set hooks_auto_accept true
```

### Method 2: Edit `~/.hermes/config.yaml` directly

```yaml
hooks:
  pre_tool_call:
    - command: "python3 ~/.hermes/agent-hooks/my_hook.py"
      matcher: ".*"
      timeout: 30
  post_tool_call:
    - command: "python3 ~/.hermes/agent-hooks/my_post_hook.py"
      matcher: ".*"
      timeout: 60
hooks_auto_accept: true
```

### Verify

```bash
hermes hooks doctor          # all checks pass
hermes hooks list            # shows registered hooks + approval status
hermes hooks test pre_tool_call --accept-hooks
```

---

## Common Patterns

### 1. Precise ffmpeg detection

```python
MV_FFMPEG_PATTERNS = [
    r"zoompan", r"drawtext", r"concat", r"filter_complex",
    r"loudnorm", r"dynaudnorm", r"acompressor",
    r"libx264.*crf", r"libx264.*preset",
    r"-vsync\s+cfr", r"-movflags.*faststart", r"-pix_fmt.*yuv420p",
]

def _is_mv_ffmpeg(cmd):
    return "ffmpeg" in cmd and any(re.search(p, cmd) for p in MV_FFMPEG_PATTERNS)
```

### 2. File path to slug extraction

```python
def _slug_from_path(path: str) -> str:
    if not path.endswith(".hyperframes.json"):
        return ""
    return Path(path).name.removesuffix(".hyperframes.json")
```

### 3. SQLite state tracking

```python
def _record_phase(slug: str, phase: str):
    PHASE_TO_STATUS = {
        "songwriting": "scripted",
        "audio_synthesis": "audio_ready",
        "scene_planning": "scenes_planned",
        "rendering": "rendered",
    }
    status = PHASE_TO_STATUS.get(phase)
    if status:
        cursor.execute("UPDATE jobs SET status=?, updated_at=datetime('now') WHERE slug=?", (status, slug))
```

---

## Testing Hooks

### 1. Unit test with pytest

```python
def test_mv_pre_tool_skips_non_mv():
    payload = {"hook_event_name": "pre_tool_call", "tool_name": "write_file",
               "tool_input": {"path": "/tmp/test.txt", "content": "test"}}
    result = subprocess.run(["python3", "mv_pre_tool.py"],
                            input=json.dumps(payload), capture_output=True, text=True)
    assert json.loads(result.stdout)["status"] == "skipped"
```

### 2. Integration test via `hermes hooks test`

```bash
hermes --accept-hooks hooks test pre_tool_call
```

### 3. Smoke test with synthetic input

```bash
echo '{"hook_event_name": "pre_tool_call", "tool_name": "terminal", "tool_input": {"command": "ffmpeg -y -i x.png -vf zoompan=z=1.0:d=150 -c:v libx264 out.mp4"}}' | python3 hook.py
```

---

## Debugging

### 1. Check audit logs

```bash
tail -f ~/.hermes/logs/mv_hook_audit.jsonl
tail -f ~/.hermes/logs/hf_hook_audit.jsonl
tail -f ~/.hermes/logs/mv_hook_audit.jsonl
```

### 2. Common failure modes

| Symptom | Cause | Fix |
|---------|-------|-----|
| Hook never fires | `matcher: ".*"` but wrong event | Check `hook_event_name` in payload |
| Timeout | Script > timeout | Increase `timeout` in config |
| `{"status":"skipped"}` | `_is_trigger` returned False | Debug `_is_trigger` logic |
| JSONDecodeError | Script prints to stdout before JSON | All prints → `sys.stderr` |
| Hook blocks agent | Returned `{"action":"block"}` unintentionally | Check return value |

### 3. Dump payload for inspection

```python
# Temporarily add at top of main():
import sys; sys.stderr.write(f"PAYLOAD: {json.dumps(payload)}\n")
```

---

## Common Pitfalls

1. **`matcher: ".*"` on all hooks** → fires on every tool call, massive overhead. Use precise `_is_trigger()` inside the hook instead.

2. **Printing to stdout** → corrupts wire protocol JSON. Use `sys.stderr.write()`.

3. **Missing `json.dumps()` in output** → agent sees invalid JSON. Always `print(json.dumps(result))`.

4. **Forgetting `#!/usr/bin/env python3`** → execution fails. Make executable: `chmod +x hook.py`.

4. **Blocking stdout** → long-running hook stalls agent. Timeout in config + fast-path returns.

5. **Skipping `hooks_auto_accept: true`** → first run prompts at TTY. Set in config or use `--accept-hooks`.

5. **Wrong event name** → returns empty/skipped. Check `hook_event_name` matches hook type.

---

## Verification Checklist

- [ ] Hook script executable (`chmod +x`)
- [ ] Only fires on precise trigger (verified with test payloads)
- [ ] Returns valid JSON on stdout
- [ ] Errors/log to stderr only
- [ ] Timeout configured in `config.yaml`
- [ ] Audit logs written to `~/.hermes/logs/`
- [ ] Registered in `~/.hermes/config.yaml` with `hooks_auto_accept: true`
- [ ] `hermes hooks doctor` shows 🟢 healthy
- [ ] Unit test covers skip/fire cases

---

## References

- `wire-protocol.md` — complete stdin/stdout schema
- `trigger-patterns.md` — battle-tested regex patterns
- `hook-types.md` — all 16 `VALID_HOOKS` with payload examples
- `config-schema.md` — YAML config reference
- `modal-deployment.md` — Modal Labs deployment patterns (pre/post hooks, health checks, state tracking)

---

## One-Shot Recipes

### Create new music video pipeline hook

```bash
# 1. Copy template
cp templates/py-hook-template.py ~/.hermes/agent-hooks/music-video/mv_new_phase.py

# 2. Edit trigger logic
vim ~/.hermes/agent-hooks/music-video/mv_new_phase.py

# 3. Register
hermes config set hooks.post_tool_call.3.command "python3 ~/.hermes/agent-hooks/music-video/mv_new_phase.py"
hermes config set hooks.post_tool_call.3.matcher ".*"
hermes config set hooks.post_tool_call.3.timeout 30

# 4. Test
hermes --accept-hooks hooks test post_tool_call

# 5. Verify
hermes hooks doctor
```

### Add HyperFrames lint to existing pipeline

```bash
# Already built — just verify registration
hermes hooks list | grep hf_lint
hermes hooks doctor
```

### Deploy ComfyUI to Modal Labs

```bash
# 1. Ensure Modal CLI installed and authenticated
modal setup

# 2. Create modal-comfyui directory with comfyui.py and requirements_comfy.txt
#    (see skills/creative/comfyui/references/modal-deployment.md)

# 3. Pre-deploy validation (runs automatically via modal_pre_deploy hook)
hermes --accept-hooks chat -q "modal deploy comfyui.py"

# 4. Post-deploy health check runs automatically (modal_post_deploy hook)
#    - Validates endpoint reachability
#    - Checks model availability (checkpoints, LoRAs, text_encoders, VAEs)
#    - Verifies queue and custom nodes
#    - Confirms GPU availability

# 5. State tracking persists to SQLite (modal_state hook)
#    - Deployment start/complete/fail events
#    - Health check results with JSON details
```

### Create new hook from template

```bash
# 1. Copy appropriate template
cp /teamspace/studios/this_studio/.hermes/skills/software-development/shell-hooks/templates/py-hook-template.py ~/.hermes/agent-hooks/my_hook.py

# 2. Edit the _is_my_trigger() function with precise trigger conditions
#    - Use specific patterns, NOT ".*" catch-all
#    - Check tool_name + tool_args combinations

# 3. Make executable
chmod +x ~/.hermes/agent-hooks/my_hook.py

# 4. Register with precise matcher (not ".*" unless truly universal)
hermes config set hooks.pre_tool_call.5.command "python3 ~/.hermes/agent-hooks/my_hook.py"
hermes config set hooks.pre_tool_call.5.matcher "terminal"
hermes config set hooks.pre_tool_call.5.timeout 30

# 5. Auto-accept to skip TTY prompt
hermes config set hooks_auto_accept true

# 6. Test with synthetic payload
echo '{"hook_event_name": "pre_tool_call", "tool_name": "terminal", "tool_input": {"command": "test"}}' | python3 ~/.hermes/agent-hooks/my_hook.py

# 7. Verify registration
hermes hooks doctor
```

---

## License

MIT — see LICENSE file.
---

*Generated with `hermes-agent-skill-authoring` conventions. Edit in `skills/software-development/shell-hooks/SKILL.md`.*