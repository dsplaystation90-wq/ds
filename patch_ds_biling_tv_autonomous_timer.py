#!/usr/bin/env python3
from pathlib import Path
import re,sys

root=Path(sys.argv[1]) if len(sys.argv)>1 else Path("project/DS_GAME_RENTAL_SYSTEM_V1")
remote=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
tv=root/"tvserver/src/main/java/id/dsgame/tvserver/TvServerService.kt"
r=remote.read_text(encoding="utf-8")
old='''        val path=if(current=="LOCKED")"/sleep" else "/clear"
        try{
            if(current!="LOCKED"){
                val wake=(URL("http://$host:$port/wake").openConnection() as HttpURLConnection).apply{connectTimeout=1500;readTimeout=1500}
                wake.responseCode;wake.disconnect()
            }
            val c=(URL("http://$host:$port$path").openConnection() as HttpURLConnection).apply{connectTimeout=1800;readTimeout=1800}
            c.responseCode;c.disconnect()
        }catch(_:Exception){}'''
new='''        val path=when(current){
            "LOCKED"->"/sleep"
            "RUNNING"->"/deadline?at="+prefs.getLong(timerKey(i,"end"),0L)
            "PAUSED"->"/pause"
            "LOS"->"/losactive"
            else->"/clear"
        }
        try{
            if(current=="RUNNING"||current=="PAUSED"||current=="LOS"){
                val wake=(URL("http://$host:$port/wake").openConnection() as HttpURLConnection).apply{connectTimeout=1500;readTimeout=1500}
                wake.responseCode;wake.disconnect()
            }
            val c=(URL("http://$host:$port$path").openConnection() as HttpURLConnection).apply{connectTimeout=1800;readTimeout=1800}
            c.responseCode;c.disconnect()
        }catch(_:Exception){}'''
if old not in r:
    raise SystemExit("Remote mirrorTimerToTv block not found; refusing partial patch")
r=r.replace(old,new,1)
remote.write_text(r,encoding="utf-8")

t=tv.read_text(encoding="utf-8")
if 'private val timerPrefs by lazy' not in t:
    t=t.replace('''    @Volatile private var endAt: Long = 0L''','''    private val timerPrefs by lazy { getSharedPreferences("ds_tv_timer", 0) }
    @Volatile private var endAt: Long = 0L''',1)
if 'timerPrefs.getLong("endAt"' not in t:
    t=t.replace('''        wm = getSystemService(WINDOW_SERVICE) as WindowManager
        startHttpServer()''','''        wm = getSystemService(WINDOW_SERVICE) as WindowManager
        endAt = timerPrefs.getLong("endAt", 0L)
        pausedRemaining = timerPrefs.getLong("pausedRemaining", 0L)
        black = timerPrefs.getBoolean("black", false)
        if (endAt > 0L && endAt <= System.currentTimeMillis()) { endAt = 0L; black = true; saveTimerState() }
        startHttpServer()''',1)
# Persist helper
if 'private fun saveTimerState()' not in t:
    t=t.replace('''    private fun startHttpServer() {''','''    private fun saveTimerState() {
        try { timerPrefs.edit().putLong("endAt", endAt).putLong("pausedRemaining", pausedRemaining).putBoolean("black", black).apply() } catch (_: Exception) {}
    }

    private fun startHttpServer() {''',1)
# Endpoint with absolute end timestamp, independent of HP connectivity.
if 'path.startsWith("/deadline?")' not in t:
    t=t.replace('''                                    path.startsWith("/start?") -> {''','''                                    path.startsWith("/deadline?") -> {
                                        val deadline = path.substringAfter("at=", "0").substringBefore("&").toLongOrNull() ?: 0L
                                        if (deadline > System.currentTimeMillis()) {
                                            endAt = deadline; pausedRemaining = 0L; lossMode = false; lossStart = 0L
                                            black = false; message = ""; saveTimerState()
                                        } else if (deadline > 0L) { endAt = 0L; black = true; saveTimerState() }
                                    }
                                    path.startsWith("/start?") -> {''',1)
