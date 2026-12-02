#!/usr/bin/env python3
from pathlib import Path
import re,sys
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path("project/DS_GAME_RENTAL_SYSTEM_V1")
remote=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
tv=root/"tvserver/src/main/java/id/dsgame/tvserver/TvServerService.kt"
r=remote.read_text(encoding="utf-8")
# HP is the single source of truth for timer state.
helpers=r'''
    private fun timerKey(i:Int,s:String)="ds_timer_"+i+"_"+s
    private fun timerState(i:Int):String=prefs.getString(timerKey(i,"mode"),"IDLE")?:"IDLE"
    private fun timerDisplay(i:Int):String{
        val now=System.currentTimeMillis()
        val mode=timerState(i)
        val value=when(mode){
            "RUNNING"->((prefs.getLong(timerKey(i,"end"),0L)-now)/1000L).coerceAtLeast(0L)
            "PAUSED"->(prefs.getLong(timerKey(i,"paused"),0L)/1000L).coerceAtLeast(0L)
            "LOS"->((now-prefs.getLong(timerKey(i,"start"),now))/1000L).coerceAtLeast(0L)
            else->0L
        }
        return when(mode){
            "RUNNING"->"SISA %02d:%02d:%02d".format(value/3600,(value/60)%60,value%60)
            "PAUSED"->"DIJEDA %02d:%02d:%02d".format(value/3600,(value/60)%60,value%60)
            "LOS"->"LOS %02d:%02d:%02d".format(value/3600,(value/60)%60,value%60)
            "LOCKED"->"WAKTU HABIS"
            else->"TIDAK ADA TIMER AKTIF"
        }
    }
    private fun updateLocalTimer(i:Int,path:String){
        val now=System.currentTimeMillis()
        val duration=Regex("minutes=(\\d+)").find(path)?.groupValues?.get(1)?.toLongOrNull()?:0L
        val edit=prefs.edit()
        when{
            path.startsWith("/start?")->{
                if(duration<=0L)return
                edit.putLong(timerKey(i,"end"),now+duration.coerceIn(1,1440)*60000L)
                    .putLong(timerKey(i,"paused"),0L).putString(timerKey(i,"mode"),"RUNNING")
            }
            path.startsWith("/loss")->edit.putLong(timerKey(i,"start"),now).putString(timerKey(i,"mode"),"LOS")
            path.startsWith("/edit?")->{
                if(duration<=0L)return
                edit.putLong(timerKey(i,"end"),now+duration.coerceIn(1,1440)*60000L)
                    .putLong(timerKey(i,"paused"),0L).putString(timerKey(i,"mode"),"RUNNING")
            }
            path=="/pause"->{
                val end=prefs.getLong(timerKey(i,"end"),0L)
                if(timerState(i)=="RUNNING"&&end>now)edit.putLong(timerKey(i,"paused"),end-now).putString(timerKey(i,"mode"),"PAUSED")
            }
            path=="/resume"->{
                val left=prefs.getLong(timerKey(i,"paused"),0L)
                if(timerState(i)=="PAUSED"&&left>0L)edit.putLong(timerKey(i,"end"),now+left).putLong(timerKey(i,"paused"),0L).putString(timerKey(i,"mode"),"RUNNING")
            }
            path.startsWith("/add?")->{
                val add=(duration.takeIf{it>0}?:30L)*60000L
                if(timerState(i)=="PAUSED")edit.putLong(timerKey(i,"paused"),prefs.getLong(timerKey(i,"paused"),0L)+add)
                else if(timerState(i)=="RUNNING")edit.putLong(timerKey(i,"end"),maxOf(now,prefs.getLong(timerKey(i,"end"),now))+add)
            }
            path=="/stop"->edit.putLong(timerKey(i,"end"),0L).putLong(timerKey(i,"paused"),0L).putString(timerKey(i,"mode"),"IDLE")
            path=="/lock"||path=="/black"->edit.putString(timerKey(i,"mode"),"LOCKED")
            path=="/unlock"||path=="/wake"->edit.putString(timerKey(i,"mode"),"IDLE")
        }
        edit.apply()
    }
    private fun mirrorTimerToTv(i:Int){
        val host=ips().getOrElse(i){""};val port=ports().getOrElse(i){"8765"}
        if(host.isBlank())return
        val mode=timerState(i)
        if(mode=="RUNNING"&&prefs.getLong(timerKey(i,"end"),0L)<=System.currentTimeMillis()){
            prefs.edit().putLong(timerKey(i,"end"),0L).putString(timerKey(i,"mode"),"LOCKED").apply()
        }
        val current=timerState(i)
        if(current=="IDLE")return
        val path=if(current=="LOCKED")"/lock" else "/text?text="+URLEncoder.encode(timerDisplay(i),"UTF-8")
        try{
            val c=(URL("http://$host:$port$path").openConnection() as HttpURLConnection).apply{connectTimeout=1200;readTimeout=1200}
            c.responseCode;c.disconnect()
        }catch(_:Exception){}
    }
'''
if "private fun timerKey(i:Int" not in r:
    marker="    private fun dashboard(){"
    if marker not in r: raise SystemExit("Dashboard insertion marker missing")
    r=r.replace(marker,helpers+"\n"+marker,1)

