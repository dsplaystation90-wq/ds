#!/usr/bin/env python3
from pathlib import Path
import sys

root=Path(sys.argv[1])
p=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

# Independent VVIP AC / Non-AC tariffs are stored per PS unit. Existing VVIP
# prices are retained as migration defaults, so older saved settings keep working.
helpers = r'''
    private fun roomHourlyRate(unit:PsUnit,room:Int):Int = when(room){
        1 -> unit.hourlyVip
        2 -> prefs.getInt("ps_vvip_ac_hourly_"+unit.id,unit.hourlyVvip)
        3 -> prefs.getInt("ps_vvip_nonac_hourly_"+unit.id,unit.hourlyVvip)
        else -> unit.hourlyRegular
    }
    private fun roomLosRate(unit:PsUnit,room:Int):Int = when(room){
        1 -> unit.losVip
        2 -> prefs.getInt("ps_vvip_ac_los_"+unit.id,unit.losVvip)
        3 -> prefs.getInt("ps_vvip_nonac_los_"+unit.id,unit.losVvip)
        else -> unit.losRegular
    }
    private fun roomLabel(room:Int)=when(room){
        1 -> "VIP Room"
        2 -> "VVIP AC"
        3 -> "VVIP Non-AC"
        else -> "Reguler Room"
    }
'''
if "private fun roomHourlyRate(unit:PsUnit" not in s:
    marker="    private fun psUnitSettings(){"
    if marker not in s: raise SystemExit("VVIP helper insertion point missing")
    s=s.replace(marker,helpers+"\n"+marker,1)

old='''"VVIP: Rp"+rupiah(unit.hourlyVvip)+"/jam • LOS Rp"+rupiah(unit.losVvip)+"/menit"'''
new='''"VVIP AC: Rp"+rupiah(prefs.getInt("ps_vvip_ac_hourly_"+unit.id,unit.hourlyVvip))+"/jam • LOS Rp"+rupiah(prefs.getInt("ps_vvip_ac_los_"+unit.id,unit.losVvip))+"/menit\\nVVIP Non-AC: Rp"+rupiah(prefs.getInt("ps_vvip_nonac_hourly_"+unit.id,unit.hourlyVvip))+"/jam • LOS Rp"+rupiah(prefs.getInt("ps_vvip_nonac_los_"+unit.id,unit.losVvip))+"/menit"'''
# The preceding Reguler/VIP room patch may already have rewritten this summary.
# Do not abort the APK build if that informational line has changed.
if old in s:
    s=s.replace(old,new,1)
else:
    print("VVIP summary already transformed by the room-pricing patch; continuing with independent AC/Non-AC rates.")

old='''        val hh=field("VVIP Room - Paket Per Jam (Rp)",old.hourlyVvip.toString(),true)
        val hl=field("VVIP Room - Paket LOS per MENIT (Rp)",old.losVvip.toString(),true)
        val box=dialogColumn()
        listOf(rh,rl,vh,vl,hh,hl).forEach{box.addView(it);gap(box,6)}
        AlertDialog.Builder(this).setTitle("Edit Harga - "+old.name).setView(ScrollView(this).apply{addView(box)}).setPositiveButton("Simpan"){_,_->
            val a=rh.text.toString().toIntOrNull()?:0;val b=rl.text.toString().toIntOrNull()?:0
            val c=vh.text.toString().toIntOrNull()?:0;val d=vl.text.toString().toIntOrNull()?:0
            val e=hh.text.toString().toIntOrNull()?:0;val f=hl.text.toString().toIntOrNull()?:0
            if(a<=0||b<=0||c<=0||d<=0||e<=0||f<=0){Toast.makeText(this,"Semua harga harus lebih dari nol",Toast.LENGTH_LONG).show();return@setPositiveButton}
            val rows=psUnits();val idx=rows.indexOfFirst{it.id==old.id}
            if(idx>=0)rows[idx]=old.copy(hourlyRegular=a,losRegular=b,hourlyVip=c,losVip=d,hourlyVvip=e,losVvip=f)
            savePsUnits(rows);psUnitSettings()
        }.setNegativeButton("Batal",null).show()'''
