#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1])
p = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text(encoding="utf-8")

# Add the stock-addition dialog once. This keeps stock updates additive and auditable.
if "private fun fnbAddStockPopup()" not in s:
    marker = "    private fun fnbStockCountPage(){"
    if marker not in s:
        raise SystemExit("Tidak menemukan fungsi fnbStockCountPage()")
    helper = r'''    private fun fnbAddStockPopup(){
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
        AlertDialog.Builder(this).setTitle("TAMBAHKAN STOK F&B")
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
                        if(added<=0 || reason.isBlank()){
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
                        prefs.edit().putString("last_stock_update_employee",user)
                            .putLong("last_stock_update_at",System.currentTimeMillis()).apply()
                        Toast.makeText(this,"Berhasil tambah "+added+" sachet "+old.name+
                            ". Stok sekarang "+updated+". Dicatat atas nama "+user,Toast.LENGTH_LONG).show()
                        tab="F&B"
                        render()
                    }.setNegativeButton("BATAL",null).show()
            }.setNegativeButton("TUTUP",null).show()
    }

'''
    s = s.replace(marker, helper + marker, 1)

# Route the F&B stock button to the popup and keep the Owner audit shortcut.
old = 'btn("UPDATE STOK F&B",blue){fnbStockCountPage()}'
new = 'btn("UPDATE STOK F&B",blue){fnbAddStockPopup()}'
if old in s:
    s = s.replace(old, new, 1)
elif new not in s and 'btn("UPDATE STOK BAHAN (SACHET)",blue){fnbStockCountPage()}' not in s:
    raise SystemExit("Tombol UPDATE STOK F&B tidak ditemukan")
if 'btn("UPDATE STOK BAHAN (SACHET)",blue){fnbStockCountPage()}' in s:
    s = s.replace('btn("UPDATE STOK BAHAN (SACHET)",blue){fnbStockCountPage()}', new, 1)

if 'btn("RIWAYAT UPDATE STOK KARYAWAN",purple){stockAuditPage()}' not in s:
    anchor = 'content.addView(btn("UPDATE STOK F&B",blue){fnbAddStockPopup()})'
    if anchor in s:
        s = s.replace(anchor, anchor + '\n        if(role=="Owner")content.addView(btn("RIWAYAT UPDATE STOK KARYAWAN",purple){stockAuditPage()})', 1)

p.write_text(s, encoding="utf-8")
print("Perbaikan stok F&B: popup tambah stok dan jejak audit terpasang.")
