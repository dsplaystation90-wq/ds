#!/usr/bin/env python3
from pathlib import Path
import sys

root=Path(sys.argv[1])
tv=root/"tvserver/src/main/java/id/dsgame/tvserver/TvServerService.kt"
t=tv.read_text(encoding="utf-8")

# Automatic final-five-minute warning is independent of the manual Show/Hide switch.
old='''        val shouldShow = sleepMode || imageBytes != null || black || message.isNotBlank() || (showRemaining && endAt > 0L)'''
new='''        val shouldShow = sleepMode || imageBytes != null || black || message.isNotBlank() ||
            (showRemaining && endAt > 0L) || (endAt > 0L && remaining in 1L..(5L * 60L * 1000L))'''
if old in t:
    t=t.replace(old,new,1)
elif '(endAt > 0L && remaining in 1L..(5L * 60L * 1000L))' not in t:
    raise SystemExit("TV overlay visibility anchor missing; refusing partial timer warning patch")

# Pause, Lock, Sleep and operator messages retain priority.
# Automatic warning appears even when the manual timer overlay is hidden.
anchor='''            showRemaining && endAt > 0L -> {'''
warning='''            endAt > 0L && remaining in 1L..(5L * 60L * 1000L) -> {
                val sec = (remaining / 1000L).coerceAtLeast(0L)
                "SISA WAKTU  %02d:%02d:%02d".format(sec / 3600L, (sec / 60L) % 60L, sec % 60L)
            }
'''
if 'endAt > 0L && remaining in 1L..(5L * 60L * 1000L) -> {' not in t:
    if anchor not in t: raise SystemExit("TV timer text branch anchor missing")
    t=t.replace(anchor,warning+anchor,1)

tv.write_text(t,encoding="utf-8")
print("Automatic five-minute TV countdown warning installed.")
