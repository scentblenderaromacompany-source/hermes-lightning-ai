#!/usr/bin/env python3
"""
{hook_name} — {one_line_description}

{longer_description}

Config: ~/.hermes/{config_name}.json
"""

import json
import os
import sys
import re
from pathlib import Path
from typing import Any, Dict, List, Optional


# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

def _load_config() -> dict:
    config = {
        # Required: path to workspace
        "workspace_path": os.environ.get("HERMES_CONTENT_SYSTEM_PATH", "/teamspace/studios/this_studio/hermes-content-system"),
        # Hook-specific config
        "slug": os.environ.get("MV_CURRENT_SLUG", ""),
        "inject_level": os.environ.get("MV_INJECT_LEVEL", "full"),
    }
    config_path = Path.home() / ".hermes" / "{config_name}.json"
    if config_path.exists():
        try:
            file_cfg = json.loads(config_path.read_text(encoding="utf-8"))
            config.update({k: v for k, v in file_cfg.items() if v is not None and v != ""})
        except Exception:
            pass
    return config


# ---------------------------------------------------------------------------
# Precise Trigger Detection
# ---------------------------------------------------------------------------

# Define precise patterns for when this hook should fire
TRIGGER_PATTERNS = [
    # Add your patterns here
]

def _is_my_trigger(tool_name: str, tool_args: Dict) -> bool:
    """Return True ONLY when this hook should fire."""
    
    # 1. Explicit opt-in via environment variable
    if os.environ.get("YOUR_TRIGGER_ENV_VAR"):
        return True
    
    # 2. Tool-specific patterns
    if tool_name == "terminal":
        cmd = tool_args.get("command", "")
        # Check your specific patterns
        return any(re.search(p, cmd) for p in TRIGGER_PATTERNS)
    
    elif tool_name in ("write_file", "patch"):
        path = tool_args.get("path") or tool_args.get("file_path", "")
        if path:
            # Check if writing to your output directory
            return False  # Implement your logic
    
    elif tool_name == "execute_code":
        code = tool_args.get("code", "")
        return False  # Implement your logic
    
    return False


# ---------------------------------------------------------------------------
# Main Hook Logic
# ---------------------------------------------------------------------------

def _parse_wire_payload(payload: Dict[str, Any]) -> tuple[str, Dict]:
    """Parse shell hooks wire protocol payload."""
    tool_name = payload.get("tool_name", "")
    tool_args = payload.get("tool_input", {}) or {}
    return tool_name, tool_args


def main(payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Main hook entry point."""
    
    cfg = _load_config()
    
    # Parse wire protocol payload
    if payload and "tool_input" in payload:
        tool_name, tool_args = _parse_wire_payload(payload)
    else:
        tool_name = (payload or {}).get("tool_name", "")
        tool_args = (payload or {}).get("tool_args", {})
    
    # PRECISE TRIGGER CHECK
    if not _is_my_trigger(tool_name, tool_args):
        return {
            "status": "skipped",
            "reason": "not_my_trigger",
            "tool": tool_name,
        }
    
    # Your hook logic here
    # ...
    
    return {
        "status": "ok",
        # Your return fields
    }


if __name__ == "__main__":
    try:
        input_data = sys.stdin.read()
        payload = json.loads(input_data) if input_data else {}
        result = main(payload)
        print(json.dumps(result))
    except json.JSONDecodeError as e:
        print(json.dumps({"status": "error", "reason": f"Invalid input: {e}"}))
    except Exception as e:
        print(json.dumps({"status": "error", "reason": str(e)}))