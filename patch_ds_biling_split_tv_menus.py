#!/usr/bin/env python3
from pathlib import Path
import re, sys

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("project/DS_GAME_RENTAL_SYSTEM_V1")
remote = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
r = remote.read_text(encoding="utf-8")

def replace_function(src, name, replacement):
    marker = "    private fun " + name + "("
    start = src.find(marker)
    if start < 0:
        raise SystemExit("Function not found: " + name)
    nxt = src.find("\n    private fun ", start + len(marker))
    if nxt < 0:
        raise SystemExit("Function end not found: " + name)
    return src[:start] + replacement.rstrip() + "\n" + src[nxt+1:]

# ATUR WAKTU and PENGATURAN TV must open separate menus.
old = 'addAction("◷ ATUR WAKTU",blue){tvControl(i)}'
if old in r:
    r = r.replace(old, 'addAction("◷ ATUR WAKTU",blue){timerControl(i)}', 1)
elif 'addAction("◷ ATUR WAKTU",blue){timerControl(i)}' not in r:
    raise SystemExit("Dashboard ATUR WAKTU button not found")

timer_menu = r"""    private fun timerControl(i:Int){
        val box=dialogColumn()
        val rows=assignedUnits(i).ifEmpty{psUnits()}
        val tvName=names().getOrElse(i){"TV "+(i+1)}
        val room=when(prefs.getString("room_type_"+i,"Reguler")){"VIP"->1;"VVIP AC"->2;"VVIP Non-AC"->3;else->0}
        box.addView(label("STATUS TIMER",14f,cyan,true))
        box.addView(label(timerDisplay(i),18f,white,true))
        if(rows.isNotEmpty()){
            val labels=rows.map{it.name}
            val unitSpinner=Spinner(this).apply{
                adapter=ArrayAdapter(this@MainActivity,android.R.layout.simple_spinner_item,labels).also{it.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item)}
            }
            box.addView(label("UNIT PS UNTUK KOREKSI / TAMBAH WAKTU",12f,muted))
            box.addView(unitSpinner)
            val hours=field("Jumlah jam","1",true)
            val minutes=field("Tambahan menit","0",true)
            box.addView(hours);box.addView(minutes)
            box.addView(btn("✎ EDIT / KOREKSI TIMER",blue){
                val duration=(hours.text.toString().toIntOrNull()?:0)*60+(minutes.text.toString().toIntOrNull()?:0)
                val unit=rows.getOrNull(unitSpinner.selectedItemPosition)
                if(duration<=0||unit==null)Toast.makeText(this,"Pilih unit PS dan masukkan durasi yang benar",Toast.LENGTH_SHORT).show()
                else if(payCorrectLatestPsSession(tvName,duration,unit)){
                    updateLocalTimer(i,"/edit?minutes=$duration")
                    sendSessionCommand(i,"/edit?minutes=$duration"){Toast.makeText(this,"Timer dan tagihan PS berhasil dikoreksi",Toast.LENGTH_LONG).show()}
                    render()
                }else Toast.makeText(this,"Tidak ditemukan transaksi rental aktif yang bisa dikoreksi",Toast.LENGTH_LONG).show()
            })
            fun addTime(duration:Int){
                val unit=rows.getOrNull(unitSpinner.selectedItemPosition)?:return
                val price=dsHalfHourPrice(roomHourlyRate(unit,room),duration)
                recordPsSession(tvName,duration,unit,price,roomLabel(room)+" - Tambahan Waktu")
                updateLocalTimer(i,"/add?minutes=$duration")
                sendSessionCommand(i,"/add?minutes=$duration"){Toast.makeText(this,"Tambahan "+duration+" menit • Rp"+rupiah(price),Toast.LENGTH_LONG).show()}
                render()
            }
            box.addView(btn("+ TAMBAH 30 MENIT",blue){addTime(30)})
            box.addView(btn("+ TAMBAH 1 JAM",purple){addTime(60)})
            box.addView(btn("■ AKHIRI PAKET LOS",red){
                val unit=rows.getOrNull(unitSpinner.selectedItemPosition)
                if(unit==null)Toast.makeText(this,"Pilih unit PS dahulu",Toast.LENGTH_SHORT).show()
                else{
                    val key="los_started_"+i+"_"+unit.id
                    val began=prefs.getLong(key,0L)
                    if(began<=0L)Toast.makeText(this,"Paket LOS unit ini belum berjalan",Toast.LENGTH_SHORT).show()
                    else{
                        val elapsed=((System.currentTimeMillis()-began)/60000L).toInt().coerceAtLeast(1)
                        val los=roomLosRate(unit,room)
                        val price=elapsed*los
                        recordPsSession(tvName,elapsed,unit,price,roomLabel(room)+" - Paket LOS")
                        prefs.edit().remove(key).putString("bill_mode_"+tvName,"STOPPED").remove("bill_started_"+tvName).apply()
                        updateLocalTimer(i,"/stop")
                        sendSessionCommand(i,"/stop"){Toast.makeText(this,"LOS "+elapsed+" menit • Rp"+rupiah(price),Toast.LENGTH_LONG).show()}
                        render()
                    }
                }
            })
        }else{
            box.addView(label("Belum ada unit PS. Tambahkan unit di menu Kelola Unit PS.",12f,yellow,true))
        }
        AlertDialog.Builder(this).setTitle("ATUR WAKTU • "+tvName)
            .setView(ScrollView(this).apply{addView(box)})
            .setNegativeButton("TUTUP",null).show()
    }
"""

