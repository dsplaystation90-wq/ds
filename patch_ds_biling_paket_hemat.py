#!/usr/bin/env python3
from pathlib import Path
import re, sys

root = Path(sys.argv[1])
p = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text(encoding="utf-8")

def once(old, new, label):
    global s
    if old not in s:
        raise SystemExit("Paket Hemat patch target tidak ditemukan: " + label)
    s = s.replace(old, new, 1)

# PS3 and PS4 are identified by their configured unit names.
if "private fun isEconomyEligibleUnit" not in s:
    marker = "    private fun roomHourlyRate(unit:PsUnit,room:Int):Int {"
    helper = '''    private fun isEconomyEligibleUnit(unit:PsUnit):Boolean {
        val name=unit.name.uppercase(Locale.ROOT).replace(" ","").replace("-","")
        return name.contains("PS3") || name.contains("PS4") ||
            name.contains("PLAYSTATION3") || name.contains("PLAYSTATION4")
    }
'''
    if marker not in s: raise SystemExit("Lokasi helper kelayakan PS3/PS4 tidak ditemukan")
    s = s.replace(marker, helper + marker, 1)

# Room index 4 has independent settings and defaults to zero until configured.
hourly_pat = r'    private fun roomHourlyRate\(unit:PsUnit,room:Int\):Int \{.*?\n    \}'
hourly_new = '''    private fun roomHourlyRate(unit:PsUnit,room:Int):Int {
        val legacy=when(room){1->unit.hourlyVip;2,3->unit.hourlyVvip;else->unit.hourlyRegular}
        val key="ps_room_hourly_"+room+"_"+unit.id
        return prefs.getInt(key,if(room==4)0 else legacy)
    }'''
s, n = re.subn(hourly_pat, lambda _: hourly_new, s, count=1, flags=re.S)
if n != 1: raise SystemExit("Helper harga per jam tidak ditemukan")

los_pat = r'    private fun roomLosRate\(unit:PsUnit,room:Int\):Int \{.*?\n    \}'
los_new = '''    private fun roomLosRate(unit:PsUnit,room:Int):Int {
        val legacy=when(room){1->unit.losVip;2,3->unit.losVvip;else->unit.losRegular}
        val key="ps_room_los_"+room+"_"+unit.id
        return prefs.getInt(key,if(room==4)0 else legacy)
    }'''
s, n = re.subn(los_pat, lambda _: los_new, s, count=1, flags=re.S)
if n != 1: raise SystemExit("Helper harga LOS tidak ditemukan")

once('''    private fun roomLabel(room:Int)=when(room){
        1 -> "VIP Room"
        2 -> "VVIP AC"
        3 -> "VVIP Non-AC"
        else -> "Reguler Room"
    }''',
'''    private fun roomLabel(room:Int)=when(room){
        1 -> "VIP Room"
        2 -> "VVIP AC"
        3 -> "VVIP Non-AC"
        4 -> "PAKET HEMAT"
        else -> "Reguler Room"
    }''', "label jenis ruangan")

# Monitor TV card: add room option and filter its PS selector to PS3/PS4 only.
once('''listOf("REGULER","VIP","VVIP AC","VVIP NON-AC")''',
     '''listOf("REGULER","VIP","VVIP AC","VVIP NON-AC","PAKET HEMAT")''',
     "pilihan jenis ruangan pada Monitor TV")
once('''room.setSelection(when(prefs.getString("room_type_"+i,"Reguler")){"VIP"->1;"VVIP AC"->2;"VVIP Non-AC"->3;else->0})''',
     '''room.setSelection(when(prefs.getString("room_type_"+i,"Reguler")){"VIP"->1;"VVIP AC"->2;"VVIP Non-AC"->3;"PAKET HEMAT"->4;else->0})''',
     "memuat pilihan ruangan tersimpan")

