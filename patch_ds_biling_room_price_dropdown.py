#!/usr/bin/env python3
from pathlib import Path
import re, sys

root = Path(sys.argv[1])
p = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text(encoding="utf-8")

start = s.find("    private fun editRoomRates(old:PsUnit){")
if start < 0:
    raise SystemExit("Editor harga unit PS tidak ditemukan")

m = re.search(r"\n    private fun [A-Za-z0-9_]+\(", s[start + 10:])
if not m:
    raise SystemExit("Batas fungsi setelah editor harga tidak ditemukan")
end = start + 10 + m.start()

replacement = r'''    private fun editRoomRates(old:PsUnit){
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
        box.addView(label("Pilih jenis ruangan. Kolom harga akan menyesuaikan ruangan yang dipilih. Harga ruangan lain tidak berubah.",12f,muted))
        box.addView(roomSpinner);gap(box,8)
        box.addView(hourly);gap(box,6)
        box.addView(los)
        roomSpinner.onItemSelectedListener=object:android.widget.AdapterView.OnItemSelectedListener{
            override fun onNothingSelected(parent:android.widget.AdapterView<*>?){}
            override fun onItemSelected(parent:android.widget.AdapterView<*>?,view:android.view.View?,position:Int,id:Long){
                loadRoom(position)
            }
        }
        loadRoom(0)

        AlertDialog.Builder(this)
            .setTitle("Kelola Harga Unit PS")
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
            }
            .setNegativeButton("Batal",null)
            .show()
    }
'''
s = s[:start] + replacement + s[end:]

p.write_text(s, encoding="utf-8")
print("Editor harga PS kini memakai pilihan ruangan; hanya tarif ruangan terpilih yang diubah.")
