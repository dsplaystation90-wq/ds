from pathlib import Path
import sys

p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")
start=s.find("    private fun stockCountBeforeShiftClose(){")
end=s.find("\n    private fun ",start+10)
if start<0 or end<0: raise SystemExit("stockCountBeforeShiftClose function not found")
b=s[start:end]

# The previous patch's expected title anchor was wrong. Apply against the
# actual Kotlin emitted by the earlier stock-control step.
old='''                summary.addView(reason)
                AlertDialog.Builder(this).setTitle("Konfirmasi Hasil Stok").setView(summary)
                    .setPositiveButton("SIMPAN & TUTUP SHIFT"){_,_->'''
new='''                summary.addView(reason)
                lateinit var confirmDialog:AlertDialog
                summary.addView(btn("SIMPAN LAPORAN & TUTUP SHIFT",green){confirmDialog.getButton(AlertDialog.BUTTON_POSITIVE).performClick()},0)
                AlertDialog.Builder(this).setTitle("Konfirmasi Hasil Stok").setView(ScrollView(this).apply{isFillViewport=true;addView(summary)})
                    .setPositiveButton("SIMPAN & TUTUP SHIFT"){_,_->'''
if old not in b: raise SystemExit("actual final stock confirmation anchor missing")
b=b.replace(old,new,1)
old2='''.setNegativeButton("KEMBALI HITUNG",null).show()'''
new2='''.setNegativeButton("KEMBALI HITUNG",null).create().also{confirmDialog=it}.apply{setOnShowListener{window?.setSoftInputMode(android.view.WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);window?.setLayout((resources.displayMetrics.widthPixels*0.94f).toInt(),(resources.displayMetrics.heightPixels*0.82f).toInt())}}.show()'''
if old2 not in b: raise SystemExit("actual final stock dialog show anchor missing")
b=b.replace(old2,new2,1)

# Also keep the first physical-count dialog constrained so its native
# PERIKSA SELISIH action stays visible below the scrollable product list.
old3='''.setView(ScrollView(this).apply{addView(box)})'''
new3='''.setView(ScrollView(this).apply{isFillViewport=true;addView(box)})'''
if old3 not in b: raise SystemExit("actual physical stock list anchor missing")
b=b.replace(old3,new3,1)
old4='''.setNegativeButton("BATAL",null).show()'''
new4='''.setNegativeButton("BATAL",null).create().apply{setOnShowListener{window?.setSoftInputMode(android.view.WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);window?.setLayout((resources.displayMetrics.widthPixels*0.94f).toInt(),(resources.displayMetrics.heightPixels*0.82f).toInt())}}.show()'''
if old4 not in b: raise SystemExit("actual physical stock dialog show anchor missing")
b=b.replace(old4,new4,1)

s=s[:start]+b+s[end:]
p.write_text(s,encoding="utf-8")
print("PASS: visible top save button added to actual final stock confirmation; native save callback retained; both stock dialogs resize safely.")