once('''val ps=Spinner(this);ps.adapter=ArrayAdapter(this,android.R.layout.simple_spinner_item,if(units.isEmpty())listOf("Belum ada unit PS") else units.map{it.name}).also{it.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item)}''',
'''var roomUnits=units
            val ps=Spinner(this)
            fun refreshRoomUnits(position:Int){
                roomUnits=if(position==4)units.filter{isEconomyEligibleUnit(it)} else units
                val labels=if(roomUnits.isEmpty())listOf(if(position==4)"Paket Hemat hanya untuk PS3 dan PS4" else "Belum ada unit PS") else roomUnits.map{it.name}
                ps.adapter=ArrayAdapter(this,android.R.layout.simple_spinner_item,labels).also{it.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item)}
            }
            refreshRoomUnits(room.selectedItemPosition)''',
     "filter unit PS pada kartu Monitor TV")
once('''fun selectedRoom()=room.selectedItemPosition.coerceIn(0,3)
            fun selectedUnit()=units.getOrNull(ps.selectedItemPosition)''',
'''fun selectedRoom()=room.selectedItemPosition.coerceIn(0,4)
            fun selectedUnit()=roomUnits.getOrNull(ps.selectedItemPosition)''',
     "sumber pilihan unit dan ruangan")
once('''prefs.edit().putString("room_type_"+i,when(position){1->"VIP";2->"VVIP AC";3->"VVIP Non-AC";else->"Reguler"}).apply();updatePrice()''',
'''prefs.edit().putString("room_type_"+i,when(position){1->"VIP";2->"VVIP AC";3->"VVIP Non-AC";4->"PAKET HEMAT";else->"Reguler"}).apply()
                    refreshRoomUnits(position)
                    updatePrice()''',
     "simpan ruangan dan refresh daftar PS")
once('''if(activeLos!=null){ps.setSelection(units.indexOf(activeLos));mode.setSelection(1)}''',
'''if(activeLos!=null){val activeIndex=roomUnits.indexOf(activeLos);if(activeIndex>=0)ps.setSelection(activeIndex);mode.setSelection(1)}''', "pilihan unit LOS aktif")
once('''box.addView(label("Setiap unit PS memiliki empat tarif terpisah. Pilih Edit Harga untuk mengubah tarif ruangan yang dipilih.",12f,muted))''',
'''box.addView(label("Setiap unit PS memiliki empat tarif utama. Unit PS3/PS4 juga memiliki tarif khusus Paket Hemat.",12f,muted))''',
     "keterangan tarif Paket Hemat")
once('''price.text=if(u==null)"Tambahkan unit PS di Pengaturan" else if(mode.selectedItemPosition==0)''',
'''price.text=if(u==null && selectedRoom()==4)"Paket Hemat hanya tersedia untuk unit PS3 dan PS4" else if(u==null)"Tambahkan unit PS di Pengaturan" else if(mode.selectedItemPosition==0)''',
     "pesan bila PS3/PS4 tidak tersedia")

# Timer control also filters its correction/add-time/LOS unit list.
once('''val rows=assignedUnits(i).ifEmpty{psUnits()}
        val tvName=names().getOrElse(i){"TV "+(i+1)}
        val room=when(prefs.getString("room_type_"+i,"Reguler")){"VIP"->1;"VVIP AC"->2;"VVIP Non-AC"->3;else->0}''',
'''val room=when(prefs.getString("room_type_"+i,"Reguler")){"VIP"->1;"VVIP AC"->2;"VVIP Non-AC"->3;"PAKET HEMAT"->4;else->0}
        val allRows=assignedUnits(i).ifEmpty{psUnits()}
        val rows=if(room==4)allRows.filter{isEconomyEligibleUnit(it)} else allRows
        val tvName=names().getOrElse(i){"TV "+(i+1)}''',
     "filter PS pada menu Atur Waktu")

