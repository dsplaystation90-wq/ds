#!/usr/bin/env python3
from pathlib import Path
import re, sys

p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")
pat=r'    private fun editRoomRates\(old:PsUnit\)\{.*?\n    \}\n\n    private fun welcomeSettings\(\)'
rep='''    private fun editRoomRates(old:PsUnit){
        // Show every room tariff at once so the Owner does not have to discover a hidden spinner.
        val regH=field("REGULER - Harga paket per jam (Rp)",old.hourlyRegular.toString(),true)
        val regL=field("REGULER - Harga LOS per menit (Rp)",old.losRegular.toString(),true)
        val vipH=field("VIP - Harga paket per jam (Rp)",old.hourlyVip.toString(),true)
        val vipL=field("VIP - Harga LOS per menit (Rp)",old.losVip.toString(),true)
        val acH=field("VVIP AC - Harga paket per jam (Rp)",prefs.getInt("ps_vvip_ac_hourly_"+old.id,old.hourlyVvip).toString(),true)
        val acL=field("VVIP AC - Harga LOS per menit (Rp)",prefs.getInt("ps_vvip_ac_los_"+old.id,old.losVvip).toString(),true)
        val nonH=field("VVIP NON-AC - Harga paket per jam (Rp)",prefs.getInt("ps_vvip_nonac_hourly_"+old.id,old.hourlyVvip).toString(),true)
        val nonL=field("VVIP NON-AC - Harga LOS per menit (Rp)",prefs.getInt("ps_vvip_nonac_los_"+old.id,old.losVvip).toString(),true)
        val box=dialogColumn()
        box.addView(label("UNIT PS: "+old.name,14f,cyan,true))
        box.addView(label("Isi harga untuk setiap jenis ruangan di bawah ini, lalu tekan SIMPAN SEMUA HARGA.",12f,muted))
        listOf(regH,regL,vipH,vipL,acH,acL,nonH,nonL).forEachIndexed{index,input->
            if(index%2==0){
                val heading=when(index){0->"REGULER ROOM";2->"VIP ROOM";4->"VVIP ROOM - AC";else->"VVIP ROOM - NON-AC"}
                box.addView(label(heading,12f,cyan,true))
            }
            box.addView(input);gap(box,6)
        }
        AlertDialog.Builder(this).setTitle("Input Harga Semua Ruangan - "+old.name)
            .setView(ScrollView(this).apply{addView(box)})
            .setPositiveButton("SIMPAN SEMUA HARGA"){_,_->
                val values=listOf(regH,regL,vipH,vipL,acH,acL,nonH,nonL).map{it.text.toString().toIntOrNull()?:0}
                if(values.any{it<=0}){
                    Toast.makeText(this,"Semua harga harus diisi dan lebih dari nol",Toast.LENGTH_LONG).show()
                    return@setPositiveButton
                }
                val rows=psUnits()
                val idx=rows.indexOfFirst{it.id==old.id}
                if(idx>=0){
                    rows[idx]=rows[idx].copy(hourlyRegular=values[0],losRegular=values[1],hourlyVip=values[2],losVip=values[3],hourlyVvip=values[4],losVvip=values[5])
                    savePsUnits(rows)
                    prefs.edit()
                        .putInt("ps_vvip_ac_hourly_"+old.id,values[4]).putInt("ps_vvip_ac_los_"+old.id,values[5])
                        .putInt("ps_vvip_nonac_hourly_"+old.id,values[6]).putInt("ps_vvip_nonac_los_"+old.id,values[7])
                        .apply()
                    Toast.makeText(this,"Semua harga "+old.name+" berhasil disimpan",Toast.LENGTH_SHORT).show()
                    psUnitSettings()
                }
            }.setNegativeButton("Batal",null).show()
    }

    private fun welcomeSettings()'''
s,n=re.subn(pat,lambda _:rep,s,count=1,flags=re.S)
if n!=1: raise SystemExit("Could not find the existing editRoomRates function")
p.write_text(s,encoding="utf-8")
print("All eight room price fields are now visible together.")
