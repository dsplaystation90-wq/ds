from pathlib import Path
import sys

p=Path(sys.argv[1])/'remote/src/main/java/id/dsgame/remote/MainActivity.kt'
s=p.read_text()

def replace_once(old,new):
    global s
    if old not in s:
        raise SystemExit("Pola sumber tidak ditemukan; build dihentikan tanpa mengubah fitur.")
    s=s.replace(old,new,1)

replace_once('''        panel("Kontrol Tampilan TV","Atur pesan saat rental dimulai, layar Sleep, serta pengiriman pesan atau gambar ke TV.",listOf("PENGATURAN PESAN SAMBUTAN / TAMPILAN AWAL" to {welcomeSettings()},"KIRIM PESAN KE SEMUA TV" to {broadcastMessage()},"KIRIM GAMBAR KE TV TERTENTU" to {sendImageSettings()},"KONTROL TV (Timer, Kunci, Sleep, Hapus Pesan)" to {chooseTvForControl()},"KELOLA NAMA, IP & UNIT TV" to {addTv()}))''',
'''        panel("Kontrol Tampilan TV","Atur pesan saat rental dimulai, layar Sleep, serta pengiriman pesan atau gambar ke TV.",listOf("PENGATURAN PESAN SAMBUTAN / TAMPILAN AWAL" to {welcomeSettings()},"KIRIM PESAN KE SEMUA TV" to {broadcastMessage()},"KIRIM GAMBAR KE TV TERTENTU" to {sendImageSettings()},"KONTROL TV (Timer, Kunci, Sleep, Hapus Pesan)" to {chooseTvForControl()},"KELOLA DAFTAR TV (NAMA, IP, PORT & UNIT PS)" to {openReportPagePopup("KELOLA DAFTAR TV"){tvManagementPage()}}))''')
replace_once('''        panel("F&B dan Stok","Kelola menu, harga jual, bahan, dan persediaan F&B.",listOf("KELOLA PRODUK F&B" to {openReportPagePopup("KELOLA PRODUK F&B"){productEditor()}}))''',
'''        panel("F&B dan Stok","Kelola menu, harga jual, bahan, dan persediaan F&B.",listOf("KELOLA PRODUK F&B (TAMBAH / EDIT / HAPUS)" to {tab="F&B";render()}))''')

old='''    private fun restoreBackupJson(json:String){
        val root=org.json.JSONObject(json)
        if(root.optString("app")!="DS_BILING")throw IllegalArgumentException("File bukan backup DS BILING")
        val values=root.getJSONObject("values")
        val edit=prefs.edit().clear()
        val keys=values.keys()
        while(keys.hasNext()){
            val key=keys.next()
            val row=values.getJSONObject(key)
            when(row.optString("type")){
                "string"->edit.putString(key,row.optString("value",""))
                "boolean"->edit.putBoolean(key,row.optBoolean("value",false))
                "int"->edit.putInt(key,row.optInt("value",0))
                "long"->edit.putLong(key,row.optLong("value",0L))
                "float"->edit.putFloat(key,row.optDouble("value",0.0).toFloat())
                "set"->{
                    val array=row.optJSONArray("value")?:org.json.JSONArray()
                    val set=mutableSetOf<String>()
                    for(i in 0 until array.length())set.add(array.optString(i))
                    edit.putStringSet(key,set)
                }
            }
        }
        edit.apply()
    }'''
