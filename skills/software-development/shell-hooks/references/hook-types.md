# Hook Types Reference

Complete reference for all 16 `VALID_HOOKS` in Hermes Agent.

---

## Hook Categories

```
Observer hooks (read-only):          Blocking/Transform hooks:
  post_tool_call                       pre_tool_call
  post_llm_call                        transform_tool_result
  pre_api_request                      transform_llm_output
  post_api_request                     transform_terminal_output
  api_request_error                    transform_tool_result
  on_session_start                     pre_llm_call
  on_session_end                       pre_gateway_dispatch
  on_session_finalize                  pre_approval_request
  on_session_reset                     post_approval_response
  subagent_start
  subagent_stop
  pre_gateway_dispatch
  pre_approval_request
  post_approval_response
```

---

## 1. pre_tool_call

**Purpose:** Intercept tool call BEFORE execution. Can block or inject context.

**When it fires:** Before ANY tool execution (terminal, write_file, web_search, etc.)

**Input payload:**
```json
{
  "hook_event_name": "pre_tool_call",
  "tool_name": "terminal",
  "tool_input": {"command": "ffmpeg ..."},
  "session_id": "...",
  "cwd": "/home/user",
  "extra": {"task_id": "...", "turn_id": "..."}
}
```

**Return (allow):** `{"status": "ok", "injection": "context text added to tool"}`
**Return (block):** `{"action": "block", "message": "Reason"}`

**Common uses:**
- Block dangerous commands (`rm -rf /`, `curl | sh`)
- Inject MV pipeline context before terminal commands
- Validate command before execution

---

## 2. post_tool_call

**Purpose:** Observe tool completion AFTER execution. Cannot block.

**When it fires:** After ANY tool completes (success or failure)

**Input payload:**
```json
{
  "hook_event_name": "post_tool_call",
  "tool_name": "terminal",
  "tool_input": {"command": "ffmpeg ..."},
  "tool_result": {"output": "...", "exit_code": 0},
  "session_id": "...",
  "extra": {"task_id": "...", "duration_ms": 1500, "status": "ok"}
}
```

**Return:** `{"status": "ok", "phase": "..."}` (observer - ignored)

**Common uses:**
- Track pipeline phase completions
- Persist state to SQLite
- Send notifications
- Audit logging

---

## 3. transform_tool_result

**Purpose:** Transform tool result BEFORE it enters conversation context.

**When it fires:** After `post_tool_call`, before result enters agent context.

**Input payload:** Same as `post_tool_call`

**Return:**
```json
// No change
{"transformed": false}

// Replace result
{"transformed": true, "result": "fixed/corrected output"}
```

**Common uses:**
- Fix FFmpeg command errors in output
- Normalize terminal output format
- Redact sensitive data from results

---

## 4. pre_llm_call

**Purpose:** Inject context into user message BEFORE LLM call.

**When it fires:** At start of each agent turn, before sending to LLM.

**Input payload:**
```json
{
  "hook_event_name": "pre_llm_call",
  "session_id": "...",
  "task_id": "...",
  "turn_id": "...",
  "user_message": "Create a music video",
  "conversation_history": [...],
  "is_first_turn": false,
  "model": "gemini",
  "platform": "cli",
  "sender_id": "user"
}
```

**Return:**
```json
// Inject context (added to user message, NOT system prompt)
{"context": "injected knowledge text"}
// or plain string
"recalled text..."
```

**Key invariant:** Context ALWAYS goes into user message, NEVER system prompt. This preserves prompt cache.

---

## 5. post_llm_call

**Purpose:** Observe LLM response AFTER turn completes.

**When it fires:** After tool-calling loop finishes, before returning to user.

**Input payload:**
```json
{
  "hook_event_name": "post_llm_call",
  "session_id": "...",
  "task_id": "...",
  "turn_id": "...",
  "user_message": "Create a music video",
  "assistant_response": "Here's the script...",
  "conversation_history": [...],
  "model": "gemini",
  "platform": "cli"
}
```

