#!/usr/bin/env python3
from pathlib import Path
import sys

p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")
start=s.find("    private fun stockCountBeforeShiftClose(){")
end=s.find("\n    private fun ",start+10)
if start<0: raise SystemExit("stockCountBeforeShiftClose() tidak ditemukan")
if end<0: end=len(s)
b=s[start:end]

# Keep the stock list scrollable, but constrain both dialogs to the visible screen.
# AlertDialog's native positive/negative action row then remains outside the scroll area.
b=b.replace(
    '.setView(ScrollView(this).apply{addView(box)})',
    '.setView(ScrollView(this).apply{isFillViewport=true;addView(box)})',
    1
)
b=b.replace(
    '.setView(summary)',
    '.setView(ScrollView(this).apply{isFillViewport=true;addView(summary)})',
    1
)

old1='.setNegativeButton("BATAL",null).show()'
new1='.setNegativeButton("BATAL",null).create().apply{setOnShowListener{getButton(AlertDialog.BUTTON_POSITIVE)?.apply{visibility=android.view.View.VISIBLE;isEnabled=true;text="SIMPAN & TUTUP SHIFT"};getButton(AlertDialog.BUTTON_NEGATIVE)?.visibility=android.view.View.VISIBLE;window?.setSoftInputMode(android.view.WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);window?.setLayout((resources.displayMetrics.widthPixels*0.96f).toInt(),(resources.displayMetrics.heightPixels*0.78f).toInt())}}.show()'
old2='.setNegativeButton("KEMBALI HITUNG",null).show()'
new2='.setNegativeButton("KEMBALI HITUNG",null).create().apply{setOnShowListener{window?.setSoftInputMode(android.view.WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);window?.setLayout((resources.displayMetrics.widthPixels*0.96f).toInt(),(resources.displayMetrics.heightPixels*0.78f).toInt())}}.show()'

if old1 not in b: raise SystemExit("Dialog hitung stok: tombol BATAL tidak ditemukan")
if old2 not in b: raise SystemExit("Dialog konfirmasi: tombol KEMBALI HITUNG tidak ditemukan")
b=b.replace(old1,new1,1).replace(old2,new2,1)

s=s[:start]+b+s[end:]
p.write_text(s,encoding="utf-8")
print("PASS: kedua dialog tutup shift dibatasi 78% tinggi layar; daftar stok/rincian tetap scrollable dan tombol aksi native tetap terlihat di bawah.")
