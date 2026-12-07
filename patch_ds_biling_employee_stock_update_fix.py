#!/usr/bin/env python3
from pathlib import Path
import re,sys

p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

# Replace the inventory count screen with an explicitly shared Owner/Employee flow.
start=s.find("    private fun fnbAddStockPopup(){
        if(role!="Owner" && role!="Karyawan"){
            Toast.makeText(this,"Silakan login sebagai Owner atau Karyawan",Toast.LENGTH_LONG).show()
            return
        }
        val ingredients=fnbIngredients()
        if(ingredients.isEmpty()){
            Toast.makeText(this,"Belum ada bahan F&B. Minta Owner menambahkan bahan dahulu.",Toast.LENGTH_LONG).show()
            return
        }
        val names=ingredients.map{it.name+" • stok "+it.stock+" sachet"}.toTypedArray()
        AlertDialog.Builder(this)
            .setTitle("TAMBAHKAN STOK F&B")
            .setItems(names){_,which->
                val selected=ingredients[which]
                val amount=field("Jumlah stok masuk (sachet)","",true)
                val note=field("Catatan (contoh: pembelian stok baru)")
                val box=dialogColumn()
                box.addView(label(selected.name,16f,white,true))
                box.addView(label("Stok saat ini: "+selected.stock+" sachet",12f,muted))
                gap(box,7);box.addView(amount);gap(box,7);box.addView(note)
                AlertDialog.Builder(this).setTitle("Tambah "+selected.name).setView(box)
                    .setPositiveButton("SIMPAN"){_,_->
                        val added=amount.text.toString().trim().toIntOrNull()?:0
                        val reason=note.text.toString().trim()
                        if(added<=0||reason.isBlank()){
                            Toast.makeText(this,"Isi jumlah stok masuk dan catatan",Toast.LENGTH_LONG).show()
                            return@setPositiveButton
                        }
                        val latest=fnbIngredients().toMutableList()
                        val idx=latest.indexOfFirst{it.name==selected.name}
                        if(idx<0){
                            Toast.makeText(this,"Bahan tidak ditemukan, muat ulang menu",Toast.LENGTH_LONG).show()
                            return@setPositiveButton
                        }
                        val old=latest[idx]
                        val updated=old.stock+added
                        latest[idx]=old.copy(stock=updated)
                        saveFnbIngredients(latest)
                        stockAuditAdd(user,old.name,old.stock,updated,old.cost,reason)
                        prefs.edit().putString("last_stock_update_employee",user).putLong("last_stock_update_at",System.currentTimeMillis()).apply()
                        Toast.makeText(this,"Berhasil tambah "+added+" sachet "+old.name+". Stok sekarang "+updated+". Dicatat atas nama "+user,Toast.LENGTH_LONG).show()
                        tab="F&B"
                        render()
                    }.setNegativeButton("BATAL",null).show()
            }
            .setNegativeButton("TUTUP",null)
            .show()
    }

    private fun fnbStockCountPage(){")
if start < 0:
    raise SystemExit("fnbStockCountPage() not found")
m=re.search(r"\n    private fun [A-Za-z0-9_]+\(", s[start+10:])
if not m:
    raise SystemExit("Could not locate end of fnbStockCountPage()")
end=start+10+m.start()
new=r'''    private fun fnbStockCountPage(){
        if(role!="Owner" && role!="Karyawan"){
            Toast.makeText(this,"Silakan login sebagai Owner atau Karyawan",Toast.LENGTH_LONG).show()
            return
        }
        title("UPDATE STOK F&B","Bisa dilakukan Owner maupun Karyawan. Nama petugas dan perubahan stok dicatat otomatis.")
        val before=fnbIngredients()
        if(before.isEmpty()){
            content.addView(label("Belum ada data bahan. Minta Owner menambahkan daftar bahan terlebih dahulu.",13f,muted))
            content.addView(btn("KEMBALI",panel){tab="F&B";render()})
            return
        }
        val fields=before.map{it to field("Jumlah fisik (sachet)",it.stock.toString(),true)}
        fields.forEach{(ing,input)->
            val c=card()
            c.addView(label(ing.name,15f,white,true))
            c.addView(label("Stok tercatat: "+ing.stock+" sachet",12f,muted))
            c.addView(input)
            content.addView(c)
        }
        val reason=field("Catatan update (wajib diisi)")
        content.addView(reason)
        content.addView(btn("SIMPAN UPDATE STOK",green){
            val values=fields.map{it.second.text.toString().trim().toIntOrNull()}
            if(values.any{it==null || it<0}){
                Toast.makeText(this,"Isi semua stok dengan angka 0 atau lebih",Toast.LENGTH_LONG).show()
                return@btn
            }
            val note=reason.text.toString().trim()
            if(note.isBlank()){
                reason.error="Catatan update wajib diisi"
                return@btn
            }
            val latest=fnbIngredients().toMutableList()
            var changed=0
            fields.forEachIndexed{i,pair->
                val idx=latest.indexOfFirst{it.name==pair.first.name}
                if(idx>=0){
                    val old=latest[idx]
                    val actual=values[i]!!
                    if(actual!=old.stock){
                        stockAuditAdd(user,old.name,old.stock,actual,old.cost,note)
                        changed++
                    }
                    latest[idx]=old.copy(stock=actual)
                }
            }
            saveFnbIngredients(latest)
            val savedAt=System.currentTimeMillis()
            prefs.edit()
                .putString("last_stock_update_employee",user)
                .putLong("last_stock_update_at",savedAt)
                .apply()
            Toast.makeText(this,"Update stok berhasil disimpan oleh "+user+". Perubahan: "+changed+" bahan.",Toast.LENGTH_LONG).show()
            tab="F&B"
            render()
        })
        content.addView(btn("BATAL / KEMBALI",panel){tab="F&B";render()})
    }
'''
s=s[:start]+new+s[end:]

# Make the employee entry obvious, and expose the audit log to Owner on the F&B page.
button='''        content.addView(btn("UPDATE STOK BAHAN (SACHET)",blue){fnbStockCountPage()})'''
replacement='''        content.addView(btn("UPDATE STOK F&B",blue){fnbAddStockPopup()})
        if(role=="Owner")content.addView(btn("RIWAYAT UPDATE STOK KARYAWAN",purple){stockAuditPage()})'''
if button in s:
    s=s.replace(button,replacement,1)
elif 'btn("UPDATE STOK F&B",blue){fnbStockCountPage()}' not in s:
    raise SystemExit("F&B stock update button not found")

p.write_text(s,encoding="utf-8")
print("Employee and Owner stock update enabled; audit trail and Owner history shortcut repaired")