tv_menu = r"""    private fun tvControl(i:Int){
        val host=ips().getOrElse(i){""}
        val port=ports().getOrElse(i){"8765"}
        val tvName=names().getOrElse(i){"TV "+(i+1)}
        val box=dialogColumn()
        fun send(path:String, done:()->Unit={}){
            sendTvControlCommand(i,path,done)
        }
        val msg=field("Tulis pesan untuk ditampilkan di TV")
        box.addView(label("PESAN UNTUK TV",14f,cyan,true))
        box.addView(msg)
        box.addView(btn("KIRIM PESAN KE TV",blue){
            val value=msg.text.toString().trim()
            if(value.isBlank())Toast.makeText(this,"Isi pesan terlebih dahulu",Toast.LENGTH_SHORT).show()
            else send("/text?text="+URLEncoder.encode(value,"UTF-8")+"&seconds="+prefs.getInt("tv_message_duration_seconds",15)){
                Toast.makeText(this,"Pesan berhasil dikirim ke "+tvName,Toast.LENGTH_SHORT).show()
            }
        })
        box.addView(btn("PAUSE",blue){
            updateLocalTimer(i,"/pause")
            send("/pause"){Toast.makeText(this,"Sesi dijeda",Toast.LENGTH_SHORT).show()}
        })
        box.addView(btn("LANJUTKAN",green){
            updateLocalTimer(i,"/resume")
            send("/resume"){Toast.makeText(this,"Sesi dilanjutkan",Toast.LENGTH_SHORT).show()}
        })
        box.addView(btn("TAMPILKAN SISA WAKTU",blue){send("/showtime")})
        box.addView(btn("SEMBUNYIKAN SISA WAKTU",panel){send("/hidetime")})
        box.addView(btn("KUNCI TV",red){send("/lock")})
        box.addView(btn("BUKA KUNCI",green){send("/unlock")})
        box.addView(btn("HAPUS PESAN TV",panel){send("/clear")})
        box.addView(btn("SLEEP / LAYAR HITAM",panel){send("/sleep")})
        box.addView(btn("BANGUNKAN TV",green){send("/wake")})
        box.addView(btn("HAPUS GAMBAR TV",panel){send("/clearimage")})
        box.addView(btn("KIRIM GAMBAR KE TV",purple){
            pendingImageTvIndex=i
            val pick=Intent(Intent.ACTION_OPEN_DOCUMENT).apply{
                addCategory(Intent.CATEGORY_OPENABLE);type="image/*"
                addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION)
            }
            startActivityForResult(pick,581)
        })
        if(role=="Owner"){
            box.addView(btn("EDIT NAMA / IP / PORT TV",purple){tvSettings(i)})
            box.addView(btn("HAPUS TV",red){
                AlertDialog.Builder(this).setTitle("HAPUS "+tvName+"?")
                    .setMessage("TV ini akan dihapus dari daftar DS BILING.")
                    .setNegativeButton("BATAL",null)
                    .setPositiveButton("HAPUS"){_,_->
                        val a=names();val b=ips();val c=ports();val d=mins()
                        if(i<a.size)a.removeAt(i);if(i<b.size)b.removeAt(i);if(i<c.size)c.removeAt(i);if(i<d.size)d.removeAt(i)
                        saveTvs(a,b,c,d)
                        prefs.edit().remove("tv_manual_lock_"+i).remove("tv_manual_sleep_"+i).apply()
                        render()
                    }.show()
            })
        }
        AlertDialog.Builder(this).setTitle("PENGATURAN TV • "+tvName)
            .setView(ScrollView(this).apply{addView(box)})
            .setNegativeButton("TUTUP",null).show()
    }
"""

