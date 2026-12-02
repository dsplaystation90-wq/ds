#!/usr/bin/env python3
from pathlib import Path
import sys
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path("project/DS_GAME_RENTAL_SYSTEM_V1")
tv=root/"tvserver/src/main/java/id/dsgame/tvserver/TvServerService.kt"
remote=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
t=tv.read_text(encoding="utf-8")
# Expose timer state to the HP dashboard without showing the countdown overlay on TV.
needle='''                                when {
                                    path.startsWith("/start?") -> {'''
if 'var responseBody = "OK"' not in t:
 if needle not in t: raise SystemExit("TV HTTP route insertion point not found")
 t=t.replace(needle,'''                                var responseBody = "OK"
                                when {
                                    path == "/status" -> {
                                        val now = System.currentTimeMillis()
                                        val remaining = if (endAt > now) endAt - now else 0L
                                        val elapsed = if (lossMode && lossStart > 0L) now - lossStart else 0L
                                        responseBody = "mode=" + (if (black) "LOCKED" else if (lossMode) "LOS" else if (pausedRemaining > 0L) "PAUSED" else if (remaining > 0L) "RUNNING" else "IDLE") +
                                            ";remaining=" + remaining + ";paused=" + pausedRemaining + ";elapsed=" + elapsed
                                    }
                                    path.startsWith("/start?") -> {''',1)
 t=t.replace('''                                val body = "OK"
                                socket.getOutputStream().write("HTTP/1.1 200 OK\\r\\nContent-Type: text/plain\\r\\nContent-Length: ${body.length}\\r\\nConnection: close\\r\\n\\r\\n$body".toByteArray())''',
 '''                                val body = responseBody
                                socket.getOutputStream().write("HTTP/1.1 200 OK\\r\\nContent-Type: text/plain; charset=utf-8\\r\\nContent-Length: ${body.toByteArray().size}\\r\\nConnection: close\\r\\n\\r\\n$body".toByteArray())''',1)
else:
 print("Status endpoint already exists")
# Ensure only black screen and messages appear on TV; all timer overlays hidden.
import re
t,n=re.subn(r'val shouldShow = .*', 'val shouldShow = black || message.isNotBlank()', t, count=1)
if n!=1: raise SystemExit("TV overlay visibility line not found")
tv.write_text(t,encoding="utf-8")

r=remote.read_text(encoding="utf-8")
old='''            info.addView(label("--:--:--",22f,white,true))'''
new='''            val timerLabel=label("MENGHUBUNGKAN TIMER...",13f,white,true)
            info.addView(timerLabel)
            thread {
                while (timerLabel.isAttachedToWindow) {
                    try {
                        val conn=(URL("http://$ip:${ports().getOrElse(i){"8765"}}/status").openConnection() as HttpURLConnection).apply{connectTimeout=1800;readTimeout=1800}
                        val status=conn.inputStream.bufferedReader().use{it.readText()}
                        conn.disconnect()
                        val fields=status.split(";").mapNotNull{part->val k=part.substringBefore("=");val v=part.substringAfter("=", "");if(k.isNotBlank())k to v else null}.toMap()
                        val mode=fields["mode"] ?: "IDLE"
                        val remain=(fields["remaining"] ?: "0").toLongOrNull() ?: 0L
                        val paused=(fields["paused"] ?: "0").toLongOrNull() ?: 0L
                        val elapsed=(fields["elapsed"] ?: "0").toLongOrNull() ?: 0L
                        val shown=when(mode){
                            "RUNNING" -> {val sec=(remain/1000).coerceAtLeast(0); "SISA %02d:%02d:%02d".format(sec/3600,(sec/60)%60,sec%60)}
                            "PAUSED" -> {val sec=(paused/1000).coerceAtLeast(0); "DIJEDA %02d:%02d:%02d".format(sec/3600,(sec/60)%60,sec%60)}
                            "LOS" -> {val sec=(elapsed/1000).coerceAtLeast(0); "LOS %02d:%02d:%02d".format(sec/3600,(sec/60)%60,sec%60)}
                            "LOCKED" -> "WAKTU HABIS / TV TERKUNCI"
                            else -> "TIDAK ADA TIMER AKTIF"
                        }
                        runOnUiThread{if(timerLabel.isAttachedToWindow)timerLabel.text=shown}
                    }catch(_:Exception){runOnUiThread{if(timerLabel.isAttachedToWindow)timerLabel.text="TV TIDAK TERHUBUNG"}}
                    Thread.sleep(1000)
                }
            }'''
if old not in r: raise SystemExit("Dashboard timer placeholder not found")
r=r.replace(old,new,1)
remote.write_text(r,encoding="utf-8")
print("TV /status endpoint and live HP dashboard timer polling installed")
