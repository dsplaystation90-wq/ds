#!/usr/bin/env python3
from pathlib import Path
import sys

root=Path(sys.argv[1])
p=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

# Put the cashier tools and shift close controls on the main dashboard,
# where both Owner and Karyawan can find them without navigating elsewhere.
anchor='''        content.addView(top);gap(content,10);content.addView(label(activeShiftSummary(),12f,cyan,true))
'''
replacement='''        content.addView(top);gap(content,10);content.addView(label(activeShiftSummary(),12f,cyan,true))
        if(role=="Owner" || role=="Karyawan"){
            val shiftActions=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
            shiftActions.addView(btn("KAS KECIL",purple){cashPage()},LinearLayout.LayoutParams(0,-2,1f))
            shiftActions.addView(btn("TUTUP SHIFT",red){closeShift()},LinearLayout.LayoutParams(0,-2,1f))
            content.addView(shiftActions);gap(content,8)
        }
'''
if anchor not in s:
    raise SystemExit("Dashboard shift summary anchor not found; no changes made")
if 'btn("KAS KECIL",purple){cashPage()}' not in s:
    s=s.replace(anchor,replacement,1)

# Add a second, clearly labeled entry under Owner Settings as a fallback.
settings_anchor='''        panel("F&B dan Stok","Kelola menu, harga jual, bahan, dan persediaan F&B.",listOf("KELOLA PRODUK F&B" to {openReportPagePopup("KELOLA PRODUK F&B"){productEditor()}}))
'''
settings_replacement=settings_anchor+'''        panel("Kas Kecil & Tutup Shift","Catat uang keluar, belanja bahan, pemakaian internal, dan tutup shift.",listOf("BUKA KAS KECIL" to {cashPage()},"TUTUP SHIFT SEKARANG" to {closeShift()}))
'''
if settings_anchor in s and 'panel("Kas Kecil & Tutup Shift"' not in s:
    s=s.replace(settings_anchor,settings_replacement,1)

p.write_text(s,encoding="utf-8")
print("Dashboard now exposes CASH and CLOSE SHIFT controls to Owner and Karyawan; Owner Settings has fallback access.")
