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
            "LOS"->"/clear"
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
    t=t.replace('''    @Volatile private var endAt: Long = 0L''','''    private val timerPrefs by lazy { getSharedPreferences("ds_tv_timer", Context.MODE_PRIVATE) }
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
# Timer expiry must be processed even if overlay permission is temporarily unavailable.
t=t.replace('''        if (!android.provider.Settings.canDrawOverlays(this)) return
        val remaining = endAt - System.currentTimeMillis()
        val lossElapsed = if (lossMode) (System.currentTimeMillis() - lossStart) else 0L
        if (endAt > 0 && remaining <= 0) { endAt = 0; black = true }
        val shouldShow = black || lossMode || (endAt > 0 && (showRemaining || remaining <= 5 * 60 * 1000L)) || message.isNotBlank()''','''        val remaining = endAt - System.currentTimeMillis()
        if (endAt > 0L && remaining <= 0L) { endAt = 0L; pausedRemaining = 0L; black = true; saveTimerState() }
        if (!android.provider.Settings.canDrawOverlays(this)) return
        val shouldShow = black || message.isNotBlank()''',1)
# Never display rental countdown or LOS elapsed time on the TV.
t=re.sub(r'''        val text = when \{
            black -> "WAKTU HABIS\\nSILAKAN HUBUNGI KASIR"
            message\.isNotBlank\(\) -> message
            lossMode -> \{.*?\}
            else -> \{
                val sec = \(remaining / 1000\)\.coerceAtLeast\(0\)
                "SISA WAKTU  %02d:%02d"\.format\(sec / 60, sec % 60\)
            \}
        \}''','''        val text = if (black) "WAKTU HABIS\\nSILAKAN HUBUNGI KASIR" else message''',t,count=1,flags=re.S)
if 'val shouldShow = black || message.isNotBlank()' not in t:
    raise SystemExit("Could not enforce timer-free TV overlay")
if 'val text = if (black) "WAKTU HABIS' not in t:
    raise SystemExit("Could not replace TV overlay text renderer")
if 'path.startsWith("/deadline?")' not in t or 'timerPrefs.getLong("endAt"' not in t:
    raise SystemExit("TV persistent deadline support missing")
tv.write_text(t,encoding="utf-8")
print("TV stores absolute rental deadline locally, restores after service restart, locks itself at expiry, and never renders rental/LOS countdown text.")
