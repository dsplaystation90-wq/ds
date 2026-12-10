#!/usr/bin/env python3
from pathlib import Path
import re, sys

root=Path(sys.argv[1]) if len(sys.argv)>1 else Path("project/DS_GAME_RENTAL_SYSTEM_V1")
tv=root/"tvserver/src/main/java/id/dsgame/tvserver/TvServerService.kt"
t=tv.read_text(encoding="utf-8")

if "@Volatile private var showRemaining" not in t:
    anchor="@Volatile private var message"
    if anchor not in t: raise SystemExit("TV state anchor for showRemaining missing")
    t=t.replace(anchor,"@Volatile private var showRemaining: Boolean = false\n    "+anchor,1)

if 'path == "/showtime" -> showRemaining = true' not in t:
    route=re.search(r'(?m)^(\s*)path == "/clear" ->',t)
    if not route:
        route=re.search(r'(?m)^(\s*)path\.startsWith\("/text\?"\) ->',t)
    if not route: raise SystemExit("TV HTTP route insertion point for show/hide time not found")
    indent=route.group(1)
    routes=indent+'path == "/showtime" -> showRemaining = true\n'+indent+'path == "/hidetime" -> showRemaining = false\n'
    t=t[:route.start()]+routes+t[route.start():]

# Explicit Show/Hide commands control the timer overlay. The countdown remains
# hidden during normal gameplay unless the operator requests it.
t,n=re.subn(r'(?m)^\s*val shouldShow = .*$',
    '        val shouldShow = sleepMode || imageBytes != null || black || message.isNotBlank() || (showRemaining && endAt > 0L)',
    t,count=1)
if n!=1: raise SystemExit("TV overlay visibility expression not found")

new_text='''        val text = when {
            black && message.isBlank() -> "WAKTU HABIS\\\\nSILAKAN HUBUNGI KASIR"
            message.isNotBlank() -> message
            showRemaining && endAt > 0L -> {
                val sec = (remaining / 1000L).coerceAtLeast(0L)
                "SISA WAKTU  %02d:%02d:%02d".format(sec / 3600L, (sec / 60L) % 60L, sec % 60L)
            }
            else -> ""
        }'''
pattern=r'(?ms)^        val text = when \{\n.*?^        \}'
t,n=re.subn(pattern,new_text,t,count=1)
if n!=1:
    raise SystemExit("TV timer overlay text block not found; refusing incomplete Show/Hide implementation")

tv.write_text(t,encoding="utf-8")
print("Show Remaining Time and Hide Remaining Time now use separate TV server commands and only toggle the timer overlay.")
