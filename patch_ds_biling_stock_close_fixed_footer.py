#!/usr/bin/env python3
from pathlib import Path
import sys

p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")
start=s.find("    private fun stockCountBeforeShiftClose(){")
end=s.find("\n    private fun ",start+10)
if start<0 or end<0: raise SystemExit("stockCountBeforeShiftClose() tidak ditemukan")
b=s[start:end]

old='''        AlertDialog.Builder(this).setTitle("STOK FISIK SAAT TUTUP SHIFT")
            .setMessage("Semua bahan wajib dihitung. Harga modal tidak ditampilkan kepada Karyawan.")
            .setView(ScrollView(this).apply{addView(box)})
            .setPositiveButton("PERIKSA SELISIH"){_,_->'''
new='''        lateinit var countDialog:AlertDialog
        val formRoot=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL}
        val stockScroll=ScrollView(this).apply{isFillViewport=true;addView(box)}
        formRoot.addView(stockScroll,LinearLayout.LayoutParams(-1,0,1f))
        formRoot.addView(LinearLayout(this).apply{
            setPadding(12,10,12,10)
            addView(btn("PERIKSA SELISIH",green){countDialog.getButton(AlertDialog.BUTTON_POSITIVE).performClick()},
                LinearLayout.LayoutParams(-1,-2))
        })
        countDialog=AlertDialog.Builder(this).setTitle("STOK FISIK SAAT TUTUP SHIFT")
            .setMessage("Semua bahan wajib dihitung. Harga modal tidak ditampilkan kepada Karyawan.")
            .setView(formRoot)
            .setPositiveButton("PERIKSA SELISIH"){_,_->'''
if b.count(old)!=1: raise SystemExit("Form stok: anchor dialog tidak cocok")
b=b.replace(old,new,1)
old='''.setNegativeButton("BATAL",null).show()
            }.setNegativeButton("BATAL",null).show()'''
new='''.setNegativeButton("BATAL",null).create().also{countDialog=it}.apply{
                setOnShowListener{window?.setLayout((resources.displayMetrics.widthPixels*0.96f).toInt(),(resources.displayMetrics.heightPixels*0.90f).toInt())}
            }.show()
            }.setNegativeButton("BATAL",null).show()'''
# The first dialog chain ends before the outer callback; use the exact boundary instead.
if old not in b:
    old='''.setNegativeButton("BATAL",null).show()
            }.setNegativeButton("BATAL",null).create().also{countDialog=it}.apply{
                setOnShowListener{window?.setLayout((resources.displayMetrics.widthPixels*0.96f).toInt(),(resources.displayMetrics.heightPixels*0.90f).toInt())}
            }.show()'''
    if old not in b: raise SystemExit("Form stok: akhir dialog tidak cocok")
b=b.replace(old,new,1)

# Pin the final save action below the result content, outside its scroll area.
old='''                AlertDialog.Builder(this).setTitle("KONFIRMASI HASIL STOK")
                    .setView(summary).setPositiveButton("SIMPAN & TUTUP SHIFT"){_,_->'''
new='''                lateinit var confirmDialog:AlertDialog
                val resultRoot=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL}
                resultRoot.addView(ScrollView(this).apply{isFillViewport=true;addView(summary)},
                    LinearLayout.LayoutParams(-1,0,1f))
                resultRoot.addView(LinearLayout(this).apply{
                    setPadding(12,10,12,10)
                    addView(btn("SIMPAN LAPORAN & TUTUP SHIFT",green){
                        confirmDialog.getButton(AlertDialog.BUTTON_POSITIVE).performClick()
                    },LinearLayout.LayoutParams(-1,-2))
                })
                confirmDialog=AlertDialog.Builder(this).setTitle("KONFIRMASI HASIL STOK")
                    .setView(resultRoot).setPositiveButton("SIMPAN & TUTUP SHIFT"){_,_->'''
if b.count(old)!=1: raise SystemExit("Konfirmasi stok: anchor dialog tidak cocok")
b=b.replace(old,new,1)
old='''.setNegativeButton("KEMBALI HITUNG",null).show()'''
new='''.setNegativeButton("KEMBALI HITUNG",null).create().also{confirmDialog=it}.apply{
                        setOnShowListener{window?.setLayout((resources.displayMetrics.widthPixels*0.96f).toInt(),(resources.displayMetrics.heightPixels*0.90f).toInt())}
                    }.show()'''
if b.count(old)!=1: raise SystemExit("Konfirmasi stok: akhir dialog tidak cocok")
b=b.replace(old,new,1)

s=s[:start]+b+s[end:]
p.write_text(s,encoding="utf-8")
print("PASS: form stok dan konfirmasi memakai area gulir terpisah; tombol PERIKSA SELISIH dan SIMPAN LAPORAN & TUTUP SHIFT selalu berada di footer tetap.")
