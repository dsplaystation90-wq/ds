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

# Add a fifth, separately stored tariff set. Old room rates remain untouched.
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

# Only PS3 and PS4 names are eligible for Paket Hemat.
if "private fun isEconomyEligibleUnit" not in s:
    marker = "    private fun roomLabel(room:Int)"
    idx = s.find(marker)
    if idx < 0: raise SystemExit("Lokasi helper kelayakan PS3/PS4 tidak ditemukan")
    helper = '''    private fun isEconomyEligibleUnit(unit:PsUnit):Boolean {
        val name=unit.name.uppercase(Locale.ROOT)
        return Regex("(PS|PLAYSTATION)\\\\s*-?\\\\s*[34]").containsMatchIn(name)
    }
'''
    s = s[:idx] + helper + s[idx:]

# Add Paket Hemat to the room selector and persist its exact name.
once('''listOf("Reguler Room","VIP Room","VVIP AC","VVIP Non-AC")''',
     '''listOf("Reguler Room","VIP Room","VVIP AC","VVIP Non-AC","PAKET HEMAT")''',
     "pilihan dropdown ruangan")
once('''when(prefs.getString("room_type_"+i,"Reguler")){"VIP"->1;"VVIP"->2;"VVIP AC"->2;"VVIP Non-AC"->3;else->0}''',
     '''when(prefs.getString("room_type_"+i,"Reguler")){"VIP"->1;"VVIP"->2;"VVIP AC"->2;"VVIP Non-AC"->3;"PAKET HEMAT"->4;else->0}''',
     "pemulihan pilihan ruangan tersimpan")
once('''val room=when(position){1->"VIP";2->"VVIP AC";3->"VVIP Non-AC";else->"Reguler"}''',
     '''val room=when(position){1->"VIP";2->"VVIP AC";3->"VVIP Non-AC";4->"PAKET HEMAT";else->"Reguler"}''',
     "penyimpanan pilihan ruangan")

# The two package spinners must contain only eligible units when Paket Hemat is selected.
fill_marker = "        fun fillPackageSpinner(spinner:Spinner, rows:List<PsUnit>, isLos:Boolean, room:Int){"
if fill_marker not in s: raise SystemExit("Fungsi pengisi pilihan paket tidak ditemukan")
s = s.replace(fill_marker,
'''        var packageUnits=availableUnits
        fun fillPackageSpinner(spinner:Spinner, rows:List<PsUnit>, isLos:Boolean, room:Int){
            packageUnits=if(room==4)rows.filter{isEconomyEligibleUnit(it)} else rows''', 1)
once('''val labels=if(isLos)rows.map{it.name+" • Rp"+rupiah(roomLosRate(it,room))+"/menit"}
                else rows.map{it.name+" • Rp"+rupiah(roomHourlyRate(it,room))+"/jam"}''',
'''val labels=if(isLos)packageUnits.map{it.name+" • Rp"+rupiah(roomLosRate(it,room))+"/menit"}
                else packageUnits.map{it.name+" • Rp"+rupiah(roomHourlyRate(it,room))+"/jam"}''',
     "filter daftar PS3/PS4")
# Ensure selected index maps to the filtered list. An empty adapter is safe;
# the start action checks for a selected eligible unit.
s = s.replace("availableUnits.getOrNull(hourlySpinner.selectedItemPosition)", "packageUnits.getOrNull(hourlySpinner.selectedItemPosition)")
s = s.replace("availableUnits.getOrNull(losSpinner.selectedItemPosition)", "packageUnits.getOrNull(losSpinner.selectedItemPosition)")

# Add separate Paket Hemat fields to Owner's per-unit tariff editor.
if 'val economyH=field("PAKET HEMAT' not in s:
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
         "validasi harga")
    s, n = re.subn(r'if\(values\.any\{it<=0\}\)\{',
        'val requiredValues=values.take(8)+(if(isEconomyEligibleUnit(old))values.drop(8) else emptyList())\\n                if(requiredValues.any{it<=0}){',
        s, count=1)
    if n != 1: raise SystemExit("Validasi harga PS tidak ditemukan")
    once('''.putInt("ps_vvip_nonac_hourly_"+old.id,values[6]).putInt("ps_vvip_nonac_los_"+old.id,values[7])
                        .apply()''',
''' .putInt("ps_vvip_nonac_hourly_"+old.id,values[6]).putInt("ps_vvip_nonac_los_"+old.id,values[7])
                        .putInt("ps_room_hourly_4_"+old.id,values[8]).putInt("ps_room_los_4_"+old.id,values[9])
                        .apply()''', "penyimpanan harga Paket Hemat")
# Show the new prices on the Owner settings list, but label them as PS3/PS4 only.
summary_anchor = '''card.addView(label("VVIP NON-AC  •  Rp"+rupiah(nonH)+"/jam  |  LOS Rp"+rupiah(nonL)+"/menit",12f,white,true))'''
if summary_anchor in s:
    s=s.replace(summary_anchor, summary_anchor+'''
            if(isEconomyEligibleUnit(unit)) card.addView(label("PAKET HEMAT  •  Rp"+rupiah(roomHourlyRate(unit,4))+"/jam  |  LOS Rp"+rupiah(roomLosRate(unit,4))+"/menit",12f,white,true))''',1)
elif 'PAKET HEMAT  •  Rp"+rupiah(roomHourlyRate(unit,4))' not in s:
    raise SystemExit("Baris ringkasan harga unit PS tidak ditemukan")

# All active-bill, report, receipt and STOP calculations must use room index 4.
s = s.replace('{"VIP"->1;"VVIP AC"->2;"VVIP Non-AC"->3;else->0}',
              '{"VIP"->1;"VVIP AC"->2;"VVIP Non-AC"->3;"PAKET HEMAT"->4;else->0}')
s = s.replace('{"VIP"->1;"VVIP AC"->2;"VVIP Non-AC"->3; else->0}',
              '{"VIP"->1;"VVIP AC"->2;"VVIP Non-AC"->3;"PAKET HEMAT"->4; else->0}')

# Guard against a build that silently omits the new selector or separate prices.
for required in ['"PAKET HEMAT"', 'ps_room_hourly_4_', 'ps_room_los_4_', 'isEconomyEligibleUnit(it)']:
    if required not in s:
        raise SystemExit("Verifikasi Paket Hemat gagal: " + required)

p.write_text(s, encoding="utf-8")
print("Paket Hemat added: PS3/PS4 only, independent hourly/LOS rates, and room-aware billing.")