new='''        val hh=field("VVIP AC - Paket Per Jam (Rp)",prefs.getInt("ps_vvip_ac_hourly_"+old.id,old.hourlyVvip).toString(),true)
        val hl=field("VVIP AC - Paket LOS per MENIT (Rp)",prefs.getInt("ps_vvip_ac_los_"+old.id,old.losVvip).toString(),true)
        val nh=field("VVIP Non-AC - Paket Per Jam (Rp)",prefs.getInt("ps_vvip_nonac_hourly_"+old.id,old.hourlyVvip).toString(),true)
        val nl=field("VVIP Non-AC - Paket LOS per MENIT (Rp)",prefs.getInt("ps_vvip_nonac_los_"+old.id,old.losVvip).toString(),true)
        val box=dialogColumn()
        listOf(rh,rl,vh,vl,hh,hl,nh,nl).forEach{box.addView(it);gap(box,6)}
        AlertDialog.Builder(this).setTitle("Edit Harga - "+old.name).setView(ScrollView(this).apply{addView(box)}).setPositiveButton("Simpan"){_,_->
            val a=rh.text.toString().toIntOrNull()?:0;val b=rl.text.toString().toIntOrNull()?:0
            val c=vh.text.toString().toIntOrNull()?:0;val d=vl.text.toString().toIntOrNull()?:0
            val e=hh.text.toString().toIntOrNull()?:0;val f=hl.text.toString().toIntOrNull()?:0
            val g=nh.text.toString().toIntOrNull()?:0;val h=nl.text.toString().toIntOrNull()?:0
            if(listOf(a,b,c,d,e,f,g,h).any{it<=0}){Toast.makeText(this,"Semua harga harus lebih dari nol",Toast.LENGTH_LONG).show();return@setPositiveButton}
            val rows=psUnits();val idx=rows.indexOfFirst{it.id==old.id}
            if(idx>=0)rows[idx]=old.copy(hourlyRegular=a,losRegular=b,hourlyVip=c,losVip=d,hourlyVvip=e,losVvip=f)
            savePsUnits(rows)
            prefs.edit().putInt("ps_vvip_ac_hourly_"+old.id,e).putInt("ps_vvip_ac_los_"+old.id,f)
                .putInt("ps_vvip_nonac_hourly_"+old.id,g).putInt("ps_vvip_nonac_los_"+old.id,h).apply()
            psUnitSettings()
        }.setNegativeButton("Batal",null).show()'''
if old not in s: raise SystemExit("VVIP price editor target missing")
s=s.replace(old,new,1)

old='''roomSpinner.adapter=ArrayAdapter(this,android.R.layout.simple_spinner_item,listOf("Reguler Room","VIP Room","VVIP Room")).also{it.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item)}
        roomSpinner.setSelection(if(prefs.getString("room_type_"+i,"Reguler")=="VIP")1 else if(prefs.getString("room_type_"+i,"Reguler")=="VVIP")2 else 0)'''
new='''roomSpinner.adapter=ArrayAdapter(this,android.R.layout.simple_spinner_item,listOf("Reguler Room","VIP Room","VVIP AC","VVIP Non-AC")).also{it.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item)}
        roomSpinner.setSelection(when(prefs.getString("room_type_"+i,"Reguler")){"VIP"->1;"VVIP"->2;"VVIP AC"->2;"VVIP Non-AC"->3;else->0})'''
if old not in s: raise SystemExit("Room selector target missing")
s=s.replace(old,new,1)

old='''val labels=if(isLos)rows.map{it.name+" • Rp"+rupiah(when(room){1->it.losVip;2->it.losVvip;else->it.losRegular})+"/menit"}
                else rows.map{it.name+" • Rp"+rupiah(when(room){1->it.hourlyVip;2->it.hourlyVvip;else->it.hourlyRegular})+"/jam"}'''
new='''val labels=if(isLos)rows.map{it.name+" • Rp"+rupiah(roomLosRate(it,room))+"/menit"}
                else rows.map{it.name+" • Rp"+rupiah(roomHourlyRate(it,room))+"/jam"}'''
if old not in s: raise SystemExit("Package spinner tariff selection target missing")
s=s.replace(old,new,1)

old='''val room=when(position){1->"VIP";2->"VVIP";else->"Reguler"}'''
new='''val room=when(position){1->"VIP";2->"VVIP AC";3->"VVIP Non-AC";else->"Reguler"}'''
if old not in s: raise SystemExit("Room selection persistence target missing")
s=s.replace(old,new,1)

old='''val roomName=when(room){1->"VIP Room";2->"VVIP Room";else->"Reguler Room"}
                val hourly=when(room){1->unit.hourlyVip;2->unit.hourlyVvip;else->unit.hourlyRegular}
                val price=hourly*billedHours'''
new='''val roomName=roomLabel(room)
                val hourly=roomHourlyRate(unit,room)
                val price=hourly*billedHours'''
if old in s:
    s=s.replace(old,new,1)
