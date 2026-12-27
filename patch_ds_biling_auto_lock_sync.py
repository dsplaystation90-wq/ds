#!/usr/bin/env python3
"""Harden automatic TV lock: durable settings sync, wake grace period, reconnect retry."""
from pathlib import Path
import sys
root = Path(sys.argv[1])
remote = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
tv = root / "tvserver/src/main/java/id/dsgame/tvserver/TvServerService.kt"

h = remote.read_text(encoding="utf-8")
old = """    private fun mirrorTimerToTv(i:Int){
        val host=ips().getOrElse(i){""};val port=ports().getOrElse(i){"8765"}
        if(host.isBlank())return
        if(prefs.getBoolean("tv_manual_sleep_"+i,false)){"""
new = """    private fun mirrorTimerToTv(i:Int){
        val host=ips().getOrElse(i){""};val port=ports().getOrElse(i){"8765"}
        if(host.isBlank())return
        // Re-send the owner's authoritative lock setting during every TV heartbeat.
        // The TV endpoint is idempotent, so repeated syncs do not restart its idle timer.
        try{
            val enabled=if(prefs.getBoolean("tv_idle_lock_enabled",true))"1" else "0"
            val sync=(URL("http://$host:$port/idlelock?enabled=$enabled").openConnection() as HttpURLConnection).apply{connectTimeout=1800;readTimeout=1800}
            val code=sync.responseCode;sync.disconnect()
            if(code !in 200..299)return
        }catch(_:Exception){return}
        if(prefs.getBoolean("tv_manual_sleep_"+i,false)){"""
if old in h:
    h = h.replace(old,new,1)
elif new not in h:
    raise SystemExit("STOP: mirrorTimerToTv insertion point missing")
old_msg = """                Toast.makeText(this,if(next)"Kunci TV otomatis diaktifkan untuk semua TV" else "Kunci TV otomatis dimatikan untuk semua TV",Toast.LENGTH_LONG).show()"""
new_msg = """                Toast.makeText(this,if(next)"Pengaturan kunci otomatis disimpan. TV online menerima sekarang; TV offline akan sinkron saat kembali terhubung." else "Kunci otomatis dimatikan. TV offline akan menerima pengaturan saat kembali terhubung.",Toast.LENGTH_LONG).show()"""
if old_msg in h:
    h = h.replace(old_msg,new_msg,1)
elif new_msg not in h:
    raise SystemExit("STOP: owner lock-setting confirmation not found")
remote.write_text(h,encoding="utf-8")

s = tv.read_text(encoding="utf-8")
old_wake = 'path == "/wake" || path == "/unlock" -> { black = false; sleepMode = false }'
new_wake = """path == "/wake" || path == "/unlock" -> {
                                        val now = System.currentTimeMillis()
                                        setupUntil = now + 10L * 60L * 1000L
                                        idleSince = now; autoLocked = false; sessionEnded = false
                                        black = false; sleepMode = false; message = ""
                                    }"""
if old_wake in s:
    s = s.replace(old_wake,new_wake)
elif new_wake not in s:
    raise SystemExit("STOP: TV wake handler not found")

old_dead = """                                            endAt = deadline; pausedRemaining = 0L; lossMode = false; lossStart = 0L
                                            black = false; message = ""; saveTimerState()"""
new_dead = """                                            endAt = deadline; pausedRemaining = 0L; lossMode = false; lossStart = 0L
                                            setupUntil = 0L; idleSince = 0L; autoLocked = false; sessionEnded = false
                                            black = false; message = ""; saveTimerStateDurable()"""
if old_dead in s:
    s = s.replace(old_dead,new_dead,1)
elif new_dead not in s:
    raise SystemExit("STOP: /deadline active-session handler not found")

old_lock = """                                    path.startsWith("/idlelock?") -> {
                                        idleLockEnabled = path.substringAfter("enabled=", "1").substringBefore("&") != "0"
                                        if (!idleLockEnabled && autoLocked) { autoLocked = false; black = false; message = "" }
                                        if (idleLockEnabled) idleSince = System.currentTimeMillis()
                                     }
                                    path == "/setup10" -> {
                                        val now = System.currentTimeMillis()
                                        setupUntil = now + 10L * 60L * 1000L
                                        idleSince = now; autoLocked = false
                                        black = false; message = ""
                                    }"""
new_lock = """                                    path.startsWith("/idlelock?") -> {
                                        val requested = path.substringAfter("enabled=", "1").substringBefore("&") != "0"
                                        if (requested != idleLockEnabled) {
                                            idleLockEnabled = requested
                                            val now = System.currentTimeMillis()
                                            if (idleLockEnabled) {
                                                idleSince = now; setupUntil = 0L; autoLocked = false
                                            } else {
                                                setupUntil = 0L
                                                if (autoLocked) { autoLocked = false; black = false; message = "" }
                                            }
                                        }
                                        saveTimerStateDurable()
                                     }
                                    path == "/setup10" -> {
                                        val now = System.currentTimeMillis()
                                        setupUntil = now + 10L * 60L * 1000L
                                        idleSince = now; autoLocked = false
                                        black = false; message = ""
                                        saveTimerStateDurable()
                                    }"""
if old_lock in s:
    s = s.replace(old_lock,new_lock,1)
elif new_lock not in s:
    raise SystemExit("STOP: idlelock/setup10 handlers not found")

old_status = '                                            ";remaining=" + remaining + ";paused=" + pausedRemaining + ";elapsed=" + elapsed'
new_status = '                                            ";remaining=" + remaining + ";paused=" + pausedRemaining + ";elapsed=" + elapsed +\n                                            ";idleLock=" + idleLockEnabled + ";autoLocked=" + autoLocked + ";setupUntil=" + setupUntil'
if old_status in s:
    s = s.replace(old_status,new_status,1)
elif new_status not in s:
    raise SystemExit("STOP: /status response insertion point missing")
tv.write_text(s,encoding="utf-8")
print("PASS: HP heartbeat resends authoritative lock setting; TV persists idempotently; wake grants 10-minute grace; real rental cancels grace; status exposes sync state.")
