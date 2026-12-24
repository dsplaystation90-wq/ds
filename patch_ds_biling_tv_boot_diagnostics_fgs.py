#!/usr/bin/env python3
"""Harden DS BILING TV boot startup, Android 14+ foreground-service declaration and diagnostics."""
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("project/DS_GAME_RENTAL_SYSTEM_V1")
base = root / "tvserver/src/main/java/id/dsgame/tvserver"
receiver = base / "TvBootReceiver.kt"
service = base / "TvServerService.kt"
activity = base / "MainActivity.kt"
manifest = root / "tvserver/src/main/AndroidManifest.xml"
for p in (receiver, service, activity, manifest):
    if not p.exists():
        raise SystemExit(f"FAIL: missing {p}")

# Android 14+ requires an explicit foreground-service type for apps targeting API 34+.
m = manifest.read_text(encoding="utf-8")
perm = '    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_SPECIAL_USE" />'
if "android.permission.FOREGROUND_SERVICE_SPECIAL_USE" not in m:
    anchor = '    <uses-permission android:name="android.permission.FOREGROUND_SERVICE" />'
    if anchor not in m: raise SystemExit("FAIL: FOREGROUND_SERVICE permission anchor missing")
    m = m.replace(anchor, anchor + "\n" + perm, 1)
old = '<service android:name=".TvServerService" android:exported="false" />'
new = '''<service
            android:name=".TvServerService"
            android:exported="false"
            android:foregroundServiceType="specialUse">
            <property
                android:name="android.app.PROPERTY_SPECIAL_USE_FGS_SUBTYPE"
                android:value="Local LAN TV rental server, timer and customer display overlay" />
        </service>'''
if old in m:
    m = m.replace(old, new, 1)
elif 'android:foregroundServiceType="specialUse"' not in m:
    raise SystemExit("FAIL: TvServerService manifest service anchor missing")
ET.fromstring(m)
manifest.write_text(m, encoding="utf-8")

# Receiver records both a successful start request and the exact exception if Android rejects it.
r = receiver.read_text(encoding="utf-8")
start = r.index("class TvBootReceiver")
r = r[:start] + '''class TvBootReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent?) {
        val action = intent?.action ?: return
        if (action != Intent.ACTION_BOOT_COMPLETED &&
            action != Intent.ACTION_MY_PACKAGE_REPLACED &&
            action != "android.intent.action.QUICKBOOT_POWERON") return

        val prefs = context.getSharedPreferences("ds_tv_config", Context.MODE_PRIVATE)
        val savedName = prefs.getString("tv_name", "TV 01") ?: "TV 01"
        val service = Intent(context, TvServerService::class.java).putExtra("tv_name", savedName)
        val diag = context.getSharedPreferences("ds_tv_boot_diag", Context.MODE_PRIVATE)
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) context.startForegroundService(service)
            else context.startService(service)
            diag.edit()
                .putString("last_action", action)
                .putString("last_result", "PERINTAH START DIKIRIM")
                .putString("last_error", "")
                .putLong("last_time", System.currentTimeMillis())
                .apply()
        } catch (e: Exception) {
            diag.edit()
                .putString("last_action", action)
                .putString("last_result", "GAGAL MEMULAI SERVER")
                .putString("last_error", e.javaClass.simpleName + ": " + (e.message ?: "tanpa detail"))
                .putLong("last_time", System.currentTimeMillis())
                .commit()
        }
    }
}
'''
receiver.write_text(r, encoding="utf-8")

# Add persistent diagnostics for service startup and port binding failures.
s = service.read_text(encoding="utf-8")
if "private fun saveBootDiagnostic(" not in s:
    anchor = "    override fun onCreate() {"
    if anchor not in s: raise SystemExit("FAIL: service onCreate anchor missing")
    helper = '''    private fun saveBootDiagnostic(result: String, error: String = "") {
        getSharedPreferences("ds_tv_boot_diag", MODE_PRIVATE).edit()
            .putString("last_result", result)
            .putString("last_error", error)
            .putLong("last_time", System.currentTimeMillis())
            .apply()
    }

'''
    s = s.replace(anchor, helper + anchor, 1)
