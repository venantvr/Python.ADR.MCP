"""The gate: exits with code 1 if two decisions contradict each other.

    .venv/bin/python check_ci.py
"""
import sys

from mcp_adr_ro import find_conflicts

conflicts = find_conflicts()
for c in conflicts:
    print(f"REJECTED  {c['problem']}\n          {c['url']}")
print(f"{len(conflicts)} conflict(s)")
sys.exit(1 if conflicts else 0)
