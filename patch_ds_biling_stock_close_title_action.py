from pathlib import Path
import sys

p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")
start=s.find("    private fun stockCountBeforeShiftClose(){")
end=s.find("\n    private fun ", start+10)
if start<0 or end<0: raise SystemExit("stockCountBeforeShiftClose function not found")
b=s[start:end]

old='''        AlertDialog.Builder(this).setTitle("Stok Fisik Saat Tutup Shift")
            .setMessage("Semua produk wajib dihitung sebelum shift ditutup.")'''
new='''        lateinit var stockDialog:AlertDialog
        val stockTitle=LinearLayout(this).apply{
            orientation=LinearLayout.HORIZONTAL
            gravity=android.view.Gravity.CENTER_VERTICAL
            setPadding(22,12,12,12)
            addView(label("Stok Fisik Saat Tutup Shift",17f,white,true),LinearLayout.LayoutParams(0,android.view.ViewGroup.LayoutParams.WRAP_CONTENT,1f))
            addView(btn("SIMPAN LAPORAN & TUTUP SHIFT",green){stockDialog.getButton(AlertDialog.BUTTON_POSITIVE).performClick()})
        }
        AlertDialog.Builder(this).setCustomTitle(stockTitle)
            .setMessage("Semua produk wajib dihitung sebelum shift ditutup.")'''
if old not in b: raise SystemExit("first stock dialog title anchor missing")
b=b.replace(old,new,1)
old='''.setNegativeButton("BATAL",null).show()
'''
new='''.setNegativeButton("BATAL",null).create().also{stockDialog=it}.apply{
                setOnShowListener{
                    window?.setSoftInputMode(android.view.WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE)
                    window?.setLayout((resources.displayMetrics.widthPixels*0.96f).toInt(),android.view.WindowManager.LayoutParams.WRAP_CONTENT)
                }
            }.show()
'''
if old not in b: raise SystemExit("first stock dialog show anchor missing")
b=b.replace(old,new,1)

# The final confirmation also gets the requested action in the title row.
old='''                lateinit var confirmDialog:AlertDialog
                val topSave=btn("SIMPAN LAPORAN & TUTUP SHIFT",green){confirmDialog.getButton(AlertDialog.BUTTON_POSITIVE).performClick()}
                summary.addView(topSave,0)
                AlertDialog.Builder(this).setTitle("Konfirmasi Hasil Stok").setView(ScrollView(this).apply{isFillViewport=true;addView(summary)})'''
new='''                lateinit var confirmDialog:AlertDialog
                val confirmTitle=LinearLayout(this).apply{
                    orientation=LinearLayout.HORIZONTAL
                    gravity=android.view.Gravity.CENTER_VERTICAL
                    setPadding(22,12,12,12)
                    addView(label("Stok Fisik Saat Tutup Shift",17f,white,true),LinearLayout.LayoutParams(0,android.view.ViewGroup.LayoutParams.WRAP_CONTENT,1f))
                    addView(btn("SIMPAN LAPORAN & TUTUP SHIFT",green){confirmDialog.getButton(AlertDialog.BUTTON_POSITIVE).performClick()})
                }
                AlertDialog.Builder(this).setCustomTitle(confirmTitle).setView(ScrollView(this).apply{isFillViewport=true;addView(summary)})'''
if old not in b: raise SystemExit("final confirmation title anchor missing")
b=b.replace(old,new,1)

s=s[:start]+b+s[end:]
p.write_text(s,encoding="utf-8")
print("Tombol SIMPAN LAPORAN & TUTUP SHIFT dipasang di kanan judul pada form stok dan konfirmasi akhir.")