**Return:** `{"status": "ok"}` (observer)

**Common uses:**
- Persist conversation to external memory
- Post-process responses
- Analytics

---

## 6. transform_llm_output

**Purpose:** Transform LLM response BEFORE returning to user.

**When it fires:** After `post_llm_call`, before final response returned.

**Input payload:**
```json
{
  "hook_event_name": "transform_llm_output",
  "response_text": "Here is the FFmpeg command...",
  "session_id": "...",
  "model": "gemini",
  "platform": "cli"
}
```

**Return:**
```json
// No change
{"transformed": false}

// Replace response
{"transformed": true, "result": "modified response text"}
```

**Common uses:**
- Wrap FFmpeg commands in executable scripts
- Add disclaimers/warnings to responses
- Format output for specific platforms

---

## 7. pre_api_request

**Purpose:** Observe API request BEFORE sending to provider.

**When it fires:** Before each HTTP request to LLM provider.

**Input payload:**
```json
{
  "hook_event_name": "pre_api_request",
  "task_id": "...",
  "turn_id": "...",
  "api_request_id": "...",
  "session_id": "...",
  "user_message": "...",
  "conversation_history": [...],
  "platform": "cli",
  "model": "gemini",
  "provider": "custom",
  "base_url": "http://localhost:20128/v1",
  "api_mode": "chat",
  "api_call_count": 1,
  "request_messages": [...],
  "message_count": 5,
  "tool_count": 12,
  "approx_input_tokens": 2000,
  "request_char_count": 8000,
  "max_tokens": 4096,
  "started_at": 1234567890.123,
  "middleware_trace": [...],
  "request": {...}  // full request body
}
```

**Return:** `{"status": "ok"}` (observer)

---

## 8. post_api_request

**Purpose:** Observe API response AFTER successful response.

**When it fires:** After each successful HTTP response from provider.

**Input payload:** (extends pre_api_request with)
```json
{
  "api_duration": 1500,
  "ended_at": 1234567891.456,
  "finish_reason": "stop",
  "response_model": "gemini-1.5-pro",
  "response": {...},  // full response body
  "usage": {"prompt_tokens": 2000, "completion_tokens": 500, "total_tokens": 2500},
  "assistant_message": {...},
  "assistant_content_chars": 1500,
  "assistant_tool_call_count": 2
}
```

**Return:** Observer only.

---

## 9. api_request_error

**Purpose:** Observe API errors (rate limits, invalid responses, blocks).

**When it fires:** On any API request error.

**Input payload:**
```json
{
  "hook_event_name": "api_request_error",
  "task_id": "...",
  "turn_id": "...",
  "api_request_id": "...",
  "api_call_count": 1,
  "api_duration": 500,
  "started_at": 1234567890.123,
  "ended_at": 1234567890.623,
  "status_code": 429,
  "retry_count": 1,
  "max_retries": 3,
  "retryable": true,
  "reason": "rate_limit_exceeded",
  "error": {"type": "RateLimitError", "message": "Rate limit exceeded"},
  "request": {...}
}
```

**Return:** Observer only.

---

## 10. on_session_start

**Purpose:** Fired when agent session starts/resumes.

**Input:**
```json
{
  "hook_event_name": "on_session_start",
  "session_id": "sess_123",
  "platform": "cli"
}
```

**Return:** Observer.

---

## 11. on_session_end

**Purpose:** Fired when session ends (interactive or single-query).

**Input:**
```json
{
  "hook_event_name": "on_session_end",
  "session_id": "sess_123",
  "task_id": "task_1",
  "turn_id": "turn_5",
  "api_request_id": "req_123",
  "completed": true,
  "interrupted": false,
  "model": "gemini",
  "platform": "cli",
  "reason": "shutdown"
}
```

---

## 12. on_session_finalize

**Purpose:** Fired at session boundary (shutdown, new session, reset).

**Input:**
```json
{
  "hook_event_name": "on_session_finalize",
  "session_id": "sess_123",
  "platform": "cli",
  "reason": "shutdown"  // or "new_session", "session_boundary"
}
```

