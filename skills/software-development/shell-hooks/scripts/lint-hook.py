#!/usr/bin/env python3
"""
Static analysis for shell hooks.
Usage: python3 lint-hook.py <hook_path>
"""

import ast
import sys
import json
from pathlib import Path


def lint_hook(hook_path: Path) -> list:
    """Return list of lint issues."""
    issues = []
    
    try:
        content = hook_path.read_text()
    except Exception as e:
        return [{"level": "error", "message": f"Cannot read file: {e}"}]
    
    # Check shebang
    if not content.startswith("#!"):
        issues.append({"level": "warning", "message": "Missing shebang line"})
    
    # Parse AST
    try:
        tree = ast.parse(content)
    except SyntaxError as e:
        issues.append({"level": "error", "message": f"Syntax error: {e}"})
        return issues
    
    # Check for main function
    has_main = False
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "main":
            has_main = True
            break
    
    if not has_main:
        issues.append({"level": "warning", "message": "No main() function found"})
    
    # Check for sys.stdin.read() usage
    if "sys.stdin.read()" not in content and "stdin.read()" not in content:
        issues.append({"level": "warning", "message": "Does not read from stdin (sys.stdin.read())"})
    
    # Check for print(json.dumps(...)) output
    has_json_output = "json.dumps" in content and "print(" in content
    if not has_json_output:
        issues.append({"level": "warning", "message": "Does not appear to output JSON via print(json.dumps(...))"})
    
    # Check for sys.stderr usage for logging
    has_stderr = "sys.stderr" in content or "stderr.write" in content
    if not has_stderr:
        issues.append({"level": "info", "message": "Consider using sys.stderr for logging"})
    
    # Check for json.loads(sys.stdin.read()) pattern
    has_stdin_read = "sys.stdin.read()" in content or "stdin.read()" in content
    has_json_loads = "json.loads(" in content
    if has_stdin_read and not has_json_loads:
        issues.append({"level": "warning", "message": "Reads stdin but doesn't parse JSON"})
    
    # Check for proper exception handling
    has_try_except = "try:" in content and "except" in content
    if not has_try_except:
        issues.append({"level": "info", "message": "Consider adding try/except for error handling"})
    
    # Check for json.dumps in main output
    if "return" in content and "json.dumps" not in content:
        issues.append({"level": "info", "message": "Return value should be JSON-serialized in __main__"})
    
    # Check for wire protocol parsing
    has_wire_parse = "tool_input" in content or "tool_result" in content
    if not has_wire_parse:
        issues.append({"level": "info", "message": "Does not parse wire protocol fields (tool_input, tool_result)"})
    
    return issues


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 lint-hook.py <hook_path>")
        sys.exit(1)
    
    hook_path = Path(sys.argv[1])
    if not hook_path.exists():
        print(f"Error: File not found: {hook_path}")
        sys.exit(1)
    
    print(f"Linting {hook_path}...")
    print("=" * 50)
    
    issues = lint_hook(hook_path)
    
    if not issues:
        print("✅ No issues found")
        return 0
    
    # Group by level
    by_level = {}
    for issue in issues:
        level = issue["level"]
        if level not in issues_by_level:
            issues_by_level[level] = []
        issues_by_level[level].append(issue["message"])
    
    for level in ["error", "warning", "info"]:
        if level in issues_by_level:
            print(f"\n{level.upper()}:")
            for msg in issues_by_level[level]:
                print(f"  - {msg}")
    
    # Return non-zero for errors
    if "error" in issues_by_level:
        return 1
    return 0


if __name__ == "__main__":
    issues_by_level = {}
    sys.exit(main())