new='''    private fun restoreBackupJson(json:String){
        // Validate the complete backup before clearing any local preferences.
        val root=org.json.JSONObject(json)
        if(root.optString("app")!="DS_BILING")throw IllegalArgumentException("File bukan backup DS BILING")
        if(root.optInt("schema",-1)!=1)throw IllegalArgumentException("Versi backup tidak didukung. Data saat ini tidak diubah.")
        val values=root.optJSONObject("values")?:throw IllegalArgumentException("Isi backup tidak lengkap. Data saat ini tidak diubah.")
        listOf("names","ips","ports","mins","ps_units").forEach{if(!values.has(it))throw IllegalArgumentException("Backup tidak lengkap: $it. Data saat ini tidak diubah.")}
        val parsed=mutableMapOf<String,Any>()
        val keys=values.keys()
        while(keys.hasNext()){
            val key=keys.next()
            if(key.isBlank())throw IllegalArgumentException("Nama data backup kosong")
            val row=values.optJSONObject(key)?:throw IllegalArgumentException("Format backup rusak: $key")
            if(!row.has("value"))throw IllegalArgumentException("Nilai backup hilang: $key")
            when(row.optString("type")){
                "string"->{if(row.isNull("value"))throw IllegalArgumentException("Teks backup tidak valid: $key");parsed[key]=row.getString("value")}
                "boolean"->{val v=row.get("value");if(v !is Boolean)throw IllegalArgumentException("Boolean backup tidak valid: $key");parsed[key]=v}
                "int"->{val v=row.get("value");if(v !is Number||v.toLong() !in Int.MIN_VALUE.toLong()..Int.MAX_VALUE.toLong())throw IllegalArgumentException("Angka backup tidak valid: $key");parsed[key]=v.toInt()}
                "long"->{val v=row.get("value");if(v !is Number)throw IllegalArgumentException("Angka backup tidak valid: $key");parsed[key]=v.toLong()}
                "float"->{val v=row.get("value");if(v !is Number||!v.toDouble().isFinite())throw IllegalArgumentException("Angka backup tidak valid: $key");parsed[key]=v.toFloat()}
                "set"->{val a=row.optJSONArray("value")?:throw IllegalArgumentException("Daftar backup tidak valid: $key");val set=mutableSetOf<String>();for(i in 0 until a.length()){val v=a.get(i);if(v !is String)throw IllegalArgumentException("Isi daftar tidak valid: $key");set.add(v)};parsed[key]=set}
                else->throw IllegalArgumentException("Tipe backup tidak dikenal: $key")
            }
        }
        // Keep the current data as a local recovery copy before replacing it.
        writeAutoBackup()
        val edit=prefs.edit().clear()
        parsed.forEach{(key,value)->when(value){
            is String->edit.putString(key,value)
            is Boolean->edit.putBoolean(key,value)
            is Int->edit.putInt(key,value)
            is Long->edit.putLong(key,value)
            is Float->edit.putFloat(key,value)
            is Set<*>->edit.putStringSet(key,value.filterIsInstance<String>().toMutableSet())
        }}
        if(!edit.commit())throw IllegalStateException("Gagal menyimpan pemulihan backup")
    }'''
replace_once(old,new)

