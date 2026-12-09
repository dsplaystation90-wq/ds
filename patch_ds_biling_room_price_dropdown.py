#!/usr/bin/env python3
from pathlib import Path
import re, sys

root = Path(sys.argv[1])
p = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text(encoding="utf-8")

start = s.find("    private fun psUnitSettings(){")
end_marker = "    private fun welcomeSettings(){"
end = s.find(end_marker, start)
if start < 0 or end < 0:
    raise SystemExit("Bagian halaman harga PS tidak ditemukan")

replacement = r'''    private fun psUnitSettings(){
        val box=dialogColumn()
        box.addView(label("PENGATURAN HARGA UNIT PS PER JENIS RUANGAN",14f,cyan,true))
        box.addView(label("Setiap unit PS memiliki empat tarif terpisah. Pilih Edit Harga untuk mengubah tarif ruangan yang dipilih.",12f,muted))
        psUnits().forEach{unit->
            val acH=prefs.getInt("ps_vvip_ac_hourly_"+unit.id,unit.hourlyVvip)
            val acL=prefs.getInt("ps_vvip_ac_los_"+unit.id,unit.losVvip)
            val nonH=prefs.getInt("ps_vvip_nonac_hourly_"+unit.id,unit.hourlyVvip)
            val nonL=prefs.getInt("ps_vvip_nonac_los_"+unit.id,unit.losVvip)
            val card=LinearLayout(this).apply{
                orientation=LinearLayout.VERTICAL
                setPadding(12,10,12,10)
                setBackgroundColor(panel)
            }
            card.addView(label("UNIT "+unit.name,14f,cyan,true))
            card.addView(label("REGULER  •  Rp"+rupiah(unit.hourlyRegular)+"/jam  |  LOS Rp"+rupiah(unit.losRegular)+"/menit",12f,white,true))
            card.addView(label("VIP  •  Rp"+rupiah(unit.hourlyVip)+"/jam  |  LOS Rp"+rupiah(unit.losVip)+"/menit",12f,white,true))
            card.addView(label("VVIP AC  •  Rp"+rupiah(acH)+"/jam  |  LOS Rp"+rupiah(acL)+"/menit",12f,white,true))
            card.addView(label("VVIP NON-AC  •  Rp"+rupiah(nonH)+"/jam  |  LOS Rp"+rupiah(nonL)+"/menit",12f,white,true))
            gap(card,7)
            card.addView(btn("EDIT HARGA "+unit.name,blue){editRoomRates(unit)})
            box.addView(card);gap(box,10)
        }
        if(psUnits().isEmpty()) box.addView(label("Belum ada unit PS3/PS4/PS5. Tambahkan unit terlebih dahulu pada Pengaturan Unit PS.",12f,yellow,true))
        AlertDialog.Builder(this).setTitle("Harga Unit PS per Ruangan").setView(ScrollView(this).apply{addView(box)}).setPositiveButton("Selesai",null).show()
    }
    private fun editRoomRates(old:PsUnit){
        val roomSpinner=Spinner(this)
        roomSpinner.adapter=ArrayAdapter(
            this,
            android.R.layout.simple_spinner_item,
            listOf("Reguler","VIP","VVIP AC","VVIP Non-AC")
        ).also{it.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item)}
        val hourly=field("Harga Paket Per Jam (Rp)","",true)
        val los=field("Harga Paket LOS per Menit (Rp)","",true)
        fun loadRoom(position:Int){
            val h=when(position){
                1->old.hourlyVip
                2->prefs.getInt("ps_vvip_ac_hourly_"+old.id,old.hourlyVvip)
                3->prefs.getInt("ps_vvip_nonac_hourly_"+old.id,old.hourlyVvip)
                else->old.hourlyRegular
            }
            val l=when(position){
                1->old.losVip
                2->prefs.getInt("ps_vvip_ac_los_"+old.id,old.losVvip)
                3->prefs.getInt("ps_vvip_nonac_los_"+old.id,old.losVvip)
                else->old.losRegular
            }
            hourly.setText(h.toString())
            los.setText(l.toString())
        }
        val box=dialogColumn()
        box.addView(label("UNIT PS: "+old.name,14f,cyan,true))
        box.addView(label("Pilih jenis ruangan. Tarif ruangan lain tidak akan berubah.",12f,muted))
        box.addView(roomSpinner);gap(box,8)
        box.addView(hourly);gap(box,6)
        box.addView(los)
        roomSpinner.onItemSelectedListener=object:android.widget.AdapterView.OnItemSelectedListener{
            override fun onNothingSelected(parent:android.widget.AdapterView<*>?){}
            override fun onItemSelected(parent:android.widget.AdapterView<*>?,view:android.view.View?,position:Int,id:Long){loadRoom(position)}
        }
        loadRoom(0)
        AlertDialog.Builder(this).setTitle("Edit Harga "+old.name)
            .setView(ScrollView(this).apply{addView(box)})
            .setPositiveButton("Simpan Harga"){_,_->
                val h=hourly.text.toString().toIntOrNull()?:0
                val l=los.text.toString().toIntOrNull()?:0
                if(h<=0||l<=0){
                    Toast.makeText(this,"Harga harus lebih dari nol",Toast.LENGTH_LONG).show()
                    return@setPositiveButton
                }
                val rows=psUnits()
                val idx=rows.indexOfFirst{it.id==old.id}
                if(idx>=0){
                    val current=rows[idx]
                    when(roomSpinner.selectedItemPosition){
                        0->rows[idx]=current.copy(hourlyRegular=h,losRegular=l)
                        1->rows[idx]=current.copy(hourlyVip=h,losVip=l)
                        2->prefs.edit().putInt("ps_vvip_ac_hourly_"+old.id,h).putInt("ps_vvip_ac_los_"+old.id,l).apply()
                        3->prefs.edit().putInt("ps_vvip_nonac_hourly_"+old.id,h).putInt("ps_vvip_nonac_los_"+old.id,l).apply()
                    }
                    savePsUnits(rows)
                    Toast.makeText(this,"Harga "+roomSpinner.selectedItem+" untuk "+old.name+" berhasil disimpan",Toast.LENGTH_SHORT).show()
                    psUnitSettings()
                }
            }.setNegativeButton("Batal",null).show()
    }

'''
s = s[:start] + replacement + s[end:]
p.write_text(s, encoding="utf-8")
print("Halaman daftar harga kini menampilkan empat ruangan secara terpisah dan editor dropdown menyimpan tarif per ruangan.")
