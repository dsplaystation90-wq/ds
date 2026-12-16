from pathlib import Path
import sys

root=Path(sys.argv[1])
p=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

# Give both Owner and employee a large, direct cash-expense entry on the dashboard.
dash='''        content.addView(top);gap(content,10);content.addView(label(activeShiftSummary(),12f,cyan,true))
'''
cash_btn='''        content.addView(btn("KAS KECIL / UANG KELUAR OPERASIONAL",purple){cashPage()})
'''
if cash_btn.strip() not in s:
    if dash not in s:
        raise SystemExit("Dashboard active-shift summary anchor missing")
    s=s.replace(dash,dash+cash_btn,1)

# Add the same entry at the top of the F&B screen as a second route.
food='    private fun foodPage(){'
if food in s and 'KAS KECIL / UANG KELUAR OPERASIONAL' not in s[s.find(food):s.find(food)+900]:
    s=s.replace(food,food+'\n        content.addView(btn("KAS KECIL / UANG KELUAR OPERASIONAL",purple){cashPage()})',1)

# Make both stages of stock closeout explicit and keep their action buttons visible
# when the soft keyboard is open or the stock form is taller than the display.
s=s.replace('setPositiveButton("PERIKSA SELISIH")','setPositiveButton("LANJUT KE SIMPAN LAPORAN")',1)
s=s.replace('setPositiveButton("SIMPAN & TUTUP SHIFT")','setPositiveButton("SIMPAN LAPORAN & TUTUP SHIFT")',1)
start=s.find('    private fun stockCountBeforeShiftClose(){')
if start<0:
    raise SystemExit("Stock closeout function missing")
end=s.find('\n    private fun ',start+10)
if end<0: end=len(s)
block=s[start:end]
block=block.replace('.setView(ScrollView(this).apply{addView(box)})',
                    '.setView(ScrollView(this).apply{isFillViewport=true;addView(box)})')
block=block.replace('.setView(summary)',
                    '.setView(ScrollView(this).apply{isFillViewport=true;addView(summary)})')
block=block.replace('.setNegativeButton("KEMBALI HITUNG",null).show()',
                    '.setNegativeButton("KEMBALI HITUNG",null).create().apply{setOnShowListener{window?.setSoftInputMode(android.view.WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);window?.setLayout((resources.displayMetrics.widthPixels*0.94f).toInt(),(resources.displayMetrics.heightPixels*0.82f).toInt())}}.show()')
block=block.replace('.setNegativeButton("BATAL",null).show()',
                    '.setNegativeButton("BATAL",null).create().apply{setOnShowListener{window?.setSoftInputMode(android.view.WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);window?.setLayout((resources.displayMetrics.widthPixels*0.94f).toInt(),(resources.displayMetrics.heightPixels*0.82f).toInt())}}.show()')
s=s[:start]+block+s[end:]

p.write_text(s,encoding="utf-8")
print("Added prominent cash-expense access and explicit, resize-safe save-report controls to shift closeout.")
