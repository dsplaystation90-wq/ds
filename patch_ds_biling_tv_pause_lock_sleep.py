#!/usr/bin/env python3
from pathlib import Path
import sys

root=Path(sys.argv[1]) if len(sys.argv)>1 else Path("project/DS_GAME_RENTAL_SYSTEM_V1")
remote=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
tv=root/"tvserver/src/main/java/id/dsgame/tvserver/TvServerService.kt"
r=remote.read_text(encoding="utf-8")
t=tv.read_text(encoding="utf-8")

# Keep Pause, TV Lock and Sleep as three distinct TV commands.
old='''                "/lock","/black","/sleep"->"/sleep"
                "/unlock","/wake"->"/wake"'''
new='''                "/lock","/black"->"/lock"
                "/sleep"->"/sleep"
                "/unlock","/wake"->"/wake"'''
if old in r:
    r=r.replace(old,new,1)
elif '"/lock","/black"->"/lock"' not in r:
    raise SystemExit("HP command mapping not found; refusing to silently leave Lock and Sleep merged")

# Pause: preserve remaining time, blank the TV, and show PAUSE.
old='''                                    path == "/pause" -> { if (endAt > System.currentTimeMillis()) pausedRemaining = endAt - System.currentTimeMillis(); endAt = 0L; lossMode = false }'''
new='''                                    path == "/pause" -> { if (endAt > System.currentTimeMillis()) pausedRemaining = endAt - System.currentTimeMillis(); endAt = 0L; lossMode = false; black = true; message = "PAUSE"; sleepMode = false }'''
if old in t: t=t.replace(old,new,1)
elif 'message = "PAUSE"' not in t: raise SystemExit("TV pause route not found")

# Resume restores the timer and removes the pause screen.
old='''                                    path == "/resume" -> { if (pausedRemaining > 0L) { endAt = System.currentTimeMillis() + pausedRemaining; pausedRemaining = 0L; black = false } }'''
new='''                                    path == "/resume" -> { if (pausedRemaining > 0L) { endAt = System.currentTimeMillis() + pausedRemaining; pausedRemaining = 0L }; black = false; sleepMode = false; message = "" }'''
if old in t: t=t.replace(old,new,1)
elif 'path == "/resume"' not in t: raise SystemExit("TV resume route not found")

# Lock TV: blank screen with the requested help message.
old='''                                    path == "/black" || path == "/lock" -> { black = true; endAt = 0L }'''
new='''                                    path == "/black" || path == "/lock" -> { black = true; sleepMode = false; endAt = 0L; pausedRemaining = 0L; message = "TV DIHENTIKAN\\nHUBUNGI PETUGAS" }'''
if old in t: t=t.replace(old,new,1)
elif 'message = "TV DIHENTIKAN' not in t: raise SystemExit("TV lock route not found")

# Sleep: blank screen with a different message. Wake/unlock clears it.
old='''                                    path == "/wake" || path == "/unlock" -> { black = false }'''
new='''                                    path == "/sleep" -> { sleepMode = true; black = false; endAt = 0L; message = "TV DIMATIKAN" }
                                    path == "/wake" || path == "/unlock" -> { black = false; sleepMode = false; message = "" }'''
if old in t: t=t.replace(old,new,1)
elif 'path == "/sleep" ->' not in t: raise SystemExit("TV wake route not found")

# Restore a discreet bottom warning only during the final five minutes.
# Normal gameplay remains free of countdown overlays; Pause/Lock/Sleep messages take priority.
old='''        val shouldShow = sleepMode || imageBytes != null || black || message.isNotBlank()'''
new='''        val shouldShow = sleepMode || imageBytes != null || black || message.isNotBlank() || (endAt > 0L && remaining in 1L..(5L * 60L * 1000L))'''
if old in t: t=t.replace(old,new,1)
elif 'remaining in 1L..(5L * 60L * 1000L)' not in t:
    raise SystemExit("TV overlay visibility anchor not found")

old='''        val text = if (black) "WAKTU HABIS\\nSILAKAN HUBUNGI KASIR" else message'''
new='''        val text = when {
            black && message.isBlank() -> "WAKTU HABIS\\nSILAKAN HUBUNGI KASIR"
            message.isNotBlank() -> message
            endAt > 0L && remaining in 1L..(5L * 60L * 1000L) -> {
                val sec = (remaining / 1000L).coerceAtLeast(0L)
                "SISA WAKTU  %02d:%02d".format(sec / 60L, sec % 60L)
            }
            else -> ""
        }'''
if old in t: t=t.replace(old,1)
elif 'val text = if (message.isNotBlank()) message else if (black) "WAKTU HABIS\\nSILAKAN HUBUNGI KASIR" else ""' in t:
    t=t.replace('''        val text = if (message.isNotBlank()) message else if (black) "WAKTU HABIS\\nSILAKAN HUBUNGI KASIR" else ""''',new,1)
elif 'SISA WAKTU  %02d:%02d' not in t:
    raise SystemExit("TV overlay text anchor not found")

# Sleep must use the same full-screen black layout as Pause/Lock.
# The five-minute warning remains a narrow bottom strip during gameplay.
t=t.replace('setBackgroundColor(if (black) Color.BLACK else Color.argb(210, 30, 30, 30))',
            'setBackgroundColor(if (black || sleepMode) Color.BLACK else Color.argb(210, 30, 30, 30))',1)
t=t.replace('''                if (black) {
                    textSize = 34f''','''                if (black || sleepMode) {
                    textSize = 34f''',1)
if 'if (black || sleepMode) {' not in t:
    raise SystemExit("TV full-screen lock/sleep layout anchor not found")

remote.write_text(r,encoding="utf-8")
tv.write_text(t,encoding="utf-8")
print("Pause, Lock TV and Sleep now have separate blank-screen messages; Resume/Wake clears the messages.")