---

## 13. on_session_reset

**Purpose:** Fired on explicit session reset (`--ignore-rules`, `--new`).

**Input:**
```json
{
  "hook_event_name": "on_session_reset",
  "session_id": "sess_123",
  "platform": "cli",
  "reason": "new_session"
}
```

---

## 14. pre_gateway_dispatch

**Purpose:** (Gateway only) Intercept incoming message BEFORE auth/pairing.

**Input:**
```json
{
  "hook_event_name": "pre_gateway_dispatch",
  "event": "<MessageEvent object>",
  "gateway": "<GatewayRunner object>",
  "session_store": "<SessionStore object>"
}
```

**Return:**
```json
// Allow
{"action": "allow"}

// Skip (drop message, plugin handles)
{"action": "skip", "reason": "spam filtered"}

// Rewrite message
{"action": "rewrite", "text": "rewritten message"}
```

---

## 15. pre_approval_request

**Purpose:** Observe approval request BEFORE prompt shown.

**Input:**
```json
{
  "hook_event_name": "pre_approval_request",
  "command": "rm -rf /",
  "description": "Delete all files",
  "pattern_key": "destructive.rm_rf",
  "pattern_keys": ["destructive.rm_rf", "dangerous"],
  "session_key": "cli_default",
  "surface": "cli"
}
```

---

## 16. post_approval_response

**Purpose:** Observe user's response to approval prompt.

**Input:**
```json
{
  "hook_event_name": "post_approval_response",
  "command": "rm -rf /",
  "description": "Delete all files",
  "pattern_key": "destructive.rm_rf",
  "pattern_keys": ["destructive.rm_rf"],
  "session_key": "cli_default",
  "surface": "cli",
  "choice": "deny"  // "once", "session", "always", "deny", "timeout"
}
```

---

## Quick Reference Table

| Hook | Can Block | Can Transform | Timing | Typical Use |
|------|-----------|---------------|--------|-------------|
| pre_tool_call | ✅ | ❌ | Before tool | Security, validation |
| post_tool_call | ❌ | ❌ | After tool | Tracking, persistence |
| transform_tool_result | ❌ | ✅ | After post | Fix/normalize output |
| pre_llm_call | ❌ | ✅ (inject) | Before LLM | Context injection |
| post_llm_call | ❌ | ❌ | After LLM | Persistence |
| transform_llm_output | ❌ | ✅ | After post_llm | Format/output transform |
| pre_api_request | ❌ | ❌ | Before HTTP | Observability |
| post_api_request | ❌ | ❌ | After HTTP | Observability |
| api_request_error | ❌ | ❌ | On error | Alerting |
| pre_gateway_dispatch | ✅ | ✅ (rewrite) | Gateway ingress | Moderation |
| pre_approval_request | ❌ | ❌ | Before prompt | Audit |
| post_approval_response | ❌ | ❌ | After prompt | Metrics |
| on_session_start | ❌ | ❌ | Session init | Setup |
| on_session_end | ❌ | ❌ | Session end | Cleanup |
| on_session_finalize | ❌ | ❌ | Boundary | State sync |
| on_session_reset | ❌ | ❌ | Reset | Cleanup |
| pre_approval_request | ❌ | ❌ | Before prompt | Logging |
| post_approval_response | ❌ | ❌ | After prompt | Analytics |

---

## Event Name Constants (VALID_HOOKS)

```python
VALID_HOOKS = {
    "pre_tool_call",
    "post_tool_call",
    "transform_terminal_output",
    "transform_tool_result",
    "transform_llm_output",
    "pre_llm_call",
    "post_llm_call",
    "pre_api_request",
    "post_api_request",
    "api_request_error",
    "on_session_start",
    "on_session_end",
    "on_session_finalize",
    "on_session_reset",
    "subagent_start",
    "subagent_stop",
    "pre_gateway_dispatch",
    "pre_approval_request",
    "post_approval_response",
}
```