# Dashboard shows the HP-owned timer and mirrors it to the TV every second.
old='info.addView(label("--:--:--",22f,white,true))'
new='''val timerLabel=label(timerDisplay(i),16f,white,true)
            info.addView(timerLabel)
            thread {
                while(timerLabel.isAttachedToWindow){
                    val mode=timerState(i)
                    if(mode=="RUNNING"&&prefs.getLong(timerKey(i,"end"),0L)<=System.currentTimeMillis()){
                        prefs.edit().putLong(timerKey(i,"end"),0L).putString(timerKey(i,"mode"),"LOCKED").apply()
                    }
                    val shown=timerDisplay(i)
                    runOnUiThread{if(timerLabel.isAttachedToWindow)timerLabel.text=shown}
                    mirrorTimerToTv(i)
                    Thread.sleep(1000)
                }
            }'''
if old in r:r=r.replace(old,new,1)
elif 'val timerLabel=label("MENGHUBUNGKAN TIMER..."' in r:
    pattern=r'            val timerLabel=label\("MENGHUBUNGKAN TIMER\.\.\.",13f,white,true\).*?\n            \}'
    replacement='''            val timerLabel=label(timerDisplay(i),16f,white,true)
            info.addView(timerLabel)
            thread { while(timerLabel.isAttachedToWindow) {
                if(timerState(i)=="RUNNING" && prefs.getLong(timerKey(i,"end"),0L)<=System.currentTimeMillis()) prefs.edit().putLong(timerKey(i,"end"),0L).putString(timerKey(i,"mode"),"LOCKED").apply()
                val shown=timerDisplay(i); runOnUiThread{if(timerLabel.isAttachedToWindow)timerLabel.text=shown}; mirrorTimerToTv(i); Thread.sleep(1000)
            } }'''
    r,n=re.subn(pattern,lambda _:replacement,r,count=1,flags=re.S)
    if n!=1: raise SystemExit("Legacy dashboard TV polling block not found")
elif "val timerLabel=label(timerDisplay(i)" not in r:
    raise SystemExit("Dashboard timer placeholder not found")
