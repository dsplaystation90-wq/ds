from pathlib import Path
import sys
p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

if "private data class CashLedgerRow" not in s:
    anchor="    private data class FnbIngredient("
    if anchor not in s: raise SystemExit("FnbIngredient anchor missing")
    s=s.replace(anchor,"    private data class CashLedgerRow(val at:Long,val shift:Long,val employee:String,val type:String,val amount:Int,val category:String,val note:String,val ingredient:String=\"\",val qty:Int=0)\n"+anchor,1)

helpers=r'''
    private fun cashRows():MutableList<CashLedgerRow>{
        return (prefs.getString("cash_ledger_rows","")?:"").lines().filter{it.isNotBlank()}.mapNotNull{line->
            val a=line.split("|")
            if(a.size>=9)CashLedgerRow(a[0].toLongOrNull()?:0L,a[1].toLongOrNull()?:0L,a[2],a[3],a[4].toIntOrNull()?:0,a[5],String(android.util.Base64.decode(a[6],android.util.Base64.DEFAULT),Charsets.UTF_8),a[7],a[8].toIntOrNull()?:0)else null
        }.toMutableList()
    }
    private fun saveCashRows(rows:List<CashLedgerRow>){
        prefs.edit().putString("cash_ledger_rows",rows.joinToString("\n"){r->
            listOf(r.at,r.shift,r.employee.replace("|","/"),r.type,r.amount,r.category.replace("|","/"),
                android.util.Base64.encodeToString(r.note.toByteArray(Charsets.UTF_8),android.util.Base64.NO_WRAP),
                r.ingredient.replace("|","/"),r.qty).joinToString("|")
        }).apply()
    }
    private fun cashAdd(type:String,amount:Int,category:String,note:String,ingredient:String="",qty:Int=0){
        val shift=prefs.getLong("active_shift_started_at",prefs.getLong("shift_started_at",System.currentTimeMillis()))
        val rows=cashRows();rows.add(CashLedgerRow(System.currentTimeMillis(),shift,user,type,amount,category,note,ingredient,qty));saveCashRows(rows)
    }
    private fun cashShiftRows():List<CashLedgerRow>{
        val start=prefs.getLong("active_shift_started_at",prefs.getLong("shift_started_at",0L))
        return cashRows().filter{it.shift==start && it.employee.equals(user,true)}
    }
    private fun cashOpening():Int=prefs.getInt("cash_opening_"+prefs.getLong("active_shift_started_at",0L),0)
    private fun cashExpected():Int{
        val rows=cashShiftRows()
        val start=prefs.getLong("active_shift_started_at",0L)
        val ps=psSessions().filter{it.timestamp>=start && it.employee.equals(user,true)}.sumOf{it.amount}
        val fnb=fnbSales().filter{it.orderId>=start && it.employee.equals(user,true)}.sumOf{it.qty*it.unitPrice}
        val out=rows.filter{it.type=="KELUAR"}.sumOf{it.amount}
        return cashOpening()+ps+fnb-out
    }
    private fun cashPage(){
        title("KAS KECIL & PEMAKAIAN INTERNAL","Catat uang keluar dan stok yang dipakai agar laporan shift tetap cocok.")
        val rows=cashShiftRows()
        val spent=rows.filter{it.type=="KELUAR"}.sumOf{it.amount}
        val internal=rows.filter{it.type=="INTERNAL"}.size
        val c=card()
        c.addView(label("SALDO AWAL KAS: Rp"+rupiah(cashOpening()),13f,muted,true))
        c.addView(label("PENGELUARAN KASIR: Rp"+rupiah(spent),14f,red,true))
        c.addView(label("PEMAKAIAN INTERNAL: "+internal+" catatan • tidak dihitung omzet",12f,cyan))
        c.addView(label("PERKIRAAN UANG KAS: Rp"+rupiah(cashExpected()),22f,green,true))
        c.addView(btn("ATUR SALDO AWAL SHIFT",panel){cashOpeningEditor()})
        content.addView(c)
        content.addView(btn("− CATAT UANG KELUAR / BELANJA",red){cashExpenseEditor()})
        content.addView(btn("+ CATAT BELANJA BAHAN + TAMBAH STOK",blue){cashPurchaseEditor()})
        content.addView(btn("CATAT MAKAN / MINUM SENDIRI",purple){cashInternalEditor()})
        content.addView(label("RIWAYAT KAS & PEMAKAIAN SHIFT INI",15f,white,true))
        rows.sortedByDescending{it.at}.forEach{r->
            val card=card()
            card.addView(label(r.type+" • "+r.category,13f,white,true))
            card.addView(label(if(r.type=="KELUAR")"- Rp"+rupiah(r.amount) else if(r.type=="BELANJA")"- Rp"+rupiah(r.amount)+" • +"+r.qty+" sachet "+r.ingredient else "Pemakaian internal • "+r.note,13f,if(r.type=="INTERNAL")cyan else red,true))
            card.addView(label(r.note+" • "+r.employee+" • "+SimpleDateFormat("dd/MM HH:mm",Locale("id","ID")).format(Date(r.at)),10f,muted))
            content.addView(card)
        }
        content.addView(btn("KEMBALI KE F&B",panel){tab="F&B";render()})
    }
    private fun cashOpeningEditor(){
        val input=field("Saldo awal kas (Rp)",cashOpening().toString(),true)
        AlertDialog.Builder(this).setTitle("Saldo Awal Kas Shift").setMessage("Masukkan uang tunai yang ada di laci sebelum transaksi shift ini.").setView(input)
            .setPositiveButton("SIMPAN"){_,_->val n=input.text.toString().toIntOrNull();if(n==null||n<0)Toast.makeText(this,"Nominal tidak valid",Toast.LENGTH_SHORT).show()else{prefs.edit().putInt("cash_opening_"+prefs.getLong("active_shift_started_at",0L),n).apply();cashPage()}}
            .setNegativeButton("BATAL",null).show()
    }
    private fun cashExpenseEditor(){
        val amount=field("Nominal uang keluar (Rp)","",true)
        val category=field("Kategori: operasional / es batu / gas / lainnya")
        val note=field("Keterangan wajib, contoh beli es batu")
        val box=dialogColumn();listOf(amount,category,note).forEach{box.addView(it);gap(box,7)}
        AlertDialog.Builder(this).setTitle("Pengeluaran Kasir").setView(box).setPositiveButton("SIMPAN PENGELUARAN"){_,_->
            val n=amount.text.toString().toIntOrNull()?:0
            if(n<=0||category.text.isBlank()||note.text.isBlank()){Toast.makeText(this,"Lengkapi nominal, kategori, dan keterangan",Toast.LENGTH_LONG).show();return@setPositiveButton}
            cashAdd("KELUAR",n,category.text.toString().trim(),note.text.toString().trim());cashPage()
        }.setNegativeButton("BATAL",null).show()
    }
    private fun cashPurchaseEditor(){
        val names=fnbIngredients()
        val ingredient=field("Nama bahan yang dibeli (contoh Es Batu / Gula)")
        val qty=field("Jumlah stok masuk (sachet / pcs / unit)","",true)
        val amount=field("Total uang belanja (Rp)","",true)
        val note=field("Catatan / toko pembelian")
        val box=dialogColumn();box.addView(label("Pembelian mengurangi kas dan menambah stok bahan yang dipilih.",12f,cyan,true))
        listOf(ingredient,qty,amount,note).forEach{box.addView(it);gap(box,7)}
        if(names.isNotEmpty())box.addView(label("Bahan terdaftar: "+names.joinToString(", "){it.name}, 11f,muted))
        AlertDialog.Builder(this).setTitle("Belanja Bahan Baku").setView(ScrollView(this).apply{addView(box)}).setPositiveButton("SIMPAN BELANJA"){_,_->
            val name=ingredient.text.toString().trim();val q=qty.text.toString().toIntOrNull()?:0;val cost=amount.text.toString().toIntOrNull()?:0
            if(name.isBlank()||q<=0||cost<=0){Toast.makeText(this,"Isi nama bahan, jumlah, dan total belanja",Toast.LENGTH_LONG).show();return@setPositiveButton}
            val rows=fnbIngredients();val i=rows.indexOfFirst{it.name.equals(name,true)}
            if(i>=0)rows[i]=rows[i].copy(stock=rows[i].stock+q,cost=if(q>0)cost/q else rows[i].cost)else rows.add(FnbIngredient(name,q,cost/q))
            saveFnbIngredients(rows);cashAdd("BELANJA",cost,"Bahan baku",note.text.toString().trim().ifBlank{"Pembelian "+name},name,q)
            cashPage()
        }.setNegativeButton("BATAL",null).show()
    }
    private fun cashInternalEditor(){
        val menu=products()
        if(menu.isEmpty()){Toast.makeText(this,"Menu produk belum tersedia",Toast.LENGTH_SHORT).show();return}
        val names=menu.map{it.name}.toTypedArray()
        AlertDialog.Builder(this).setTitle("Pilih menu yang dipakai sendiri").setItems(names){_,which->
            val product=menu[which]
            val qty=field("Jumlah porsi", "1",true)
            val reason=field("Untuk: karyawan / Owner / tester / lainnya")
            val box=dialogColumn();box.addView(label(product.name+" • Rp"+rupiah(product.price)+" (tidak dihitung penjualan)",12f,cyan,true));box.addView(qty);box.addView(reason)
            AlertDialog.Builder(this).setTitle("Pemakaian Internal").setView(box).setPositiveButton("CATAT PEMAKAIAN"){_,_->
                val n=qty.text.toString().toIntOrNull()?:0
                val why=reason.text.toString().trim()
                if(n<=0||why.isBlank()){Toast.makeText(this,"Isi jumlah dan alasan",Toast.LENGTH_SHORT).show();return@setPositiveButton}
                if(!adjustRecipeStock(product.name,n)){Toast.makeText(this,"Stok bahan tidak cukup atau resep belum diatur",Toast.LENGTH_LONG).show();return@setPositiveButton}
                cashAdd("INTERNAL",0,"Pemakaian sendiri",why+" • "+product.name+" x"+n,product.name,n)
                cashPage()
            }.setNegativeButton("BATAL",null).show()
        }
    }
    private fun cashCloseReview(){
        val expected=cashExpected()
        val actual=field("Uang fisik di laci saat tutup shift (Rp)",expected.toString(),true)
        val rows=cashShiftRows()
        val outgoing=rows.filter{it.type=="KELUAR"||it.type=="BELANJA"}.sumOf{it.amount}
        val ps=psSessions().filter{it.timestamp>=prefs.getLong("active_shift_started_at",0L)&&it.employee.equals(user,true)}.sumOf{it.amount}
        val fnb=fnbSales().filter{it.orderId>=prefs.getLong("active_shift_started_at",0L)&&it.employee.equals(user,true)}.sumOf{it.qty*it.unitPrice}
        val box=dialogColumn()
        box.addView(label("Saldo awal: Rp"+rupiah(cashOpening()),13f,muted))
        box.addView(label("Penjualan PS + F&B: Rp"+rupiah(ps+fnb),13f,green,true))
        box.addView(label("Pengeluaran dan belanja: Rp"+rupiah(outgoing),13f,red,true))
        box.addView(label("Uang kas seharusnya: Rp"+rupiah(expected),18f,white,true))
        box.addView(actual)
        AlertDialog.Builder(this).setTitle("Rekonsiliasi Kas Tutup Shift").setView(box).setPositiveButton("LANJUT HITUNG STOK"){_,_->
            val got=actual.text.toString().toIntOrNull()
            if(got==null||got<0){Toast.makeText(this,"Nominal kas fisik tidak valid",Toast.LENGTH_LONG).show();return@setPositiveButton}
            val difference=got-expected
            cashAdd("CHECK",got,"Tutup shift","Kas seharusnya Rp"+expected+" • fisik Rp"+got+" • selisih "+(if(difference>=0)"lebih " else "kurang ")+rupiah(kotlin.math.abs(difference)))
            prefs.edit().putInt("cash_last_expected",expected).putInt("cash_last_actual",got).putInt("cash_last_difference",difference).apply()
            stockCountBeforeShiftClose()
        }.setNegativeButton("BATAL",null).show()
    }
'''
if "private fun cashRows()" not in s:
    marker="    private fun foodPage(){"
    if marker not in s: raise SystemExit("foodPage anchor missing for cash module")
    s=s.replace(marker,helpers+"\n"+marker,1)