r = replace_function(r, "tvControl", tv_menu)
r = replace_function(r, "timerControl", timer_menu) if "    private fun timerControl(" in r else r
if "    private fun timerControl(" not in r:
    # Insert timerControl immediately before the newly replaced TV control menu.
    marker = "    private fun tvControl(i:Int){"
    if marker not in r: raise SystemExit("TV control insertion marker missing")
    r = r.replace(marker, timer_menu + "\n" + marker, 1)

# Manual lock/sleep is a TV display override; it must never alter the rental timer.
old_lock = '            path=="/lock"||path=="/black"->edit.putString(timerKey(i,"mode"),"LOCKED")\n            path=="/unlock"||path=="/wake"->edit.putString(timerKey(i,"mode"),"IDLE")'
if old_lock in r:
    r = r.replace(old_lock, '', 1)
elif 'path=="/lock"||path=="/black"->edit.putString(timerKey(i,"mode"),"LOCKED")' in r:
    raise SystemExit("Unexpected local timer lock mapping")

helper = r"""    private fun sendTvControlCommand(i:Int,path:String,done:()->Unit={}){
        val host=ips().getOrElse(i){""}
        val port=ports().getOrElse(i){"8765"}
        if(host.isBlank()){Toast.makeText(this,"IP TV belum diisi",Toast.LENGTH_LONG).show();return}
        when(path.substringBefore("?")){
            "/lock"->prefs.edit().putBoolean("tv_manual_lock_"+i,true).putBoolean("tv_manual_sleep_"+i,false).apply()
            "/sleep"->prefs.edit().putBoolean("tv_manual_sleep_"+i,true).putBoolean("tv_manual_lock_"+i,false).apply()
            "/wake","/unlock"->prefs.edit().putBoolean("tv_manual_sleep_"+i,false).putBoolean("tv_manual_lock_"+i,false).apply()
        }
        thread{
            try{
                val c=(URL("http://$host:$port$path").openConnection() as HttpURLConnection).apply{connectTimeout=4000;readTimeout=4000;requestMethod="GET"}
                val code=c.responseCode;c.disconnect()
                runOnUiThread{
                    if(code in 200..299){
                        done()
                        if(path=="/wake"||path=="/unlock")mirrorTimerToTv(i)
                    }else Toast.makeText(this,"TV membalas HTTP "+code,Toast.LENGTH_LONG).show()
                }
            }catch(e:Exception){
                runOnUiThread{Toast.makeText(this,"Gagal mengirim perintah ke TV: "+(e.localizedMessage?:"periksa jaringan"),Toast.LENGTH_LONG).show()}
            }
        }
    }

"""
if "private fun sendTvControlCommand(" not in r:
    marker="    private fun mirrorTimerToTv(i:Int){"
    if marker not in r: raise SystemExit("mirrorTimerToTv insertion point missing")
    r = r.replace(marker, helper + marker, 1)

# Keep manual screen overrides ahead of timer mirroring. This prevents the one-second
# dashboard sync from waking a TV that the operator intentionally put to sleep/lock.
marker = '        val mode=timerState(i)\\n'
override = """        if(prefs.getBoolean("tv_manual_sleep_"+i,false)){
            try{val c=(URL("http://$host:$port/sleep").openConnection() as HttpURLConnection).apply{connectTimeout=1500;readTimeout=1500};c.responseCode;c.disconnect()}catch(_:Exception){}
            return
        }
        if(prefs.getBoolean("tv_manual_lock_"+i,false)){
            try{val c=(URL("http://$host:$port/lock").openConnection() as HttpURLConnection).apply{connectTimeout=1500;readTimeout=1500};c.responseCode;c.disconnect()}catch(_:Exception){}
            return
        }
"""
mirror_start = r.find("    private fun mirrorTimerToTv(i:Int){")
mirror_end = r.find("\\n    private fun ", mirror_start + 10)
if mirror_start < 0: raise SystemExit("mirrorTimerToTv function not found")
if mirror_end < 0: mirror_end = len(r)
mirror = r[mirror_start:mirror_end]
if 'tv_manual_sleep_"+i' not in mirror:
    if marker not in mirror: raise SystemExit("Timer mirror insertion anchor missing")
    mirror = mirror.replace(marker, override + marker, 1)
    r = r[:mirror_start] + mirror + r[mirror_end:]

