from pathlib import Path
import sys

p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

# Replace the full-page cash ledger with a compact, scrollable popup.
start=s.find("    private fun cashPage(){")
end=s.find("    private fun cashOpeningEditor(){",start)
if start<0 or end<0: raise SystemExit("cashPage function boundaries not found")
cash=r'''    private fun cashPage(){
        val rows=cashShiftRows()
        val spent=rows.filter{it.type=="KELUAR"||it.type=="BELANJA"}.sumOf{it.amount}
        val internal=rows.filter{it.type=="INTERNAL"}.size
        val box=dialogColumn()
        box.addView(label("SALDO AWAL KAS: Rp"+rupiah(cashOpening()),13f,muted,true))
        box.addView(label("PENGELUARAN KASIR: Rp"+rupiah(spent),14f,red,true))
        box.addView(label("PEMAKAIAN INTERNAL: "+internal+" catatan • bukan omzet",12f,cyan))
        box.addView(label("PERKIRAAN UANG KAS: Rp"+rupiah(cashExpected()),20f,green,true))
        fun action(text:String,color:Int,run:()->Unit){
            val b=btn(text,color){run()}
            box.addView(b);gap(box,7)
        }
        action("ATUR SALDO AWAL SHIFT",panel){cashOpeningEditor()}
        action("CATAT UANG KELUAR / BELANJA",red){cashExpenseEditor()}
        action("CATAT BELANJA BAHAN + TAMBAH STOK",blue){cashPurchaseEditor()}
        action("CATAT MAKAN / MINUM SENDIRI",purple){cashInternalEditor()}
        box.addView(label("RIWAYAT KAS SHIFT INI",14f,white,true))
        rows.sortedByDescending{it.at}.forEach{r->
            box.addView(label(r.type+" • "+r.category,12f,white,true))
            box.addView(label(if(r.type=="KELUAR"||r.type=="BELANJA")"- Rp"+rupiah(r.amount) else if(r.type=="INTERNAL")"Pemakaian sendiri • "+r.ingredient+" x"+r.qty else r.note,12f,if(r.type=="INTERNAL")cyan else red,true))
            box.addView(label(r.note+" • "+r.employee+" • "+SimpleDateFormat("dd/MM HH:mm",Locale("id","ID")).format(Date(r.at)),10f,muted))
            gap(box,5)
        }
        val dlg=AlertDialog.Builder(this).setTitle("KAS KECIL").setView(ScrollView(this).apply{isFillViewport=true;addView(box)})
            .setNegativeButton("TUTUP",null).create()
        dlg.setOnShowListener{dlg.window?.setLayout((resources.displayMetrics.widthPixels*0.94f).toInt(),(resources.displayMetrics.heightPixels*0.82f).toInt())}
        dlg.show()
        dlg.window?.setLayout((resources.displayMetrics.widthPixels*0.94f).toInt(),(resources.displayMetrics.heightPixels*0.82f).toInt())
    }
'''
s=s[:start]+cash+s[end:]

# Always show an internal-use form, even when no F&B products are registered.
start=s.find("    private fun cashInternalEditor(){")
end=s.find("    private fun cashCloseReview(){",start)
if start<0 or end<0: raise SystemExit("cashInternalEditor function boundaries not found")
internal=r'''    private fun cashInternalEditor(){
        val item=field("Nama makanan / minuman yang dipakai")
        val qty=field("Jumlah porsi / unit","1",true)
        val reason=field("Dipakai oleh / alasan (wajib)")
        val box=dialogColumn()
        box.addView(label("Catat konsumsi Owner/karyawan/tester. Tidak masuk omzet penjualan.",12f,cyan,true))
        listOf(item,qty,reason).forEach{box.addView(it);gap(box,7)}
        val dlg=AlertDialog.Builder(this).setTitle("CATAT MAKAN / MINUM SENDIRI").setView(ScrollView(this).apply{addView(box)})
            .setPositiveButton("CATAT PEMAKAIAN",null).setNegativeButton("BATAL",null).create()
        dlg.setOnShowListener{
            dlg.window?.setLayout((resources.displayMetrics.widthPixels*0.94f).toInt(),android.view.WindowManager.LayoutParams.WRAP_CONTENT)
            dlg.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener{
                val name=item.text.toString().trim()
                val n=qty.text.toString().toIntOrNull()?:0
                val why=reason.text.toString().trim()
                if(name.isBlank()||n<=0||why.isBlank()){
                    Toast.makeText(this,"Isi nama, jumlah, dan alasan pemakaian",Toast.LENGTH_LONG).show()
                    return@setOnClickListener
                }
                val known=products().firstOrNull{it.name.equals(name,true)}
                val recipeAdjusted=known!=null && fnbRecipe(known.name).isNotEmpty() && adjustRecipeStock(known.name,n)
                cashAdd("INTERNAL",0,"Pemakaian sendiri",why+" • "+name+" x"+n,name,n)
                dlg.dismiss()
                Toast.makeText(this,if(recipeAdjusted)"Pemakaian dicatat dan stok resep dikurangi" else "Pemakaian dicatat. Stok bahan tidak berubah karena resep produk belum tersedia.",Toast.LENGTH_LONG).show()
                cashPage()
            }
        }
        dlg.show()
    }
'''
s=s[:start]+internal+s[end:]

# Put an additional save-and-close control at the TOP of the stock-result popup.
needle='''                summary.addView(reason)
                AlertDialog.Builder(this).setTitle("Konfirmasi Hasil Stok").setView(ScrollView(this).apply{isFillViewport=true;addView(summary)})
                    .setPositiveButton("SIMPAN LAPORAN & TUTUP SHIFT"){_,_->'''
replacement='''                summary.addView(reason)
                lateinit var confirmDialog:AlertDialog
                val topSave=btn("SIMPAN LAPORAN & TUTUP SHIFT",green){confirmDialog.getButton(AlertDialog.BUTTON_POSITIVE).performClick()}
                summary.addView(topSave,0)
                AlertDialog.Builder(this).setTitle("Konfirmasi Hasil Stok").setView(ScrollView(this).apply{isFillViewport=true;addView(summary)})
                    .setPositiveButton("SIMPAN LAPORAN & TUTUP SHIFT"){_,_->'''
if needle not in s: raise SystemExit("stock confirmation insertion point missing")
s=s.replace(needle,replacement,1)
# Assign the dialog variable before show so the top button can trigger the same validated save action.
needle2='''.setNegativeButton("KEMBALI HITUNG",null).create().apply{setOnShowListener{window?.setSoftInputMode(android.view.WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);window?.setLayout((resources.displayMetrics.widthPixels*0.94f).toInt(),(resources.displayMetrics.heightPixels*0.82f).toInt())}}.show()'''
replacement2='''.setNegativeButton("KEMBALI HITUNG",null).create().also{confirmDialog=it}.apply{setOnShowListener{window?.setSoftInputMode(android.view.WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);window?.setLayout((resources.displayMetrics.widthPixels*0.94f).toInt(),(resources.displayMetrics.heightPixels*0.82f).toInt())}}.show()'''
if needle2 not in s: raise SystemExit("stock confirmation dialog show point missing")
s=s.replace(needle2,replacement2,1)

p.write_text(s,encoding="utf-8")
print("Cash petty-cash is now a popup; internal-use form always opens; save-and-close action is duplicated at top of stock result popup.")
