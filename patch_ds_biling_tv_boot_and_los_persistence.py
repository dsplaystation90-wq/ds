#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("project/DS_GAME_RENTAL_SYSTEM_V1")
tv = root / "tvserver/src/main/java/id/dsgame/tvserver/TvServerService.kt"
manifest = root / "tvserver/src/main/AndroidManifest.xml"
boot = root / "tvserver/src/main/java/id/dsgame/tvserver/TvBootReceiver.kt"

s = tv.read_text(encoding="utf-8")

# Persist LOS mode and its original start timestamp. On TV reboot, elapsed LOS
# time is reconstructed from wall-clock time instead of being reset to zero.
old = '''        pausedRemaining = timerPrefs.getLong("pausedRemaining", 0L)
        black = timerPrefs.getBoolean("black", false)'''
new = '''        pausedRemaining = timerPrefs.getLong("pausedRemaining", 0L)
        lossMode = timerPrefs.getBoolean("lossMode", false)
        lossStart = timerPrefs.getLong("lossStart", 0L)
        if (lossMode && lossStart <= 0L) { lossMode = false }
        black = timerPrefs.getBoolean("black", false)'''
if old not in s:
    raise SystemExit("TV timer restore anchor missing")
s = s.replace(old, new, 1)

old = '''            .putBoolean("black", black).putBoolean("idleLockEnabled", idleLockEnabled)
            .putLong("idleSince", idleSince).putLong("setupUntil", setupUntil)
            .putBoolean("autoLocked", autoLocked).apply() } catch (_: Exception) {}'''
new = '''            .putBoolean("black", black).putBoolean("lossMode", lossMode)
            .putLong("lossStart", lossStart).putBoolean("idleLockEnabled", idleLockEnabled)
            .putLong("idleSince", idleSince).putLong("setupUntil", setupUntil)
            .putBoolean("autoLocked", autoLocked).apply() } catch (_: Exception) {}'''
if old not in s:
    raise SystemExit("TV timer persistence anchor missing")
s = s.replace(old, new, 1)

# Critical session changes use synchronous commit so a sudden power cut does
# not leave the last timer state only in SharedPreferences' async write queue.
if "private fun saveTimerStateDurable()" not in s:
    anchor = '''    private fun startHttpServer() {'''
    helper = '''    private fun saveTimerStateDurable() {
        try { timerPrefs.edit().putLong("endAt", endAt).putLong("pausedRemaining", pausedRemaining)
            .putBoolean("black", black).putBoolean("lossMode", lossMode).putLong("lossStart", lossStart)
            .putBoolean("idleLockEnabled", idleLockEnabled).putLong("idleSince", idleSince)
            .putLong("setupUntil", setupUntil).putBoolean("autoLocked", autoLocked).commit() } catch (_: Exception) {}
    }

'''
    if anchor not in s:
        raise SystemExit("TV server insertion anchor missing")
    s = s.replace(anchor, helper + anchor, 1)

# Force durable save before replying to any command that changes session state.
old = '''                                val body = responseBody
                                socket.getOutputStream().write'''
new = '''                                if (path.startsWith("/deadline?") || path.startsWith("/start?") ||
                                    path == "/pause" || path == "/resume" || path.startsWith("/loss") ||
                                    path == "/losactive" || path == "/stop" || path.startsWith("/add?") ||
                                    path.startsWith("/edit?")) saveTimerStateDurable()
                                val body = responseBody
                                socket.getOutputStream().write'''
if old not in s:
    raise SystemExit("TV HTTP response anchor missing")
s = s.replace(old, new, 1)

tv.write_text(s, encoding="utf-8")

# Reassert the boot receiver/permission in the final generated Android project.
boot.parent.mkdir(parents=True, exist_ok=True)
if not boot.exists():
    boot.write_text("""package id.dsgame.tvserver

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.os.Build

class TvBootReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent?) {
        if (intent?.action != Intent.ACTION_BOOT_COMPLETED &&
            intent?.action != Intent.ACTION_MY_PACKAGE_REPLACED) return
        val service = Intent(context, TvServerService::class.java)
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) context.startForegroundService(service)
            else context.startService(service)
        } catch (_: Exception) { }
    }
}
""", encoding="utf-8")

m = manifest.read_text(encoding="utf-8")
if "android.permission.RECEIVE_BOOT_COMPLETED" not in m:
    pos = m.find("<application")
    if pos < 0: raise SystemExit("Manifest application tag missing")
    m = m[:pos] + '    <uses-permission android:name="android.permission.RECEIVE_BOOT_COMPLETED" />\\n    ' + m[pos:]
if ".TvBootReceiver" not in m:
    pos = m.rfind("</application>")
    if pos < 0: raise SystemExit("Manifest application closing tag missing")
    m = m[:pos] + """        <receiver
            android:name=".TvBootReceiver"
            android:enabled="true"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.BOOT_COMPLETED" />
                <action android:name="android.intent.action.MY_PACKAGE_REPLACED" />
            </intent-filter>
        </receiver>
""" + m[pos:]
manifest.write_text(m, encoding="utf-8")

# Static verification: service restores LOS, persists it, and receiver is declared.
for token in ['getBoolean("lossMode"', 'getLong("lossStart"', 'putBoolean("lossMode"', 'putLong("lossStart"', 'saveTimerStateDurable()']:
    if token not in s: raise SystemExit("Missing persistence verification: " + token)
if "android.permission.RECEIVE_BOOT_COMPLETED" not in m or ".TvBootReceiver" not in m:
    raise SystemExit("Boot receiver manifest verification failed")
print("PASS: boot receiver declared; LOS start timestamp and mode persist across TV power loss; session commands commit state before HTTP response.")
