#!/usr/bin/env python3
"""
Preserve the complete TV dashboard assembled by the earlier feature patches.
The previous version replaced the entire dashboard() function with a minimal
grid and silently discarded per-TV controls added by other patches.
Do not rewrite dashboard() here. Keep the source dashboard and all its actions.
"""
from pathlib import Path
import sys

p = Path(sys.argv[1]) / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text(encoding="utf-8")
if "private fun dashboard()" not in s:
    raise SystemExit("Dashboard function not found; refusing to alter TV cards.")
print("Dashboard preserved: existing per-TV controls and features remain intact.")