# The dashboard STOP RENTAL button already ends the session; synchronize the HP timer too.
needle = '            .setPositiveButton("STOP RENTAL"){_,_->\n                sendSessionCommand(i,"/endsession"){showTvBillDialog(i,true)}'
if needle in r:
    r = r.replace(needle, '            .setPositiveButton("STOP RENTAL"){_,_->\n                updateLocalTimer(i,"/stop")\n                prefs.edit().putBoolean("tv_manual_lock_"+i,false).putBoolean("tv_manual_sleep_"+i,false).apply()\n                sendSessionCommand(i,"/endsession"){showTvBillDialog(i,true)}', 1)
elif 'updateLocalTimer(i,"/stop")' not in r[r.find("private fun stopRental"):r.find("private fun resetTvSetup10")]:
    raise SystemExit("STOP RENTAL action anchor not found")

# Simplify TV identity editor: only name, IP address, and port. Unit assignment and
# offline toggles are intentionally omitted because those choices live on the TV card.
tv_settings = r"""    private fun tvSettings(i:Int){
        val tvNames=names();val tvIps=ips();val tvPorts=ports();val tvMins=mins()
        val nameField=field("Nama TV",tvNames.getOrElse(i){"TV "+(i+1)})
        val ipField=field("IP TV",tvIps.getOrElse(i){""})
        val portField=field("Port server",tvPorts.getOrElse(i){"8765"},true)
        val box=dialogColumn()
        box.addView(label("EDIT IDENTITAS TV",14f,cyan,true))
        box.addView(nameField);gap(box,8);box.addView(ipField);gap(box,8);box.addView(portField)
        AlertDialog.Builder(this).setTitle("EDIT TV • "+tvNames.getOrElse(i){"TV "+(i+1)})
            .setView(box)
            .setPositiveButton("SIMPAN"){_,_->
                val newName=nameField.text.toString().trim()
                val newIp=ipField.text.toString().trim()
                val newPort=portField.text.toString().trim()
                val portValue=newPort.toIntOrNull()
                if(newName.isBlank()){Toast.makeText(this,"Nama TV tidak boleh kosong",Toast.LENGTH_LONG).show();return@setPositiveButton}
                if(portValue==null||portValue !in 1..65535){Toast.makeText(this,"Port harus angka 1 sampai 65535",Toast.LENGTH_LONG).show();return@setPositiveButton}
                if(newIp.isNotBlank() && !newIp.matches(Regex("^(?:(?:25[0-5]|2[0-4][0-9]|1?[0-9]?[0-9])\\.){3}(?:25[0-5]|2[0-4][0-9]|1?[0-9]?[0-9])$"))){
                    Toast.makeText(this,"Format IP tidak valid. Contoh 192.168.1.114",Toast.LENGTH_LONG).show();return@setPositiveButton
                }
                val updatedNames=tvNames.toMutableList();val updatedIps=tvIps.toMutableList();val updatedPorts=tvPorts.toMutableList()
                while(updatedNames.size<=i)updatedNames.add("TV "+(updatedNames.size+1))
                while(updatedIps.size<=i)updatedIps.add("")
                while(updatedPorts.size<=i)updatedPorts.add("8765")
                updatedNames[i]=newName;updatedIps[i]=newIp;updatedPorts[i]=portValue.toString()
                saveTvs(updatedNames,updatedIps,updatedPorts,tvMins)
                Toast.makeText(this,"Nama TV, IP, dan Port berhasil diperbarui",Toast.LENGTH_SHORT).show()
                render()
            }.setNegativeButton("BATAL",null).show()
    }
"""
r = replace_function(r, "tvSettings", tv_settings)

remote.write_text(r, encoding="utf-8")
print("DS BILING TV menus separated; duplicate start controls removed from timer menu; TV identity editor reduced to name/IP/port; manual TV lock/sleep no longer changes rental timer.")
