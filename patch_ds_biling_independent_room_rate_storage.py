#!/usr/bin/env python3
from pathlib import Path
import re,sys
p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

old='''    private fun roomHourlyRate(unit:PsUnit,room:Int):Int = when(room){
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
    }'''
new='''    // Tarif tiap jenis ruangan disimpan pada key unik: jenis ruangan + ID unit PS.
    // Nilai model lama hanya dipakai sebagai migrasi untuk instalasi sebelumnya.
    private fun roomHourlyRate(unit:PsUnit,room:Int):Int {
        val legacy=when(room){1->unit.hourlyVip;2,3->unit.hourlyVvip;else->unit.hourlyRegular}
        val key="ps_room_hourly_"+room+"_"+unit.id
        return prefs.getInt(key,legacy)
    }
    private fun roomLosRate(unit:PsUnit,room:Int):Int {
        val legacy=when(room){1->unit.losVip;2,3->unit.losVvip;else->unit.losRegular}
        val key="ps_room_los_"+room+"_"+unit.id
        return prefs.getInt(key,legacy)
    }'''
if old not in s: raise SystemExit("Tarif helper lama tidak ditemukan")
s=s.replace(old,new,1)

# Use the exact same independent rate source for the price summary.
s=s.replace('''val acH=prefs.getInt("ps_vvip_ac_hourly_"+unit.id,unit.hourlyVvip)
            val acL=prefs.getInt("ps_vvip_ac_los_"+unit.id,unit.losVvip)
            val nonH=prefs.getInt("ps_vvip_nonac_hourly_"+unit.id,unit.hourlyVvip)
            val nonL=prefs.getInt("ps_vvip_nonac_los_"+unit.id,unit.losVvip)''',
'''val acH=roomHourlyRate(unit,2)
            val acL=roomLosRate(unit,2)
            val nonH=roomHourlyRate(unit,3)
            val nonL=roomLosRate(unit,3)''',1)

# Load all fields through the same unique room/unit key used by billing.
s=s.replace('''val regH=field("REGULER - Harga paket per jam (Rp)",old.hourlyRegular.toString(),true)
        val regL=field("REGULER - Harga LOS per menit (Rp)",old.losRegular.toString(),true)
        val vipH=field("VIP - Harga paket per jam (Rp)",old.hourlyVip.toString(),true)
        val vipL=field("VIP - Harga LOS per menit (Rp)",old.losVip.toString(),true)
        val acH=field("VVIP AC - Harga paket per jam (Rp)",prefs.getInt("ps_vvip_ac_hourly_"+old.id,old.hourlyVvip).toString(),true)
        val acL=field("VVIP AC - Harga LOS per menit (Rp)",prefs.getInt("ps_vvip_ac_los_"+old.id,old.losVvip).toString(),true)
        val nonH=field("VVIP NON-AC - Harga paket per jam (Rp)",prefs.getInt("ps_vvip_nonac_hourly_"+old.id,old.hourlyVvip).toString(),true)
        val nonL=field("VVIP NON-AC - Harga LOS per menit (Rp)",prefs.getInt("ps_vvip_nonac_los_"+old.id,old.losVvip).toString(),true)''',
'''val regH=field("REGULER - Harga paket per jam (Rp)",roomHourlyRate(old,0).toString(),true)
        val regL=field("REGULER - Harga LOS per menit (Rp)",roomLosRate(old,0).toString(),true)
        val vipH=field("VIP - Harga paket per jam (Rp)",roomHourlyRate(old,1).toString(),true)
        val vipL=field("VIP - Harga LOS per menit (Rp)",roomLosRate(old,1).toString(),true)
        val acH=field("VVIP AC - Harga paket per jam (Rp)",roomHourlyRate(old,2).toString(),true)
        val acL=field("VVIP AC - Harga LOS per menit (Rp)",roomLosRate(old,2).toString(),true)
        val nonH=field("VVIP NON-AC - Harga paket per jam (Rp)",roomHourlyRate(old,3).toString(),true)
        val nonL=field("VVIP NON-AC - Harga LOS per menit (Rp)",roomLosRate(old,3).toString(),true)''',1)

oldsave='''                    prefs.edit()
                        .putInt("ps_vvip_ac_hourly_"+old.id,values[4]).putInt("ps_vvip_ac_los_"+old.id,values[5])
                        .putInt("ps_vvip_nonac_hourly_"+old.id,values[6]).putInt("ps_vvip_nonac_los_"+old.id,values[7])
                        .apply()'''
newsave='''                    // Simpan seluruh tarif pada delapan key terpisah per unit PS.
                    prefs.edit()
                        .putInt("ps_room_hourly_0_"+old.id,values[0]).putInt("ps_room_los_0_"+old.id,values[1])
                        .putInt("ps_room_hourly_1_"+old.id,values[2]).putInt("ps_room_los_1_"+old.id,values[3])
                        .putInt("ps_room_hourly_2_"+old.id,values[4]).putInt("ps_room_los_2_"+old.id,values[5])
                        .putInt("ps_room_hourly_3_"+old.id,values[6]).putInt("ps_room_los_3_"+old.id,values[7])
                        .putInt("ps_vvip_ac_hourly_"+old.id,values[4]).putInt("ps_vvip_ac_los_"+old.id,values[5])
                        .putInt("ps_vvip_nonac_hourly_"+old.id,values[6]).putInt("ps_vvip_nonac_los_"+old.id,values[7])
                        .apply()'''
if oldsave not in s: raise SystemExit("Blok simpan tarif lama tidak ditemukan")
s=s.replace(oldsave,newsave,1)
p.write_text(s,encoding="utf-8")
print("Tarif Reguler, VIP, VVIP AC, VVIP Non-AC kini disimpan pada key terpisah untuk setiap unit PS; ringkasan dan kalkulasi memakai sumber tarif yang sama.")