# Put the cashier controls directly on the F&B page, and add a settings entry.
needle='''        content.addView(label("STOK BAHAN",15f,white,true))'''
if needle in s and 'btn("KAS KECIL & PEMAKAIAN INTERNAL"' not in s:
    s=s.replace(needle,'''        content.addView(btn("KAS KECIL & PEMAKAIAN INTERNAL",purple){cashPage()})
        content.addView(label("STOK BAHAN",15f,white,true))''',1)
# Existing settings dispatcher is in the earlier features patch; add a settings menu entry when possible.
s=s.replace('''"Kelola Produk F&B","Harga Rental & Paket LOS"''','''"Kelola Produk F&B","Kas Kecil & Pemakaian Internal","Harga Rental & Paket LOS"''',1)
s=s.replace('''"Kelola Produk F&B"->productEditor();''','''"Kelola Produk F&B"->productEditor();"Kas Kecil & Pemakaian Internal"->cashPage();''',1)

# Route existing close-shift stock-count flow through cash reconciliation first.
if "private fun closeShift(){ stockCountBeforeShiftClose() }" in s:
    s=s.replace("private fun closeShift(){ stockCountBeforeShiftClose() }","private fun closeShift(){ cashCloseReview() }",1)
elif "private fun cashCloseReview()" not in s:
    raise SystemExit("Could not connect cash review to shift close")
p.write_text(s,encoding="utf-8")
print("Added cash ledger, petty cash expenses, stock purchase receiving, internal consumption and shift cash reconciliation")