# Save after all request command handling, before HTTP response.
if 'saveTimerState()\n                                val body = "OK"' not in t:
    t=t.replace('''                                val body = "OK"''','''                                saveTimerState()
                                val body = "OK"''',1)
# Process expiry before checking overlay permission, and preserve sleep/image overlays.
a=t.find("        val remaining = endAt - System.currentTimeMillis()")
if a < 0:
    a=t.find("        if (!android.provider.Settings.canDrawOverlays(this)) return")
if a >= 0:
    b=t.find("        val shouldShow =", a)
    if b >= 0:
        e=t.find("\n", b)
        t=t[:a] + """        val remaining = endAt - System.currentTimeMillis()
        if (endAt > 0L && remaining <= 0L) { endAt = 0L; pausedRemaining = 0L; black = true; saveTimerState() }
        if (!android.provider.Settings.canDrawOverlays(this)) return
""" + """        val shouldShow = sleepMode || imageBytes != null || black || message.isNotBlank()""" + t[e:]
# Never display rental countdown or LOS elapsed time on the TV.
a=t.find("        val text = ", t.find("private fun updateOverlay"))
b=t.find("        runOnMain {", a) if a >= 0 else -1
if a < 0 or b < 0:
    raise SystemExit("TV overlay text anchors not found; inspect renderer before changing")
t=t[:a] + '        val text = if (message.isNotBlank()) message else if (black) "WAKTU HABIS\\nSILAKAN HUBUNGI KASIR" else ""\n' + t[b:]
if "val shouldShow = sleepMode || imageBytes != null || black || message.isNotBlank()" not in t:
    raise SystemExit("Could not enforce timer-free TV overlay")
if 'val text = if (message.isNotBlank()) message else if (black)' not in t:
    raise SystemExit("Could not replace TV overlay text renderer")
if 'path.startsWith("/deadline?")' not in t or 'timerPrefs.getLong("endAt"' not in t:
    raise SystemExit("TV persistent deadline support missing")
tv.write_text(t,encoding="utf-8")
print("TV stores absolute rental deadline locally, restores after service restart, locks itself at expiry, and never renders rental/LOS countdown text.")

# Start the TV server again after a real Android TV reboot.
if "class BootReceiver : BroadcastReceiver()" not in t:
    imports = []
    for imp in ["import android.content.BroadcastReceiver", "import android.content.Context", "import android.content.Intent", "import android.os.Build"]:
        if imp not in t:
            imports.append(imp)
    if imports:
        pos=t.find("\n", t.find("package "))
        t=t[:pos+1] + "\n" + "\n".join(imports) + t[pos+1:]
    marker="class TvServerService : Service() {"
    receiver="""class BootReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent?) {
        if (intent?.action == Intent.ACTION_BOOT_COMPLETED) {
            val service = Intent(context, TvServerService::class.java)
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) context.startForegroundService(service)
            else context.startService(service)
        }
    }
}

"""
    if marker not in t:
        raise SystemExit("TvServerService class marker missing; cannot add boot receiver safely")
    t=t.replace(marker,receiver+marker,1)

manifest = root/"tvserver/src/main/AndroidManifest.xml"
m=manifest.read_text(encoding="utf-8")
if "android.permission.RECEIVE_BOOT_COMPLETED" not in m:
    m=m.replace("<application", '<uses-permission android:name="android.permission.RECEIVE_BOOT_COMPLETED" />\n\n    <application',1)
if "id.dsgame.tvserver.BootReceiver" not in m:
    app_end=m.find("</application>")
    if app_end < 0:
        raise SystemExit("AndroidManifest application closing tag missing")
    receiver_xml='''        <receiver
            android:name="id.dsgame.tvserver.BootReceiver"
            android:enabled="true"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.BOOT_COMPLETED" />
            </intent-filter>
        </receiver>
'''
    m=m[:app_end]+receiver_xml+m[app_end:]
manifest.write_text(m,encoding="utf-8")
if "class BootReceiver : BroadcastReceiver()" not in t or "android.intent.action.BOOT_COMPLETED" not in m:
    raise SystemExit("Boot receiver verification failed")
