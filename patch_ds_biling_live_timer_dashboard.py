#!/usr/bin/env python3
from pathlib import Path
import sys
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path("project/DS_GAME_RENTAL_SYSTEM_V1")
tv=root/"tvserver/src/main/java/id/dsgame/tvserver/TvServerService.kt"
remote=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
t=tv.read_text(encoding="utf-8")
# The existing image-transfer patch wraps route dispatch in an if/else-if chain.
if 'var responseBody = "OK"' not in t:
    post='''                                if (method == "POST" && path == "/image"'''
    if post in t:
        t=t.replace(post,'''                                var responseBody = "OK"
                                if (method == "POST" && path == "/image"''',1)
        route='''                                } else when {'''
        if route not in t: raise SystemExit("TV HTTP else/when dispatch not found")
        status='''                                } else when {
                                    path == "/status" -> {
                                        val now = System.currentTimeMillis()
                                        val remaining = if (endAt > now) endAt - now else 0L
                                        val elapsed = if (lossMode && lossStart > 0L) now - lossStart else 0L
                                        responseBody = "mode=" + (if (black) "LOCKED" else if (lossMode) "LOS" else if (pausedRemaining > 0L) "PAUSED" else if (remaining > 0L) "RUNNING" else "IDLE") +
                                            ";remaining=" + remaining + ";paused=" + pausedRemaining + ";elapsed=" + elapsed
                                    }'''
        t=t.replace(route,status,1)
    else:
        route='''                                when {'''
        if route not in t: raise SystemExit("TV HTTP route dispatch not found")
        status='''                                var responseBody = "OK"
                                when {
                                    path == "/status" -> {
                                        val now = System.currentTimeMillis()
                                        val remaining = if (endAt > now) endAt - now else 0L
                                        val elapsed = if (lossMode && lossStart > 0L) now - lossStart else 0L
                                        responseBody = "mode=" + (if (black) "LOCKED" else if (lossMode) "LOS" else if (pausedRemaining > 0L) "PAUSED" else if (remaining > 0L) "RUNNING" else "IDLE") +
                                            ";remaining=" + remaining + ";paused=" + pausedRemaining + ";elapsed=" + elapsed
                                    }'''
        t=t.replace(route,status,1)
    t=t.replace('''                                val body = "OK"''','''                                val body = responseBody''',1)
    if 'val body = responseBody' not in t: raise SystemExit("TV HTTP response body target not found")
# Hide all running timer overlays on TV, preserving black lock and messages.
import re
t,n=re.subn(r'val shouldShow = .*','val shouldShow = black || message.isNotBlank()',t,count=1)
if n!=1: raise SystemExit("TV overlay visibility condition not found")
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
if old in r:
 if 'val timerLabel=label("MENGHUBUNGKAN TIMER..."' not in r:r=r.replace(old,new,1)
elif 'val timerLabel=label("MENGHUBUNGKAN TIMER..."' not in r:
 raise SystemExit("Dashboard timer placeholder not found")
remote.write_text(r,encoding="utf-8")
print("Live timer status endpoint and HP dashboard polling installed")
