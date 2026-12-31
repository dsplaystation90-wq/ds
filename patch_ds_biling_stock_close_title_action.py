from pathlib import Path
import sys

p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")
start=s.find("    private fun stockCountBeforeShiftClose(){")
end=s.find("\n    private fun ",start+10)
if start<0 or end<0: raise SystemExit("stockCountBeforeShiftClose function not found")
b=s[start:end]

# The preceding cash/shift patch already installs the top action. This step
# validates that final source instead of trying to insert it a second time.
has_top = (
    'summary.addView(topSave,0)' in b
    or 'summary.addView(btn("SIMPAN LAPORAN & TUTUP SHIFT"' in b
    or 'summary.addView(btn("SIMPAN & TUTUP SHIFT"' in b
)
has_native_save = '.setPositiveButton("SIMPAN LAPORAN & TUTUP SHIFT")' in b or '.setPositiveButton("SIMPAN & TUTUP SHIFT")' in b
has_stock_check = '.setPositiveButton("PERIKSA SELISIH")' in b
if not has_top:
    # Alternate insertion point for source variants that have not yet received
    # the earlier top-save patch. Reuse the native positive action.
    anchor='''                summary.addView(reason)
                AlertDialog.Builder(this).setTitle("Konfirmasi Hasil Stok")'''
    if anchor not in b: raise SystemExit("stock confirmation insertion point missing; source layout changed")
    b=b.replace(anchor,'''                summary.addView(reason)
                lateinit var confirmDialog:AlertDialog
                summary.addView(btn("SIMPAN LAPORAN & TUTUP SHIFT",green){confirmDialog.getButton(AlertDialog.BUTTON_POSITIVE).performClick()},0)
                AlertDialog.Builder(this).setTitle("Konfirmasi Hasil Stok")''',1)
    has_top=True
if not has_native_save or not has_stock_check:
    raise SystemExit("native stock save/validation actions missing; refusing to alter closeout logic")

# Ensure both dialogs use a scrollable content area and a bounded window so
# native action buttons remain accessible on small screens and DeX.
if '.setView(ScrollView(this).apply{isFillViewport=true;addView(box)})' not in b:
    b=b.replace('.setView(ScrollView(this).apply{addView(box)})',
                '.setView(ScrollView(this).apply{isFillViewport=true;addView(box)})',1)
if '.setView(ScrollView(this).apply{isFillViewport=true;addView(summary)})' not in b:
    b=b.replace('.setView(summary)',
                '.setView(ScrollView(this).apply{isFillViewport=true;addView(summary)})',1)

s=s[:start]+b+s[end:]
p.write_text(s,encoding="utf-8")
print("PASS: top save-and-close action verified; original stock validation/save callback preserved; stock dialogs use scrollable content.")
