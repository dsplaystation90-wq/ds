#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("project/DS_GAME_RENTAL_SYSTEM_V1")
p = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text(encoding="utf-8")

def replace_once(old, new, label):
    global s
    n = s.count(old)
    if n != 1:
        raise SystemExit(f"{label}: expected exactly one source anchor, found {n}; refusing unsafe patch")
    s = s.replace(old, new, 1)

# One shared rule: any positive entered duration rounds UP to a 30-minute block.
helper = '''
    private fun relayRoundedMinutes(entered:Int):Int = if(entered<=0) 0 else ((entered+29)/30)*30
    private fun relayHourlyRate(id:Int):Int {
        val unit=relayUnitFor(id)
        if(unit!=null) return if(unit.psType.equals("PS3",true)) unit.hourlyPS3 else unit.hourlyPS4
        return prefs.getInt("relay_hourly_rate",0)
    }
'''
if "private fun relayRoundedMinutes(" not in s:
    marker = "    private fun relayStart(id:Int){"
    if s.count(marker) != 1:
        raise SystemExit("relayStart insertion point missing or ambiguous")
    s = s.replace(marker, helper + marker, 1)

start = s.find("    private fun relayStart(id:Int){")
end = s.find("    private fun relayAddTime(id:Int,remaining:Int){", start)
if start < 0 or end < 0:
    raise SystemExit("Could not locate relayStart/relayAddTime boundaries")
new_start = r'''    private fun relayStart(id:Int){
        AlertDialog.Builder(this).setTitle("MULAI TV "+id).setItems(arrayOf("PAKET DURASI","ATUR MANUAL","LOS • STOP MANUAL")){_,mode->
            if(mode==0){
                val rate=relayHourlyRate(id)
                if(rate<=0){Toast.makeText(this,"Owner belum mengatur harga per jam untuk unit PS ini",Toast.LENGTH_LONG).show();return@setItems}
                AlertDialog.Builder(this).setTitle("Pilih durasi").setItems(arrayOf("1 Jam","2 Jam","3 Jam","4 Jam","5 Jam")){_,n->
                    val minutes=(n+1)*60
                    relayCommand("/api/timer/start",org.json.JSONObject().put("relay",id).put("seconds",minutes*60)){
                        prefs.edit().putLong(relayKey(id,"start"),System.currentTimeMillis()).putString(relayKey(id,"mode"),"DURASI").putInt(relayKey(id,"rate"),rate).putInt(relayKey(id,"fixed"),rate*minutes/60).putInt(relayKey(id,"planned_minutes"),minutes).apply()
                        relayLoadStatus()
                    }
                }.show()
            } else if(mode==1){
                relayManualStart(id)
            } else {
                val unit=relayUnitFor(id)
                val rate=if(unit!=null){if(unit.psType.equals("PS3",true))unit.losPS3 else unit.losPS4}else prefs.getInt("relay_los_rate",0)
                if(rate<=0){Toast.makeText(this,"Owner belum mengatur harga LOS per menit untuk unit PS ini",Toast.LENGTH_LONG).show();return@setItems}
                relayCommand("/api/relay/control",org.json.JSONObject().put("relay",id).put("action","on")){
                    prefs.edit().putLong(relayKey(id,"start"),System.currentTimeMillis()).putString(relayKey(id,"mode"),"LOS").putInt(relayKey(id,"rate"),rate).putInt(relayKey(id,"fixed"),0).remove(relayKey(id,"planned_minutes")).apply()
                    relayLoadStatus()
                }
            }
        }.setNegativeButton("BATAL",null).show()
    }
    private fun relayManualStart(id:Int){
        val hours=field("Lama rental • JAM","0",true)
        val minutes=field("Lama rental • MENIT","30",true)
        val box=dialogColumn()
        box.addView(label("Masukkan durasi manual. Tagihan dibulatkan ke atas per 30 menit: 1–30 = 30 menit, 31–60 = 60 menit.",12f,muted))
        box.addView(hours);box.addView(minutes)
        AlertDialog.Builder(this).setTitle("ATUR MANUAL • TV "+id).setView(box).setPositiveButton("MULAI RENTAL",null).setNegativeButton("BATAL",null).show().apply{
            getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener{
                val h=hours.text.toString().toIntOrNull()?:-1
                val m=minutes.text.toString().toIntOrNull()?:-1
                if(h<0||m !in 0..59||(h==0&&m==0)){Toast.makeText(this@MainActivity,"Isi jam dan menit dengan benar",Toast.LENGTH_SHORT).show();return@setOnClickListener}
                val entered=h*60+m
                val billed=relayRoundedMinutes(entered)
                val rate=relayHourlyRate(id)
                if(rate<=0){Toast.makeText(this@MainActivity,"Harga per jam unit PS ini belum diatur",Toast.LENGTH_LONG).show();return@setOnClickListener}
                getButton(AlertDialog.BUTTON_POSITIVE).isEnabled=false
                relayCommand("/api/timer/start",org.json.JSONObject().put("relay",id).put("seconds",entered*60)){
                    prefs.edit().putLong(relayKey(id,"start"),System.currentTimeMillis()).putString(relayKey(id,"mode"),"DURASI").putInt(relayKey(id,"rate"),rate).putInt(relayKey(id,"fixed"),rate*billed/60).putInt(relayKey(id,"planned_minutes"),entered).apply()
                    Toast.makeText(this@MainActivity,"Timer berjalan "+entered+" menit. Tagihan dihitung "+billed+" menit.",Toast.LENGTH_LONG).show()
                    relayLoadStatus()
                }
            }
        }
    }
'''
s = s[:start] + new_start + s[end:]