# Add separate Paket Hemat fields to Owner's per-unit tariff editor.
if 'val economyH=field("PAKET HEMAT PS3/PS4' not in s:
    once('''val nonL=field("VVIP NON-AC - Harga LOS per menit (Rp)",roomLosRate(old,3).toString(),true)
        val box=dialogColumn()''',
'''val nonL=field("VVIP NON-AC - Harga LOS per menit (Rp)",roomLosRate(old,3).toString(),true)
        val economyH=field("PAKET HEMAT PS3/PS4 - Harga per jam (Rp)",roomHourlyRate(old,4).toString(),true)
        val economyL=field("PAKET HEMAT PS3/PS4 - Harga LOS per menit (Rp)",roomLosRate(old,4).toString(),true)
        val box=dialogColumn()''', "input harga Paket Hemat")
    once('''listOf(regH,regL,vipH,vipL,acH,acL,nonH,nonL).forEachIndexed{index,input->''',
'''listOf(regH,regL,vipH,vipL,acH,acL,nonH,nonL,economyH,economyL).forEachIndexed{index,input->''',
         "daftar input harga")
    once('''val heading=when(index){0->"REGULER ROOM";2->"VIP ROOM";4->"VVIP ROOM - AC";else->"VVIP ROOM - NON-AC"}''',
'''val heading=when(index){0->"REGULER ROOM";2->"VIP ROOM";4->"VVIP ROOM - AC";6->"VVIP ROOM - NON-AC";else->"PAKET HEMAT (KHUSUS PS3 & PS4)"}''',
         "judul input harga")
    once('''val values=listOf(regH,regL,vipH,vipL,acH,acL,nonH,nonL).map{it.text.toString().toIntOrNull()?:0}''',
'''val values=listOf(regH,regL,vipH,vipL,acH,acL,nonH,nonL,economyH,economyL).map{it.text.toString().toIntOrNull()?:0}''',
         "daftar nilai harga")
    once('''.putInt("ps_vvip_nonac_hourly_"+old.id,values[6]).putInt("ps_vvip_nonac_los_"+old.id,values[7])
                        .apply()''',
''' .putInt("ps_vvip_nonac_hourly_"+old.id,values[6]).putInt("ps_vvip_nonac_los_"+old.id,values[7])
                        .putInt("ps_room_hourly_4_"+old.id,values[8]).putInt("ps_room_los_4_"+old.id,values[9])
                        .apply()''', "penyimpanan harga Paket Hemat")
    s, n = re.subn(r'if\(values\.any\{it<=0\}\)\{',
        'val requiredValues=values.take(8)+(if(isEconomyEligibleUnit(old))values.drop(8) else emptyList())\n                if(requiredValues.any{it<=0}){',
        s, count=1)
    if n != 1: raise SystemExit("Validasi harga PS tidak ditemukan")

summary_anchor = '''card.addView(label("VVIP NON-AC  •  Rp"+rupiah(nonH)+"/jam  |  LOS Rp"+rupiah(nonL)+"/menit",12f,white,true))'''
if summary_anchor in s:
    s=s.replace(summary_anchor, summary_anchor+'''
            if(isEconomyEligibleUnit(unit)) card.addView(label("PAKET HEMAT  •  Rp"+rupiah(roomHourlyRate(unit,4))+"/jam  |  LOS Rp"+rupiah(roomLosRate(unit,4))+"/menit",12f,white,true))''',1)
elif 'PAKET HEMAT  •  Rp"+rupiah(roomHourlyRate(unit,4))' not in s:
    raise SystemExit("Baris ringkasan harga unit PS tidak ditemukan")

# Update every live bill, report, receipt and STOP room lookup to recognize room 4.
s = s.replace('{"VIP"->1;"VVIP AC"->2;"VVIP Non-AC"->3;else->0}',
              '{"VIP"->1;"VVIP AC"->2;"VVIP Non-AC"->3;"PAKET HEMAT"->4;else->0}')
s = s.replace('{"VIP"->1;"VVIP AC"->2;"VVIP Non-AC"->3; else->0}',
              '{"VIP"->1;"VVIP AC"->2;"VVIP Non-AC"->3;"PAKET HEMAT"->4; else->0}')

for required in ['"PAKET HEMAT"', 'ps_room_hourly_4_', 'ps_room_los_4_', 'isEconomyEligibleUnit(it)']:
    if required not in s:
        raise SystemExit("Verifikasi Paket Hemat gagal: " + required)

p.write_text(s, encoding="utf-8")
print("Paket Hemat added to Monitor TV and Timer Control: PS3/PS4 only, with separate hourly and LOS rates.")