helpers='''    private fun addPsUnit(){
        if(role!="Owner")return
        val name=field("Nama unit PS (contoh PS3 Unit 2)")
        val fields=listOf(
            field("Reguler - harga per jam (Rp)","0",true),field("Reguler - LOS per menit (Rp)","0",true),
            field("VIP - harga per jam (Rp)","0",true),field("VIP - LOS per menit (Rp)","0",true),
            field("VVIP AC - harga per jam (Rp)","0",true),field("VVIP AC - LOS per menit (Rp)","0",true),
            field("VVIP Non-AC - harga per jam (Rp)","0",true),field("VVIP Non-AC - LOS per menit (Rp)","0",true),
            field("Paket Hemat PS3/PS4 - harga per jam (Rp)","0",true),field("Paket Hemat PS3/PS4 - LOS per menit (Rp)","0",true))
        val box=dialogColumn();box.addView(name);fields.forEach{box.addView(it);gap(box,5)}
        AlertDialog.Builder(this).setTitle("Tambah Unit PS").setView(ScrollView(this).apply{addView(box)})
            .setPositiveButton("SIMPAN UNIT"){_,_->
                val nm=name.text.toString().trim();val v=fields.map{it.text.toString().toIntOrNull()?:0}
                val economy=nm.uppercase(Locale.ROOT).let{it.contains("PS3")||it.contains("PS4")}
                if(nm.isBlank()||v.take(8).any{it<=0}||(economy&&v.drop(8).any{it<=0})){Toast.makeText(this,"Nama dan tarif wajib diisi lebih dari nol. PS3/PS4 juga wajib mengisi Paket Hemat.",Toast.LENGTH_LONG).show();return@setPositiveButton}
                val rows=psUnits();if(rows.any{it.name.equals(nm,true)}){Toast.makeText(this,"Nama unit sudah digunakan",Toast.LENGTH_LONG).show();return@setPositiveButton}
                val prefix=when{nm.uppercase(Locale.ROOT).contains("PS3")->"PS3";nm.uppercase(Locale.ROOT).contains("PS4")->"PS4";nm.uppercase(Locale.ROOT).contains("PS5")->"PS5";else->"PS"}
                var n=1;var id="$prefix-$n";while(rows.any{it.id==id}){n++;id="$prefix-$n"}
                rows.add(PsUnit(id,nm,v[0],v[1],v[2],v[3],v[4],v[5]));savePsUnits(rows)
                val e=prefs.edit()
                for(room in 0..3){e.putInt("ps_room_hourly_${room}_$id",v[room*2]);e.putInt("ps_room_los_${room}_$id",v[room*2+1])}
                e.putInt("ps_vvip_ac_hourly_$id",v[4]).putInt("ps_vvip_ac_los_$id",v[5]).putInt("ps_vvip_nonac_hourly_$id",v[6]).putInt("ps_vvip_nonac_los_$id",v[7])
                if(economy)e.putInt("ps_room_hourly_4_$id",v[8]).putInt("ps_room_los_4_$id",v[9])
                e.apply();Toast.makeText(this,"Unit $nm berhasil ditambahkan",Toast.LENGTH_LONG).show();psUnitSettings()
            }.setNegativeButton("BATAL",null).show()
    }
    private fun editPsUnitName(old:PsUnit){
        val input=field("Nama unit PS",old.name)
        AlertDialog.Builder(this).setTitle("Edit Nama Unit").setView(input).setPositiveButton("SIMPAN"){_,_->
            val nm=input.text.toString().trim();val rows=psUnits();val idx=rows.indexOfFirst{it.id==old.id}
            if(nm.isBlank()||rows.any{it.id!=old.id&&it.name.equals(nm,true)}){Toast.makeText(this,"Nama kosong atau sudah digunakan",Toast.LENGTH_LONG).show();return@setPositiveButton}
            if(idx>=0){rows[idx]=rows[idx].copy(name=nm);savePsUnits(rows);Toast.makeText(this,"Nama diperbarui; ID dan harga tetap",Toast.LENGTH_LONG).show();psUnitSettings()}
        }.setNegativeButton("BATAL",null).show()
    }
    private fun deletePsUnit(unit:PsUnit){
        val assignments=tvUnitAssignments()
        val assigned=names().indices.any{i->val raw=assignments.getOrElse(i){""};raw.isBlank()||unit.id in raw.split(",")}
        if(assigned){Toast.makeText(this,"Unit masih terhubung atau masih menjadi pilihan default TV. Atur unit TV terlebih dahulu sebelum menghapus.",Toast.LENGTH_LONG).show();return}
        AlertDialog.Builder(this).setTitle("Hapus ${unit.name}?")
            .setMessage("Unit dihapus dari daftar aktif. Riwayat transaksi dan struk lama tidak dihapus.")
            .setNegativeButton("BATAL",null).setPositiveButton("HAPUS"){_,_->
                val rows=psUnits();rows.removeAll{it.id==unit.id};savePsUnits(rows)
                val e=prefs.edit();for(room in 0..4){e.remove("ps_room_hourly_${room}_${unit.id}");e.remove("ps_room_los_${room}_${unit.id}")}
                listOf("ps_vvip_ac_hourly_","ps_vvip_ac_los_","ps_vvip_nonac_hourly_","ps_vvip_nonac_los_").forEach{e.remove(it+unit.id)};e.apply()
                Toast.makeText(this,"Unit dihapus; riwayat transaksi tetap ada",Toast.LENGTH_LONG).show();psUnitSettings()
            }.show()
    }
    private fun tvManagementPage(){
        if(role!="Owner"){content.addView(label("Menu ini khusus Owner",13f,red,true));return}
        title("KELOLA DAFTAR TV","Edit identitas TV dan unit PS yang terhubung. TV tidak dihapus agar riwayat dan indeks timer tidak bergeser.")
        content.addView(btn("+ TAMBAH TV BARU",green){addTv()})
        names().indices.forEach{i->
            val c=card();c.addView(label(names().getOrElse(i){"TV ${i+1}"},15f,cyan,true))
            c.addView(label("IP: ${ips().getOrElse(i){""}}  •  Port: ${ports().getOrElse(i){"8765"}}",12f,muted))
            c.addView(label("Unit PS: "+assignedUnits(i).joinToString(", "){it.name}.ifBlank{"Belum dipilih / semua unit"},12f,white))
            c.addView(btn("EDIT NAMA / IP / PORT",blue){tvSettings(i)})
            c.addView(btn("ATUR UNIT PS TV",purple){editTvUnitAssignment(i)})
            content.addView(c);gap(content,8)
        }
    }
    private fun editTvUnitAssignment(i:Int){
        val units=psUnits();if(units.isEmpty()){Toast.makeText(this,"Tambahkan unit PS terlebih dahulu",Toast.LENGTH_SHORT).show();return}
        val selected=assignedUnits(i).map{it.id}.toSet()
        val checks=units.map{u->CheckBox(this).apply{text=u.name;setTextColor(white);isChecked=u.id in selected}}
        val box=dialogColumn();box.addView(label("Pilih unit PS untuk ${names().getOrElse(i){"TV ${i+1}"}}",13f,muted));checks.forEach{box.addView(it)}
        AlertDialog.Builder(this).setTitle("Unit PS TV").setView(ScrollView(this).apply{addView(box)})
            .setPositiveButton("SIMPAN"){_,_->saveTvAssignments(i,units.filterIndexed{idx,_->checks[idx].isChecked}.map{it.id}.toSet());openReportPagePopup("KELOLA DAFTAR TV"){tvManagementPage()}}
            .setNegativeButton("BATAL",null).show()
    }

'''
marker='''    private fun psUnitSettings(){'''
if marker not in s: raise SystemExit("Titik sisip pengelola unit tidak ditemukan")
s=s.replace(marker,helpers+marker,1)
replace_once('''    private fun psUnitSettings(){
        val box=dialogColumn()
        box.addView(label("PENGATURAN HARGA UNIT PS PER JENIS RUANGAN",14f,cyan,true))''',
'''    private fun psUnitSettings(){
        if(role!="Owner"){Toast.makeText(this,"Menu ini khusus Owner",Toast.LENGTH_SHORT).show();return}
        val box=dialogColumn()
        box.addView(label("PENGELOLAAN UNIT PS DAN HARGA",14f,cyan,true))
        box.addView(label("Tambah unit, ubah nama tanpa mengubah ID/harga, atau hapus unit yang tidak dipakai TV. Riwayat lama tetap tersimpan.",12f,muted))
        box.addView(btn("+ TAMBAH UNIT PS",green){addPsUnit()})
        box.addView(label("PENGATURAN HARGA UNIT PS PER JENIS RUANGAN",14f,cyan,true))''')