# Replace the entire TV control dialog to avoid fragile nested-lambda matching.
start=r.find("private fun tvControl(i:Int){")
end=r.find("private fun foodPage(){",start)
if start<0 or end<0: raise SystemExit("TV control function boundaries not found")
tvcontrol=r'''    private fun tvControl(i:Int){
        val host=ips().getOrElse(i){""}
        val port=ports().getOrElse(i){"8765"}
        val box=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL}
        val min=field("Durasi manual (menit)","60",true)
        val msg=field("Tulis pesan yang ingin ditampilkan di TV")
        box.addView(label("PILIH DURASI CEPAT",13f,cyan,true))
        val presets=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
        (1..5).forEach{hour->presets.addView(btn("\${hour} Jam",if(hour==1)blue else purple){min.setText((hour*60).toString())},LinearLayout.LayoutParams(0,-2,1f).apply{setMargins(dp(2),0,dp(2),0)})}
        box.addView(presets)
        box.addView(label("Atau isi sendiri jumlah menit:",12f,muted));box.addView(min)
        box.addView(label("PESAN UNTUK TV",14f,cyan,true));box.addView(msg)
        fun send(path:String){
            val timerCommand=path.startsWith("/start?")||path.startsWith("/loss")||path.startsWith("/edit?")||path=="/pause"||path=="/resume"||path.startsWith("/add?")||path=="/stop"||path=="/lock"||path=="/unlock"||path=="/black"||path=="/wake"||path=="/showtime"||path=="/hidetime"
            if(timerCommand){
                updateLocalTimer(i,path)
                if(path=="/stop"||path=="/hidetime"){
                    if(host.isNotBlank())thread{try{val c=(URL("http://$host:$port/stop").openConnection() as HttpURLConnection).apply{connectTimeout=2500;readTimeout=2500};c.responseCode;c.disconnect()}catch(_:Exception){}}
                }else mirrorTimerToTv(i)
                Toast.makeText(this,"Timer HP diperbarui: "+timerDisplay(i),Toast.LENGTH_SHORT).show()
                return
            }
            if(host.isBlank()){Toast.makeText(this,"Isi IP TV dahulu",Toast.LENGTH_SHORT).show();return}
            thread{
                var error:String?=null
                try{
                    val c=(URL("http://$host:$port$path").openConnection() as HttpURLConnection).apply{connectTimeout=4000;readTimeout=4000}
                    val code=c.responseCode
                    if(code !in 200..299)error="TV membalas HTTP $code"
                    c.disconnect()
                }catch(e:Exception){error=e.localizedMessage?:"Periksa IP dan koneksi TV"}
                if(error!=null)runOnUiThread{Toast.makeText(this,"Gagal mengirim ke TV: $error",Toast.LENGTH_LONG).show()}
                else runOnUiThread{Toast.makeText(this,"Perintah berhasil dikirim ke TV",Toast.LENGTH_SHORT).show()}
            }
        }
        val actions=listOf(
            "▶ Mulai Timer" to {val duration=min.text.toString().toIntOrNull()?:0;if(duration>0){recordPsSession(names().getOrElse(i){"TV"},duration);send("/start?minutes=$duration")}else Toast.makeText(this,"Masukkan durasi yang benar",Toast.LENGTH_SHORT).show()},
            "✎ Edit / Koreksi Timer" to {val duration=min.text.toString().toIntOrNull()?:0;if(duration>0)send("/edit?minutes=$duration")else Toast.makeText(this,"Masukkan durasi yang benar",Toast.LENGTH_SHORT).show()},
            "Pause" to {send("/pause")},
            "Lanjutkan" to {send("/resume")},
            "Tambah 30 menit" to {send("/add?minutes=30")},
            "Stop sesi" to {send("/stop")},
            "Tampilkan sisa waktu" to {send("/showtime")},
            "Sembunyikan sisa waktu" to {send("/hidetime")},
            "Kunci TV" to {send("/lock")},
            "Buka kunci" to {send("/unlock")},
            "Kirim pesan" to {val value=msg.text.toString().trim();if(value.isBlank())Toast.makeText(this,"Isi pesan terlebih dahulu",Toast.LENGTH_SHORT).show()else send("/text?text="+URLEncoder.encode(value,"UTF-8"))}
        )
        actions.forEach{(caption,action)->box.addView(btn(caption,blue,action))}
        if(role=="Owner")box.addView(btn("Hapus TV",red){val a=names();val b=ips();val c=ports();val d=mins();a.removeAt(i);if(i<b.size)b.removeAt(i);if(i<c.size)c.removeAt(i);if(i<d.size)d.removeAt(i);saveTvs(a,b,c,d);render()})
        AlertDialog.Builder(this).setTitle(names().getOrElse(i){"TV"}).setView(ScrollView(this).apply{addView(box)}).setNegativeButton("Tutup",null).show()
    }

'''
r=r[:start]+tvcontrol+r[end:]



remote.write_text(r,encoding="utf-8")
print("HP authoritative timer, TV mirror, visible message field and actionable network feedback applied")

# TV's timer text is only a mirror received through /text; TV no longer calculates a separate timer.
t=tv.read_text(encoding="utf-8")
if 'val shouldShow = black || message.isNotBlank()' not in t:
    t=re.sub(r'val shouldShow = .*','val shouldShow = black || message.isNotBlank()',t,count=1)

# Restore missing clear-message and sleep routes in the TV server.
line='path.startsWith("/text?") -> message = java.net.URLDecoder.decode(path.substringAfter("text=", "").substringBefore("&"), "UTF-8")'
if line in t and 'path == "/clear" -> message = ""' not in t:
    t=t.replace(line, 'path == "/clear" -> message = ""\n                                    path == "/sleep" -> { black = true; endAt = 0L }\n                                    path.startsWith("/text?") -> { black = false; message = java.net.URLDecoder.decode(path.substringAfter("text=", "").substringBefore("&"), "UTF-8") }',1)

tv.write_text(t,encoding="utf-8")