else:
    # The room-pricing patch may leave the original price expression in place
    # with different whitespace, or may already have introduced a local room
    # variable. Match the calculation structurally rather than one exact line.
    import re
    pattern = r'val\s+price\\s*=\\s*unit\.hourlyRate\\s*\\*\\s*billedHours'
    replacement = 'val room=roomSpinner.selectedItemPosition\\n                val roomName=roomLabel(room)\\n                val hourly=roomHourlyRate(unit,room)\\n                val price=hourly*billedHours'
    s, count = re.subn(pattern, replacement, s, count=1)
    if count != 1:
        # The half-hour billing patch replaces hourlyRate*billedHours with
        # dsHalfHourPrice(hourlyRate, duration). Upgrade that exact expression.
        # Match Kotlin spacing variations in the half-hour billing expression.
        hourly_pattern = r'val\\s+price\\s*=\\s*dsHalfHourPrice\\s*\\(\\s*unit\\.hourlyRate\\s*,\\s*duration\\s*\\)'
        replacement = 'val price=dsHalfHourPrice(roomHourlyRate(unit,roomSpinner.selectedItemPosition),duration)'
        s, count = re.subn(hourly_pattern, replacement, s, count=1)
        if count != 1:
            # Some revisions name the selected room's hourly value first.
            hourly_pattern = r'val\\s+price\\s*=\\s*dsHalfHourPrice\\s*\\(\\s*hourly\\s*,\\s*duration\\s*\\)'
            s, count = re.subn(hourly_pattern, replacement, s, count=1)
        # If a prior patch has already introduced the room selection and hourly
        # variable, upgrade just its tariff selector.
        old_rate = 'val hourly=when(room){1->unit.hourlyVip;2->unit.hourlyVvip;else->unit.hourlyRegular}'
        if old_rate in s:
            s=s.replace(old_rate,'val hourly=roomHourlyRate(unit,room)',1)
        else:
            raise SystemExit("Hourly billing expression not recognized; refusing to build with incorrect VVIP rates")
    s=s.replace('''val roomName=when(room){1->"VIP Room";2->"VVIP Room";else->"Reguler Room"}''','''val roomName=roomLabel(room)''',1)
s=s.replace('''"Paket Per Jam",when(roomSpinner.selectedItemPosition){1->"VIP Room";2->"VVIP Room";else->"Reguler Room"}+" - Paket Per Jam"''','''"Paket Per Jam",roomLabel(roomSpinner.selectedItemPosition)+" - Paket Per Jam"''',1)
old='''val roomName=when(room){1->"VIP Room";2->"VVIP Room";else->"Reguler Room"}
                    val los=when(room){1->unit.losVip;2->unit.losVvip;else->unit.losRegular}
                    val price=elapsed*los'''
new='''val roomName=roomLabel(room)
                    val los=roomLosRate(unit,room)
                    val price=elapsed*los'''
if old in s:
    s=s.replace(old,new,1)
else:
    # Match the original LOS calculation despite formatting differences.
    import re
    pattern = r'val\s+price\\s*=\\s*elapsed\\s*\\*\\s*unit\.losRate'
    replacement = 'val room=roomSpinner.selectedItemPosition\\n                    val roomName=roomLabel(room)\\n                    val los=roomLosRate(unit,room)\\n                    val price=elapsed*los'
    s, count = re.subn(pattern, replacement, s, count=1)
    if count != 1:
        # The room-pricing patch may still use the legacy unit LOS expression.
        los_expr = 'val price=elapsed*unit.losRate'
        if los_expr in s:
            s=s.replace(los_expr,
                'val room=roomSpinner.selectedItemPosition\\n                    val roomName=roomLabel(room)\\n                    val price=elapsed*roomLosRate(unit,room)',1)
            count = 1
        old_rate = 'val los=when(room){1->unit.losVip;2->unit.losVvip;else->unit.losRegular}'
        if old_rate in s:
            s=s.replace(old_rate,'val los=roomLosRate(unit,room)',1)
        else:
            raise SystemExit("LOS billing expression not recognized; refusing to build with incorrect VVIP rates")
    s=s.replace('''val roomName=when(room){1->"VIP Room";2->"VVIP Room";else->"Reguler Room"}''','''val roomName=roomLabel(room)''',1)

# Ensure the recorded session labels retain the AC distinction.
s=s.replace('''when(roomSpinner.selectedItemPosition){1->"VIP Room";2->"VVIP Room";else->"Reguler Room"}+" - Paket LOS"''',
            '''roomLabel(roomSpinner.selectedItemPosition)+" - Paket LOS"''',1)

# Existing VVIP LOS selector becomes VVIP AC, with a separate Non-AC selector and start action.
s=s.replace('''val vvipLosSpinner=Spinner(this)''','''val vvipLosSpinner=Spinner(this)
        val vvipNonAcLosSpinner=Spinner(this)''',1)
