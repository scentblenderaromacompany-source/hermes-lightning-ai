# Wire Protocol Reference

Complete stdin/stdout JSON schema for Hermes shell hooks.

---

## Input Payload (stdin)

All shell hooks receive a JSON object via stdin with these fields:

```json
{
  "hook_event_name": "string",        // Event name from VALID_HOOKS
  "tool_name": "string|null",         // Tool that triggered (pre/post_tool_call, transform_tool_result)
  "tool_input": "object|null",        // Tool arguments (pre hooks) — alias for "args" in plugin API
  "tool_result": "any|null",          // Tool return value (post hooks, transform_tool_result)
  "session_id": "string",             // Current session ID
  "cwd": "string",                    // Current working directory
  "extra": "object|null"              // Additional context from plugin API
}
```

### Field Details

| Field | Type | Present In | Description |
|-------|------|------------|-------------|
| `hook_event_name` | string | All | One of `VALID_HOOKS` (see hook-types.md) |
| `tool_name` | string | Tool hooks | Tool identifier (e.g., `terminal`, `write_file`, `execute_code`) |
| `tool_input` | object | Pre hooks | Arguments passed to tool (same as `args` in plugin API) |
| `tool_result` | any | Post hooks | Tool return value (same as `result` in plugin API) |
| `session_id` | string | All | Current session identifier |
| `cwd` | string | All | Current working directory |
| `extra` | object | All | Plugin-provided context (task_id, turn_id, api_request_id, etc.) |

---

## Output Payload (stdout)

Hooks MUST write a single JSON object to stdout.

### pre_tool_call

```json
// Allow (continue normally)
{"status": "ok", "injection": "optional context text"}

// Block
{"action": "block", "message": "Reason for blocking"}
// or legacy format:
{"decision": "block", "reason": "Reason for blocking"}
```

### post_tool_call (observer only)

```json
{"status": "ok", "phase_completed": "audio_synthesis", "persisted": true}
// Any non-block return is treated as observer
```

### transform_tool_result

```json
// No transformation
{"transformed": false}

// Replace result
{"transformed": true, "result": "replacement string"}
```

### pre_llm_call

```json
// Inject context into user message
{"context": "relevant text injected before user message"}
// or plain string (equivalent)
"recalled text..."
```

### post_llm_call (observer)

```json
{"status": "ok"}
```

### transform_llm_output

```json
// No transformation
{"transformed": false}

// Replace final response
{"transformed": true, "result": "new response text"}
```

### pre_approval_request / post_approval_response (observer)

```json
{"status": "ok"}
```

### pre_gateway_dispatch (gateway only)

```json
// Allow
{"action": "allow"}
// Skip message entirely
{"action": "skip", "reason": "filtered"}
// Rewrite message text
{"action": "rewrite", "text": "new message text"}
```

### Session hooks (observer)

```json
{"status": "ok"}
```

---

## Wrapper: Shell Hook Dispatcher

The `agent/shell_hooks.py` wrapper handles:

1. **Payload serialization** — builds stdin JSON from plugin hook kwargs
   ```python
   payload = {
       "hook_event_name": event,
       "tool_name": kwargs.get("tool_name"),
       "tool_input": kwargs.get("args"),
       "session_id": kwargs.get("session_id") or kwargs.get("parent_session_id"),
       "cwd": str(Path.cwd()),
       "extra": {k:v for k,v in kwargs.items() if k not in TOP_LEVEL_KEYS}
   }
   ```

2. **Process execution** — spawns subprocess with stdin/stdout pipes

3. **Response parsing** (`_parse_response`)
   - `pre_tool_call`: translates `{"decision":"block", "reason":"..."}` → `{"action":"block", "message":"..."}`
   - `pre_llm_call`: passes `{"context":"..."}` through
   - Others: returns `None` (observer hooks)

---

## Error Handling

- Hook stdout not valid JSON → logged, ignored
- Hook exits non-zero → logged, stdout still parsed for block directive
- Hook timeout → logged, treated as failure
- Hook crash → logged, agent continues

All errors are logged but **never break the agent loop**.

---

## Top-Level Payload Keys (excluded from `extra`)

```python
_TOP_LEVEL_PAYLOAD_KEYS = {
    "tool_name", "args", "session_id", "parent_session_id"
}
```

Everything else from plugin hook kwargs goes into `extra`.

---

## Event-Specific Payload Examples

### pre_tool_call (terminal)

```json
{
  "hook_event_name": "pre_tool_call",
  "tool_name": "terminal",
  "tool_input": {"command": "ffmpeg -y -i input.mp4 -vf zoompan=z=1.0:d=150 out.mp4"},
  "session_id": "20260616_...",
  "cwd": "/home/user",
  "extra": {
    "task_id": "task_123",
    "turn_id": "turn_5",
    "api_request_id": "req_abc",
    "middleware_trace": []
  }
}
```

### post_tool_call (terminal)

```json
{
  "hook_event_name": "post_tool_call",
  "tool_name": "terminal",
  "tool_input": {"command": "ffmpeg ..."},
  "tool_result": {"output": "done", "exit_code": 0},
  "session_id": "20260616_...",
  "cwd": "/home/user",
  "extra": {
    "task_id": "task_123",
    "turn_id": "turn_5",
    "duration_ms": 12500,
    "status": "ok",
    "middleware_trace": []
  }
}
```

### pre_llm_call

```json
{
  "hook_event_name": "pre_llm_call",
  "tool_name": null,
  "tool_input": null,
  "session_id": "20260616_...",
  "cwd": "/home/user",
  "extra": {
    "session_id": "sess_123",
    "task_id": "task_1",
    "turn_id": "turn_5",
    "user_message": "Create a music video",
    "conversation_history": [...],
    "is_first_turn": false,
    "model": "gemini",
    "platform": "cli",
    "sender_id": "user"
  }
}
```

---

## Validation Checklist for Hook Authors

- [ ] Read all input from stdin (not arguments)
- [ ] Write exactly one JSON object to stdout
- [ ] Use `sys.stderr` for all logging/debugging
- [ ] Handle missing/null tool_input gracefully
- [ ] Return proper structure for your hook type
- [ ] Exit 0 on success (even if skipped)
- [ ] Exit non-zero only on internal error
- [ ] Complete within timeout (default 30s pre, 60s post)