replace_once('''            card.addView(btn("EDIT HARGA "+unit.name,blue){editRoomRates(unit)})
            box.addView(card);gap(box,10)''',
'''            card.addView(btn("EDIT NAMA UNIT",panel){editPsUnitName(unit)})
            card.addView(btn("EDIT SEMUA HARGA",blue){editRoomRates(unit)})
            card.addView(btn("HAPUS UNIT",red){deletePsUnit(unit)})
            box.addView(card);gap(box,10)''')
replace_once('''        panel("Kontrol Tampilan TV","Atur pesan saat rental dimulai, layar Sleep, serta pengiriman pesan atau gambar ke TV.",listOf("PENGATURAN PESAN SAMBUTAN / TAMPILAN AWAL" to {welcomeSettings()},"KIRIM PESAN KE SEMUA TV" to {broadcastMessage()},"KIRIM GAMBAR KE TV TERTENTU" to {sendImageSettings()},"KONTROL TV (Timer, Kunci, Sleep, Hapus Pesan)" to {chooseTvForControl()},"KELOLA DAFTAR TV (NAMA, IP, PORT & UNIT PS)" to {openReportPagePopup("KELOLA DAFTAR TV"){tvManagementPage()}}))''',
'''        panel("Kontrol Tampilan TV","Atur pesan saat rental dimulai, layar Sleep, serta pengiriman pesan atau gambar ke TV.",listOf("PENGATURAN PESAN SAMBUTAN / TAMPILAN AWAL" to {welcomeSettings()},"KIRIM PESAN KE SEMUA TV" to {broadcastMessage()},"KIRIM GAMBAR KE TV TERTENTU" to {sendImageSettings()},"KONTROL TV (Timer, Kunci, Sleep, Hapus Pesan)" to {chooseTvForControl()},"KELOLA DAFTAR TV (NAMA, IP, PORT & UNIT PS)" to {openReportPagePopup("KELOLA DAFTAR TV"){tvManagementPage()}}))''') if False else None