s=s.replace('''fillRoomLos(vvipLosSpinner,availableUnits,false)''','''fillRoomLos(vvipLosSpinner,availableUnits,false)
        fillRoomLos(vvipNonAcLosSpinner,availableUnits,false)''',1)
s=s.replace('''val vvipHeader=label("◇  PILIH PAKET LOS VVIP ROOM"''','''val vvipHeader=label("◇  PILIH PAKET LOS VVIP AC"''',1)
s=s.replace('''Toast.makeText(this,"Pilih paket LOS VVIP dahulu"''','''Toast.makeText(this,"Pilih paket LOS VVIP AC dahulu"''',1)
s=s.replace('''roomSpinner.setSelection(2)
                    prefs.edit().putLong(key,System.currentTimeMillis()).putString("los_room_"+i+"_"+unit.id,"VVIP").apply()
                    send("/loss?ps="+URLEncoder.encode(unit.name,"UTF-8"))
                    Toast.makeText(this,"LOS VVIP dimulai: "+unit.name,Toast.LENGTH_SHORT).show()''',
'''roomSpinner.setSelection(2)
                    prefs.edit().putLong(key,System.currentTimeMillis()).putString("los_room_"+i+"_"+unit.id,"VVIP AC").apply()
                    send("/loss?ps="+URLEncoder.encode(unit.name,"UTF-8"))
                    Toast.makeText(this,"LOS VVIP AC dimulai: "+unit.name,Toast.LENGTH_SHORT).show()''',1)
anchor='''        box.addView(vvipLosSpinner)
        box.addView(btn("▶ MULAI PAKET LOS VVIP",0xFF8E24AA.toInt()){'''
if anchor not in s: raise SystemExit("VVIP LOS AC selector anchor missing")
# Rename the button and append Non-AC after the existing AC button block before end-LOS.
s=s.replace('''box.addView(btn("▶ MULAI PAKET LOS VVIP",0xFF8E24AA.toInt()){''',
            '''box.addView(btn("▶ MULAI PAKET LOS VVIP AC",0xFF8E24AA.toInt()){''',1)
marker='''        box.addView(btn("■ AKHIRI PAKET LOS",red){'''
nonac=r'''        val vvipNonAcHeader=label("◇  PILIH PAKET LOS VVIP NON-AC",15f,0xFFE2B8FF.toInt(),true)
        vvipNonAcHeader.setPadding(dp(10),dp(9),dp(10),dp(9));vvipNonAcHeader.setBackgroundColor(0xFF281044.toInt())
        box.addView(vvipNonAcHeader)
        box.addView(vvipNonAcLosSpinner)
        box.addView(btn("▶ MULAI PAKET LOS VVIP NON-AC",0xFF8E24AA.toInt()){
            val unit=availableUnits.getOrNull(vvipNonAcLosSpinner.selectedItemPosition)
            if(unit==null)Toast.makeText(this,"Pilih paket LOS VVIP Non-AC dahulu",Toast.LENGTH_SHORT).show()
            else{
                val key="los_started_"+i+"_"+unit.id
                if(prefs.getLong(key,0L)>0L)Toast.makeText(this,"Paket LOS unit ini sudah berjalan",Toast.LENGTH_SHORT).show()
                else{
                    roomSpinner.setSelection(3)
                    prefs.edit().putLong(key,System.currentTimeMillis()).putString("los_room_"+i+"_"+unit.id,"VVIP Non-AC").apply()
                    send("/loss?ps="+URLEncoder.encode(unit.name,"UTF-8"))
                    Toast.makeText(this,"LOS VVIP Non-AC dimulai: "+unit.name,Toast.LENGTH_SHORT).show()
                }
            }
        })
'''
if 'PILIH PAKET LOS VVIP NON-AC' not in s:
    if marker not in s: raise SystemExit("LOS end button marker missing for VVIP Non-AC")
    s=s.replace(marker,nonac+marker,1)

# Normalize VVIP room names for the surcharge capacity/rate settings.
extra=s
extra=extra.replace('''val key=room.lowercase()
        val capacity=prefs.getInt("extra_capacity_"+key,when(room){"VIP"->6;"VVIP"->8;else->4})
        val personRate=prefs.getInt("extra_person_"+key,0)''',
'''val key=if(room.startsWith("VVIP"))"vvip" else room.lowercase()
        val capacity=prefs.getInt("extra_capacity_"+key,when(key){"vip"->6;"vvip"->8;else->4})
        val personRate=prefs.getInt("extra_person_"+key,0)''')
if extra==s: raise SystemExit("Extra charge VVIP normalization target missing")
s=extra

p.write_text(s,encoding="utf-8")
print("Added separate VVIP AC and VVIP Non-AC hourly/LOS prices and room selection; retained old VVIP values as migration defaults.")
