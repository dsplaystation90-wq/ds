#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1])
p = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text(encoding="utf-8")

# The stock UI is now opened through the BAHAN & STOK popup. Keep the
# additive stock helper available, but do not depend on a legacy button label.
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
            .setItems(names){_,which->editFnbIngredientStock(ingredients[which])}
            .setNegativeButton("TUTUP",null).show()
    }

'''
    s = s.replace(marker, helper + marker, 1)

# No legacy UPDATE STOK button exists in the current F&B screen.
# Do not fail the workflow when the screen uses the newer BAHAN & STOK entry.
p.write_text(s, encoding="utf-8")
print("F&B stock update patch compatible with current BAHAN & STOK screen.")