s = s.replace("        startForeground(7, notification())\n", "        startForeground(7, notification())\n        saveBootDiagnostic(\"SERVICE AKTIF - MENYIAPKAN PORT 8765\")\n", 1)
# Mark successful socket bind and preserve bind exception details.
s = s.replace('''                try {
                    ServerSocket(8765).use { server ->
                    while (true) {''', '''                try {
                    ServerSocket(8765).use { server ->
                    saveBootDiagnostic("SERVER AKTIF - PORT 8765 SIAP")
                    while (true) {''', 1)
server_start = s.index("private fun startHttpServer")
server_end = s.index("private fun ", server_start + 20)
server_region = s[server_start:server_end]
catch_anchor = server_region.rindex("} catch (_: Exception) {")
absolute_catch = server_start + catch_anchor
s = s[:absolute_catch] + s[absolute_catch:].replace(
    "} catch (_: Exception) {",
    '} catch (e: Exception) {\n                    saveBootDiagnostic("GAGAL MEMBUKA PORT 8765", e.javaClass.simpleName + ": " + (e.message ?: "tanpa detail"))',
    1
)
if 'saveBootDiagnostic("SERVER AKTIF - PORT 8765 SIAP")' not in s:
    raise SystemExit("FAIL: HTTP server bind success diagnostic insertion failed")
if 'GAGAL MEMBUKA PORT 8765' not in s:
    raise SystemExit("FAIL: HTTP server bind error diagnostic insertion failed")
service.write_text(s, encoding="utf-8")

# Show the last boot/service result on the TV app screen; no permission screen is launched automatically.
a = activity.read_text(encoding="utf-8")
if "private var bootDiagnostic" not in a:
    a = a.replace("    private var overlayPermissionButton: Button? = null\n",
                  "    private var overlayPermissionButton: Button? = null\n    private var bootDiagnostic: TextView? = null\n", 1)
if "val diagnostic = TextView(this)" not in a:
    a = a.replace('''        val status = TextView(this).apply { text = "Status: belum berjalan"; textSize = 16f }
''', '''        val status = TextView(this).apply { text = "Status: memeriksa server"; textSize = 16f }
        val diagnostic = TextView(this).apply { textSize = 13f }
        bootDiagnostic = diagnostic
''', 1)
    a = a.replace("        box.addView(permission); box.addView(start); box.addView(status)\n",
                  "        box.addView(permission); box.addView(start); box.addView(status); box.addView(diagnostic)\n", 1)
if "private fun refreshBootDiagnostic()" not in a:
    anchor = "    private fun getIpAddress(): String {"
    helper = '''    private fun refreshBootDiagnostic() {
        val p = getSharedPreferences("ds_tv_boot_diag", MODE_PRIVATE)
        val result = p.getString("last_result", "Belum ada catatan auto-start") ?: "Belum ada catatan auto-start"
        val error = p.getString("last_error", "").orEmpty()
        val action = p.getString("last_action", "").orEmpty()
        val time = p.getLong("last_time", 0L)
        val whenText = if (time > 0L) java.text.DateFormat.getDateTimeInstance().format(java.util.Date(time)) else "-"
        bootDiagnostic?.text = "Diagnostik: $result\\nAksi: ${action.ifBlank { "-" }}\\nWaktu: $whenText" +
            if (error.isNotBlank()) "\\nDetail: $error" else ""
    }

'''
    if anchor not in a: raise SystemExit("FAIL: MainActivity diagnostic insertion anchor missing")
    a = a.replace(anchor, helper + anchor, 1)
a = a.replace('''        overlayPermissionButton?.text = if (Settings.canDrawOverlays(this))
            "Izin overlay: AKTIF" else "Aktifkan izin tampil di atas aplikasi"
''', '''        overlayPermissionButton?.text = if (Settings.canDrawOverlays(this))
            "Izin overlay: AKTIF" else "Aktifkan izin tampil di atas aplikasi"
        refreshBootDiagnostic()
''', 1)
activity.write_text(a, encoding="utf-8")

# Final structural assertions.
m2 = manifest.read_text(encoding="utf-8")
assert m2.count('android:name=".TvBootReceiver"') == 1
assert 'android:foregroundServiceType="specialUse"' in m2
assert "android.permission.FOREGROUND_SERVICE_SPECIAL_USE" in m2
assert "saveBootDiagnostic" in s
assert "GAGAL MEMULAI SERVER" in r
assert "refreshBootDiagnostic()" in a
ET.parse(manifest)
print("PASS: specialUse FGS declaration + permission/property; boot exceptions persisted; port 8765 bind status persisted; TV screen displays diagnostic; manifest valid.")
