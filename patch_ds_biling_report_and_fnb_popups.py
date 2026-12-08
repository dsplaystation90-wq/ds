#!/usr/bin/env python3
from pathlib import Path
import re,sys

p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

# Open existing long report screens in scrollable dialogs, preserving their
# original functions and their existing buttons/actions.
helper=r'''
    private fun openReportPagePopup(popupTitle:String, page:()->Unit){
        val previousContent=content
        val popupContent=LinearLayout(this).apply{
            orientation=LinearLayout.VERTICAL
            setPadding(16,8,16,12)
        }
        content=popupContent
        try{page()}finally{content=previousContent}
        val scroll=ScrollView(this).apply{addView(popupContent)}
        AlertDialog.Builder(this).setTitle(popupTitle).setView(scroll)
            .setPositiveButton("TUTUP",null).show()
    }
'''
if "private fun openReportPagePopup(" not in s:
    marker="    private fun reportsPage(){"
    if marker not in s: raise SystemExit("reportsPage() not found")
    s=s.replace(marker,helper+"\n"+marker,1)

# Change only navigation calls inside the main PS report page. Keep the
# existing destination functions intact, including delete/edit permissions.
start=s.find("    private fun reportsPage(){")
if start<0: raise SystemExit("reportsPage() not found")
m=re.search(r'    private fun reportsPage\(\)\s*\{.*?\n    \}',s[start:],re.S)
if not m: raise SystemExit("Cannot isolate reportsPage()")
a=start+m.start(); b=start+m.end()
page=s[a:b]
routes={
    "stockAuditPage()":'openReportPagePopup("AUDIT STOK F&B"){stockAuditPage()}',
    "psTransactionDetailsPage()":'openReportPagePopup("RINCIAN & HAPUS TRANSAKSI PS"){psTransactionDetailsPage()}',
    "transactionHistoryPage()":'openReportPagePopup("RIWAYAT TRANSAKSI"){transactionHistoryPage()}',
    "rptArchivePage()":'openReportPagePopup("ARSIP LAPORAN"){rptArchivePage()}',
}
for old,new in routes.items():
    page=page.replace(old,new)
s=s[:a]+page+s[b:]

# Add a real Update Stock popup to the F&B page. It first asks which ingredient,
# then opens the existing stock input dialog (current physical stock + note).
if "private fun fnbAddStockPopup()" not in s:
    marker="    private fun fnbStockCountPage(){"
    if marker not in s: raise SystemExit("fnbStockCountPage() not found")
    helper=r'''    private fun fnbAddStockPopup(){
        if(role!="Owner" && role!="Karyawan"){
            Toast.makeText(this,"Silakan login sebagai Owner atau Karyawan",Toast.LENGTH_LONG).show()
            return
        }
        val ingredients=fnbIngredients()
        if(ingredients.isEmpty()){
            AlertDialog.Builder(this).setTitle("UPDATE STOK F&B")
                .setMessage("Belum ada bahan. Owner perlu menambahkan bahan terlebih dahulu.")
                .setPositiveButton("TUTUP",null).show()
            return
        }
        val choices=ingredients.map{it.name+" • stok saat ini: "+it.stock+" sachet"}.toTypedArray()
        AlertDialog.Builder(this).setTitle("PILIH BAHAN YANG DIUPDATE")
            .setItems(choices){_,which->editFnbIngredientStock(ingredients[which])}
            .setNegativeButton("BATAL",null).show()
    }

'''
    s=s.replace(marker,helper+marker,1)

# Existing F&B page's Update button must launch the popup, not the long page.
s,n=re.subn(r'(btn\("UPDATE STOK BAHAN \(SACHET\)",\s*blue\)\s*\{\s*)fnbStockCountPage\(\)(\s*\})',
            r'\1fnbAddStockPopup()\2',s,count=1)
if n==0:
    # Also support older wording used by the previous F&B layout.
    s,n=re.subn(r'(btn\("UPDATE STOK F&B",\s*blue\)\s*\{\s*)fnbStockCountPage\(\)(\s*\})',
                r'\1fnbAddStockPopup()\2',s,count=1)
if n==0:
    # Current source may route through the employee wrapper.
    s=s.replace('private fun employeeStockUpdatePage(){ fnbStockCountPage() }',
                'private fun employeeStockUpdatePage(){ fnbAddStockPopup() }',1)

p.write_text(s,encoding="utf-8")
print("PS report submenus now open in scrollable popups; F&B UPDATE STOK opens ingredient selection and stock input dialog.")
