#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("project/DS_GAME_RENTAL_SYSTEM_V1")
tv = root / "tvserver/src/main/java/id/dsgame/tvserver/TvServerService.kt"
manifest = root / "tvserver/src/main/AndroidManifest.xml"
boot = root / "tvserver/src/main/java/id/dsgame/tvserver/TvBootReceiver.kt"

s = tv.read_text(encoding="utf-8")
# If the socket ever fails (including after Wi-Fi/network stack restart), keep
# retrying instead of silently terminating the only listener thread.
start = s.find("    private fun startHttpServer() {")
end = s.find("\n    private fun updateOverlay()", start)
if start < 0 or end < 0:
    raise SystemExit("TV HTTP server function boundaries not found")
part = s[start:end]
if "while (!Thread.currentThread().isInterrupted)" not in part:
    old = """        thread {
            try {
                ServerSocket(8765).use { server ->"""
    new = """        thread(name = "DSBiling-TV-HTTP") {
            while (!Thread.currentThread().isInterrupted) {
                try {
                    ServerSocket(8765).use { server ->"""
    if old not in part:
        raise SystemExit("HTTP listener opening anchor not found")
    part = part.replace(old, new, 1)
    old_end = """                }
            } catch (_: Exception) { }
        }
    }"""
    new_end = """                    }
                } catch (_: Exception) {
                    try { Thread.sleep(3000) } catch (_: InterruptedException) { break }
                }
            }
        }
    }"""
    if old_end not in part:
        raise SystemExit("HTTP listener closing anchor not found")
    part = part.replace(old_end, new_end, 1)
    s = s[:start] + part + s[end:]
    tv.write_text(s, encoding="utf-8")

# Start the TV server after Android finishes booting, even if nobody opens
# the DS BILING TV launcher manually.
boot.parent.mkdir(parents=True, exist_ok=True)
boot.write_text("""package id.dsgame.tvserver

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.os.Build

class TvBootReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent?) {
        val action = intent?.action
        if (action != Intent.ACTION_BOOT_COMPLETED &&
            action != Intent.ACTION_MY_PACKAGE_REPLACED) return
        val service = Intent(context, TvServerService::class.java)
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) context.startForegroundService(service)
            else context.startService(service)
        } catch (_: Exception) { }
    }
}
""", encoding="utf-8")

m = manifest.read_text(encoding="utf-8")
perm = '    <uses-permission android:name="android.permission.RECEIVE_BOOT_COMPLETED" />'
if "android.permission.RECEIVE_BOOT_COMPLETED" not in m:
    pos = m.find("<application")
    if pos < 0: raise SystemExit("Manifest application tag not found")
    m = m[:pos] + perm + "\\n    " + m[pos:]
receiver = """        <receiver
            android:name=".TvBootReceiver"
            android:enabled="true"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.BOOT_COMPLETED" />
                <action android:name="android.intent.action.MY_PACKAGE_REPLACED" />
            </intent-filter>
        </receiver>
"""
if ".TvBootReceiver" not in m:
    pos = m.rfind("</application>")
    if pos < 0: raise SystemExit("Manifest application closing tag not found")
    m = m[:pos] + receiver + m[pos:]
manifest.write_text(m, encoding="utf-8")
print("TV APK now restarts its local server after device boot/app replacement and retries the HTTP listener if it stops.")
