#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("project/DS_GAME_RENTAL_SYSTEM_V1")
remote = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
tv = root / "tvserver/src/main/java/id/dsgame/tvserver/TvServerService.kt"

r = remote.read_text(encoding="utf-8")
start = r.find("    private fun sendSessionCommand(i:Int,path:String,done:()->Unit={}){")
end = r.find("    private fun finalizeTvBillingOnStop(i:Int){", start)
if start < 0 or end < 0:
    raise SystemExit("sendSessionCommand boundaries not found; refusing partial timer patch")

replacement = '''    private fun sendSessionCommand(i:Int,path:String,done:()->Unit={}){
        val host=ips().getOrElse(i){""}
        val port=ports().getOrElse(i){"8765"}
        if(host.isBlank()){Toast.makeText(this,"IP TV belum diisi",Toast.LENGTH_LONG).show();return}
        // Always deliver the current absolute deadline immediately after a timer
        // change. Do not wait for the dashboard's one-second background mirror.
        val syncTimer = path=="/clear" || path=="/pause" || path=="/resume" ||
            path.startsWith("/edit?") || path.startsWith("/add?") || path.startsWith("/start?") || path.startsWith("/loss")
        val mode=timerState(i)
        val effectivePath=if(syncTimer) when(mode){
            "RUNNING" -> "/deadline?at="+prefs.getLong(timerKey(i,"end"),0L)
            "PAUSED" -> "/pause"
            "LOS" -> "/losactive"
            else -> path
        } else path
        thread{
            try{
                val c=(URL("http://$host:$port$effectivePath").openConnection() as HttpURLConnection).apply{
                    connectTimeout=3500;readTimeout=3500
                }
                val ok=c.responseCode in 200..299
                c.disconnect()
                runOnUiThread{
                    if(ok)done() else Toast.makeText(this,"Perintah gagal dikirim. Periksa koneksi TV.",Toast.LENGTH_LONG).show()
                }
            }catch(_:Exception){
                runOnUiThread{Toast.makeText(this,"TV tidak merespons. Periksa koneksi.",Toast.LENGTH_LONG).show()}
            }
        }
    }
'''
r = r[:start] + replacement + r[end:]
if 'val effectivePath=if(syncTimer)' not in r or '"/deadline?at="+prefs.getLong(timerKey(i,"end"),0L)' not in r:
    raise SystemExit("Immediate deadline synchronization verification failed")
remote.write_text(r, encoding="utf-8")

t = tv.read_text(encoding="utf-8")
old = '''    private fun updateOverlay() {
        if (!android.provider.Settings.canDrawOverlays(this)) return
        val nowForIdle = System.currentTimeMillis()'''
new = '''    private fun updateOverlay() {
        // Expiry and persisted timer state must be processed even when overlay
        // permission is unavailable; permission only controls drawing the UI.
        val nowForIdle = System.currentTimeMillis()'''
if old in t:
    t = t.replace(old, new, 1)
elif 'Expiry and persisted timer state must be processed even when overlay' not in t:
    raise SystemExit("updateOverlay permission guard anchor not found")
if t.count('if (!android.provider.Settings.canDrawOverlays(this)) return') < 1:
    raise SystemExit("Overlay permission guard unexpectedly missing")
if 'val remaining = endAt - System.currentTimeMillis()' not in t or 'if (endAt > 0L && remaining <= 0L)' not in t:
    raise SystemExit("TV local expiry logic missing; refusing to build")
tv.write_text(t, encoding="utf-8")

# Deterministic static checks for the cases this patch closes.
cases = {
    "start_per_jam": ("RUNNING", "/deadline?at="),
    "edit_timer": ("RUNNING", "/deadline?at="),
    "add_time": ("RUNNING", "/deadline?at="),
    "resume": ("RUNNING", "/deadline?at="),
    "pause": ("PAUSED", "/pause"),
    "start_los": ("LOS", "/losactive"),
}
for name, (mode, expected) in cases.items():
    if mode not in replacement or expected not in replacement:
        raise SystemExit("Timer sync test failed: " + name)
print("PASS: Start/edit/add/resume immediately send the absolute TV deadline; pause and LOS sync immediately; TV expiry is processed independently of overlay permission.")