start = s.find("    private fun relayAddTime(id:Int,remaining:Int){")
end = s.find("    private fun relayFnb(id:Int){", start)
if start < 0 or end < 0:
    raise SystemExit("Could not locate relayAddTime/relayFnb boundaries")
new_add = r'''    private fun relayAddTime(id:Int,remaining:Int){
        val h=field("Tambah waktu • JAM","0",true)
        val m=field("Tambah waktu • MENIT","30",true)
        val box=dialogColumn();box.addView(label("Tambahan waktu dibulatkan ke atas per 30 menit: 1–30 = 30 menit, 31–60 = 60 menit.",12f,muted));box.addView(h);box.addView(m)
        AlertDialog.Builder(this).setTitle("ATUR WAKTU • TV "+id).setView(box).setPositiveButton("TAMBAH",null).setNegativeButton("BATAL",null).show().apply{
            getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener{
                val hours=h.text.toString().toIntOrNull()?:-1
                val mins=m.text.toString().toIntOrNull()?:-1
                if(hours<0||mins !in 0..59||(hours==0&&mins==0)){Toast.makeText(this@MainActivity,"Isi jam dan menit tambahan dengan benar",Toast.LENGTH_SHORT).show();return@setOnClickListener}
                if(prefs.getString(relayKey(id,"mode"),"")!="DURASI"){Toast.makeText(this@MainActivity,"Atur waktu hanya untuk paket durasi. LOS dihentikan manual.",Toast.LENGTH_LONG).show();return@setOnClickListener}
                val entered=hours*60+mins
                val billed=relayRoundedMinutes(entered)
                val rate=prefs.getInt(relayKey(id,"rate"),relayHourlyRate(id))
                if(rate<=0){Toast.makeText(this@MainActivity,"Harga per jam unit PS ini belum diatur",Toast.LENGTH_LONG).show();return@setOnClickListener}
                getButton(AlertDialog.BUTTON_POSITIVE).isEnabled=false
                relayCommand("/api/timer/start",org.json.JSONObject().put("relay",id).put("seconds",remaining+entered*60)){
                    val extraAmount=rate*billed/60
                    val fixed=prefs.getInt(relayKey(id,"fixed"),0)+extraAmount
                    val planned=prefs.getInt(relayKey(id,"planned_minutes"),0)+billed
                    prefs.edit().putInt(relayKey(id,"fixed"),fixed).putInt(relayKey(id,"planned_minutes"),prefs.getInt(relayKey(id,"planned_minutes"),0)+entered).apply()
                    Toast.makeText(this@MainActivity,"Timer bertambah "+entered+" menit • tagihan dihitung "+billed+" menit (Rp"+rupiah(extraAmount)+")",Toast.LENGTH_LONG).show()
                    relayLoadStatus()
                }
            }
        }
    }
'''
s = s[:start] + new_add + s[end:]

# Add a clearly visible standalone manual-duration action to every relay card.
anchor = '''            val r2=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL};r2.addView(btn("TAGIHAN",panel){relayBill(id)},LinearLayout.LayoutParams(0,-2,1f));r2.addView(btn("STOP",red){relayStop(id)},LinearLayout.LayoutParams(0,-2,1f));r2.addView(btn("CETAK STRUK",panel){val raw=prefs.getString(relayKey(id,"last_receipt"),"")?:"";if(st>0)showReceiptEditor(relayReceipt(RelaySale(System.currentTimeMillis(),id,mode,st,System.currentTimeMillis(),relayMinutes(st),ps,user)))else if(raw.isNotBlank())showReceiptEditor(raw)else Toast.makeText(this@MainActivity,"Belum ada struk",Toast.LENGTH_SHORT).show()},LinearLayout.LayoutParams(0,-2,1f));c.addView(r2);content.addView(c);gap(content,8)'''
replacement = '''            val r2=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL};r2.addView(btn("TAGIHAN",panel){relayBill(id)},LinearLayout.LayoutParams(0,-2,1f));r2.addView(btn("STOP",red){relayStop(id)},LinearLayout.LayoutParams(0,-2,1f));r2.addView(btn("CETAK STRUK",panel){val raw=prefs.getString(relayKey(id,"last_receipt"),"")?:"";if(st>0)showReceiptEditor(relayReceipt(RelaySale(System.currentTimeMillis(),id,mode,st,System.currentTimeMillis(),relayMinutes(st),ps,user)))else if(raw.isNotBlank())showReceiptEditor(raw)else Toast.makeText(this@MainActivity,"Belum ada struk",Toast.LENGTH_SHORT).show()},LinearLayout.LayoutParams(0,-2,1f));c.addView(r2)
            c.addView(btn("ATUR MANUAL • MULAI DENGAN DURASI SENDIRI",purple){if(st>0||active)Toast.makeText(this@MainActivity,"Sesi sudah aktif",Toast.LENGTH_SHORT).show()else relayManualStart(id)})
            content.addView(c);gap(content,8)'''
replace_once(anchor, replacement, "add visible manual-duration button to each relay card")

p.write_text(s, encoding="utf-8")
print("PASS: Biling TV Reguler manual start button and 30-minute duration billing patched")