# Validate and improve add-TV input before it is appended to the saved indexed TV arrays.
replace_once('''        AlertDialog.Builder(this).setTitle("Tambah TV").setView(box).setPositiveButton("Simpan"){_,_->val a=names();val b=ips();val c=ports();val d=mins();a.add(n.text.toString().ifBlank{"TV ${a.size+1}"});b.add(ip.text.toString());c.add(p.text.toString());d.add("60");saveTvs(a,b,c,d);render()}.setNegativeButton("Batal",null).show()''',
'''        AlertDialog.Builder(this).setTitle("Tambah TV").setView(box).setPositiveButton("Simpan"){_,_->
            val a=names();val b=ips();val c=ports();val d=mins();val nm=n.text.toString().trim().ifBlank{"TV ${a.size+1}"};val address=ip.text.toString().trim();val port=p.text.toString().toIntOrNull()
            if(port==null||port !in 1..65535){Toast.makeText(this,"Port harus angka 1 sampai 65535",Toast.LENGTH_LONG).show();return@setPositiveButton}
            if(address.isNotBlank()&&!address.matches(Regex("^(?:(?:25[0-5]|2[0-4][0-9]|1?[0-9]?[0-9])[.]){3}(?:25[0-5]|2[0-4][0-9]|1?[0-9]?[0-9])$"))){Toast.makeText(this,"Format IP tidak valid",Toast.LENGTH_LONG).show();return@setPositiveButton}
            if(a.any{it.equals(nm,true)}){Toast.makeText(this,"Nama TV sudah digunakan",Toast.LENGTH_LONG).show();return@setPositiveButton}
            a.add(nm);b.add(address);c.add(port.toString());d.add("60");saveTvs(a,b,c,d);Toast.makeText(this,"TV berhasil ditambahkan",Toast.LENGTH_SHORT).show();openReportPagePopup("KELOLA DAFTAR TV"){tvManagementPage()}
        }.setNegativeButton("Batal",null).show()''')

p.write_text(s)
print("settings repair applied")
