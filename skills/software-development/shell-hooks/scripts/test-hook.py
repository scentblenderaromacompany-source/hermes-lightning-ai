#!/usr/bin/env python3
"""
Test runner for shell hooks.
Usage: python3 test-hook.py <hook_module> [--payload PATH_TO_JSON]
"""

import json
import sys
import subprocess
import os
from pathlib import Path

HOOK_DIR = Path(__file__).parent.parent / "hooks"

def run_hook(hook_name: str, payload: dict) -> dict:
    """Run a hook and return parsed JSON result."""
    hook_path = Path(__file__).parent.parent / "hooks" / f"{hook_name}.py"
    if not hook_path.exists():
        return {"error": f"Hook not found: {hook_path}"}
    
    try:
        result = subprocess.run(
            ["python3", str(hook_path)],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            timeout=30,
            cwd=str(Path(__file__).parent.parent)
        )
        
        if result.returncode != 0:
            return {"error": f"Hook exited with code {result.returncode}", "stderr": result.stderr}
        
        try:
            return json.loads(result.stdout)
        except json.JSONDecodeError as e:
            return {"error": f"Invalid JSON output: {e}", "stdout": result.stdout[:500]}
            
    except subprocess.TimeoutExpired:
        return {"error": "Hook timed out (>30s)"}
    except Exception as e:
        return {"error": str(e)}


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 test-hook.py <hook_module> [--payload <json_file>]")
        print("Available hooks:")
        for hook in sorted(HOOK_DIR.glob("*.py")):
            if hook.name.startswith("mv_") or hook.name.startswith("hf_") or hook.name.startswith("modal_"):
                print(f"  {hook.stem}")
        sys.exit(1)
    
    hook_name = sys.argv[1]
    payload = {}
    
    if "--payload" in sys.argv:
        payload_idx = sys.argv.index("--payload")
        if payload_idx + 1 < len(sys.argv):
            payload_path = sys.argv[payload_idx + 1]
            with open(payload_path) as f:
                payload = json.load(f)
    
    # Default test payloads for known hooks
    if not payload:
        payload = get_default_payload(sys.argv[1])
    
    print(f"Testing {hook_name}...")
    print(f"Payload: {json.dumps(payload, indent=2)[:500]}...")
    print()
    
    result = run_hook(sys.argv[1], payload)
    print(f"Result: {json.dumps(result, indent=2)}")
    
    if "error" in result:
        sys.exit(1)


def get_default_payload(hook_name: str) -> dict:
    """Return default test payload for known hooks."""
    
    if hook_name == "mv_pre_tool":
        return {
            "hook_event_name": "pre_tool_call",
            "tool_name": "terminal",
            "tool_input": {
                "command": "ffmpeg -y -i key_intro.png -vf \"zoompan=z=1.0:d=150\" -c:v libx264 seg_0.mp4"
            },
            "session_id": "test",
            "cwd": "/tmp",
            "extra": {}
        }
    
    elif hook_name == "mv_post_tool":
        return {
            "hook_event_name": "post_tool_call",
            "tool_name": "terminal",
            "tool_input": {
                "command": "ffmpeg -y -i key_intro.png -vf \"zoompan=z=1.0:d=150\" -c:v libx264 segments/seg_0.mp4"
            },
            "tool_result": {"output": "done", "exit_code": 0},
            "session_id": "test",
            "cwd": "/tmp",
            "extra": {}
        }
    
    elif hook_name == "mv_transform_tool_result":
        return {
            "hook_event_name": "transform_tool_result",
            "tool_name": "terminal",
            "tool_input": {
                "command": 'ffmpeg -y -i key_intro.png -vf "zoompan=z=1.0:d=1" -c:v libx264 seg_0.mp4'
            },
            "tool_result": {"output": "done", "exit_code": 0},
            "session_id": "test",
            "cwd": "/tmp",
        }
    
    elif hook_name == "mv_pre_llm_call":
        return {
            "hook_event_name": "pre_llm_call",
            "user_message": "Create a synthwave music video for Neon Dreams",
            "session_id": "test",
            "task_id": "task1",
            "turn_id": "turn1",
            "conversation_history": [],
            "is_first_turn": True,
            "model": "gemini",
            "platform": "cli",
            "sender_id": "user"
        }
    
    elif hook_name == "mv_post_llm_call":
        return {
            "hook_event_name": "post_llm_call",
            "session_id": "test",
            "task_id": "task1",
            "turn_id": "turn1",
            "user_message": "Create a synthwave music video",
            "assistant_response": """```markdown
# Neon Dreams

**Genre**: Synthwave
**BPM**: 120
**Key**: A minor

## Song Structure
[Intro] - 5s
[Verse 1] - 10s
[Pre-Chorus] - 5s
[Chorus] - 10s
[Verse 2] - 10s
[Outro] - 5s
```""",
            "conversation_history": [],
            "model": "gemini",
            "platform": "cli"
        }
    
    elif hook_name == "mv_transform_llm_output":
        return {
            "hook_event_name": "transform_llm_output",
            "response_text": "Here are the FFmpeg commands:\n```bash\nffmpeg -y -i key_intro.png -vf \"zoompan=z=1.0:d=1\" -c:v libx264 seg_0.mp4\n```",
            "session_id": "test",
            "model": "gemini",
            "platform": "cli"
        }
    
    elif hook_name == "hf_lint":
        return {
            "hook_event_name": "post_tool_call",
            "tool_name": "write_file",
            "tool_input": {
                "path": "/teamspace/studios/this_studio/hermes-content-system/frames/test-hf.hyperframes.json",
                "content": "..."
            },
            "tool_result": {"status": "ok"},
            "session_id": "test",
            "cwd": "/tmp",
            "extra": {}
        }
    
    elif hook_name == "hf_render":
        return {
            "hook_event_name": "post_tool_call",
            "tool_name": "write_file",
            "tool_input": {
                "path": "/teamspace/studios/this_studio/hermes-content-system/frames/test-hf2.hyperframes.json",
                "content": "..."
            },
            "tool_result": {"status": "ok"},
            "session_id": "test",
            "cwd": "/tmp",
            "extra": {}
        }
    
    elif hook_name == "modal_pre_deploy":
        return {
            "hook_event_name": "pre_tool_call",
            "tool_name": "terminal",
            "tool_input": {"command": "modal deploy comfyui.py"},
            "session_id": "test",
            "cwd": "/tmp",
            "extra": {}
        }
    
    elif hook_name == "modal_deploy":
        return {
            "hook_event_name": "post_tool_call",
            "tool_name": "terminal",
            "tool_input": {"command": "modal deploy comfyui.py"},
            "tool_result": {"status": "skipped"},
            "session_id": "test",
            "cwd": "/tmp",
            "extra": {}
        }
    
    elif hook_name == "modal_post_deploy":
        return {
            "hook_event_name": "post_tool_call",
            "tool_name": "terminal",
            "tool_input": {"command": "echo test"},
            "tool_result": {"output": "test", "exit_code": 0},
            "session_id": "test",
            "cwd": "/tmp",
            "extra": {}
        }
    
    elif hook_name == "modal_state":
        return {
            "hook_event_name": "post_tool_call",
            "tool_name": "terminal",
            "tool_input": {"command": "modal deploy comfyui.py"},
            "tool_result": {"output": "Deploying...", "exit_code": 0},
            "session_id": "test",
            "cwd": "/tmp",
            "extra": {}
        }
    
    return {}


if __name__ == "__main__":
    main()