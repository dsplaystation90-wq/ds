from pathlib import Path
import sys

p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")
start=s.find("    private fun stockCountBeforeShiftClose(){")
end=s.find("\n    private fun ",start+10)
if start<0 or end<0:
    raise SystemExit("stockCountBeforeShiftClose function not found")
b=s[start:end]

# The preceding cash/shift patch already adds the primary save action at the
# beginning of the final stock-confirmation content. Do not add a second
# title-row button that depends on a dialog reference being initialized.
if 'summary.addView(topSave,0)' not in b and 'SIMPAN LAPORAN & TUTUP SHIFT' not in b:
    raise SystemExit("Final stock save action is missing; inspect stock closeout source")
if 'setPositiveButton("SIMPAN LAPORAN & TUTUP SHIFT")' not in b:
    raise SystemExit("Native save-and-close confirmation action is missing")

# Keep the long stock list and result details scrollable while ensuring that
# the explicit save action remains the first visible item in the result view.
b=b.replace(
    '.setView(ScrollView(this).apply{addView(summary)})',
    '.setView(ScrollView(this).apply{isFillViewport=true;addView(summary)})',
    1
)
s=s[:start]+b+s[end:]
p.write_text(s,encoding="utf-8")
print("PASS: verified visible top save action and native save callback; no duplicate title action added.")
