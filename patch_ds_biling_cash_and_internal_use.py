from pathlib import Path
import sys
p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

# Extend ingredient inventory with a user-defined unit (sachet, kg, bungkus, etc.).
s=s.replace(
'''private data class FnbIngredient(val name:String,val stock:Int,val cost:Int=0)''',
'''private data class FnbIngredient(val name:String,val stock:Int,val cost:Int=0,val unit:String="sachet")''',1)
s=s.replace(
'''if(a.size>=2)FnbIngredient(a[0],a[1].toIntOrNull()?:0,a.getOrNull(2)?.toIntOrNull()?:0)else null''',
'''if(a.size>=2)FnbIngredient(a[0],a[1].toIntOrNull()?:0,a.getOrNull(2)?.toIntOrNull()?:0,a.getOrNull(3)?.ifBlank{"sachet"}?:"sachet")else null''',1)
s=s.replace(
'''listOf(it.name.replace("|","/"),it.stock,it.cost).joinToString("|")''',
'''listOf(it.name.replace("|","/"),it.stock,it.cost,it.unit.replace("|","/")).joinToString("|")''',1)
# Ingredient editor: allow units. Preserve existing units for old entries.
if 'field("Satuan (contoh: sachet, kg, bungkus)"' not in s:
    old='''val n=field("Nama bahan",old?.name?:"");val q=field("Stok (sachet)",old?.stock?.toString()?:"0",true);val cost=field("Modal per sachet (Rp)",old?.cost?.toString()?:"0",true)
        val box=dialogColumn();listOf(n,q,cost).forEach{box.addView(it);gap(box,6)}'''
    new='''val n=field("Nama bahan",old?.name?:"");val unit=field("Satuan (contoh: sachet, kg, bungkus)",old?.unit?:"sachet");val q=field("Jumlah stok",old?.stock?.toString()?:"0",true);val cost=field("Modal per satuan (Rp)",old?.cost?.toString()?:"0",true)
        val box=dialogColumn();listOf(n,unit,q,cost).forEach{box.addView(it);gap(box,6)}'''
    if old not in s: raise SystemExit("Ingredient editor input anchor missing")
    s=s.replace(old,new,1)
    s=s.replace('''if(name.isBlank()||stock<0||c<0)''','''if(name.isBlank()||unit.text.toString().trim().isBlank()||stock<0||c<0)''',1)
    s=s.replace('''rows.add(FnbIngredient(name,stock,c))else{val i=rows.indexOfFirst{it.name==old.name};if(i>=0)rows[i]=FnbIngredient(name,stock,c)}''',
                '''rows.add(FnbIngredient(name,stock,c,unit.text.toString().trim()))else{val i=rows.indexOfFirst{it.name==old.name};if(i>=0)rows[i]=FnbIngredient(name,stock,c,unit.text.toString().trim())}''',1)
# Update labels for unit display in ingredient management and stock count.
s=s.replace('''"Stok "+ing.stock+" sachet • Modal Rp"+rupiah(ing.cost)''','''"Stok "+ing.stock+" "+ing.unit+" • Modal Rp"+rupiah(ing.cost)''')
s=s.replace('''"Persediaan dalam satuan sachet"''','''"Persediaan sesuai satuan masing-masing bahan"''')
s=s.replace('''ing.stock.toString()+" sachet"''','''ing.stock.toString()+" "+ing.unit''')

# Add petty cash and internal-use ledger once.
if "private data class CashLedgerEntry" not in s:
    anchor="    private data class FnbIngredient("
    if anchor not in s: raise SystemExit("FnbIngredient data class anchor missing")
    s=s.replace(anchor,'''    private data class CashLedgerEntry(val id:Long,val type:String,val amount:Int,val category:String,val note:String,val employee:String,val timestamp:Long,val ingredient:String="",val quantity:Int=0)
'''+anchor,1)

cash=r'''
    private fun cashLedger():MutableList<CashLedgerEntry>{
        return (prefs.getString("cash_ledger","")?:"").lines().filter{it.isNotBlank()}.mapNotNull{line->
            val a=line.split("|");if(a.size>=7)CashLedgerEntry(a[0].toLongOrNull()?:0L,a[1],a[2].toIntOrNull()?:0,a[3],a[4],a[5],a[6].toLongOrNull()?:0L,a.getOrNull(7)?:"",a.getOrNull(8)?.toIntOrNull()?:0)else null
        }.toMutableList()
    }
    private fun saveCashLedger(rows:List<CashLedgerEntry>){
        prefs.edit().putString("cash_ledger",rows.joinToString("\n"){listOf(it.id,it.type,it.amount,it.category.replace("|","/"),it.note.replace("|","/").replace("\n"," "),it.employee.replace("|","/"),it.timestamp,it.ingredient.replace("|","/"),it.quantity).joinToString("|")}).apply()
    }
    private fun addCashEntry(type:String,amount:Int,category:String,note:String,ingredient:String="",quantity:Int=0){
        val rows=cashLedger();rows.add(CashLedgerEntry(System.currentTimeMillis(),type,amount,category,note,user,System.currentTimeMillis(),ingredient,quantity));saveCashLedger(rows)
    }
    private fun cashManagementPage(){
        title("Kas Kecil & Pemakaian Internal","Catat uang keluar, pembelian stok, dan konsumsi Owner/karyawan.")
        val opening=prefs.getInt("cash_opening_balance",0)
        val summary=card()
        summary.addView(label("SALDO AWAL KAS",12f,muted,true))
        summary.addView(label("Rp"+rupiah(opening),22f,cyan,true))
        summary.addView(btn("ATUR SALDO AWAL KAS",panel){editCashOpeningBalance()})
        content.addView(summary)
        content.addView(btn("+ CATAT PENGELUARAN / BELI BAHAN",blue){cashExpenseDialog()})
        content.addView(btn("+ CATAT PEMAKAIAN INTERNAL",purple){internalUseDialog()})
        content.addView(label("RIWAYAT KAS & PEMAKAIAN",15f,white,true))
        cashLedger().sortedByDescending{it.timestamp}.forEach{e->
            val c=card()
            c.addView(label((if(e.type=="EXPENSE")"KELUAR KAS" else "PEMAKAIAN INTERNAL")+" • "+e.category,13f,if(e.type=="EXPENSE")red else cyan,true))
            c.addView(label(if(e.type=="EXPENSE")"Rp"+rupiah(e.amount) else e.note,14f,white,true))
            if(e.ingredient.isNotBlank())c.addView(label("Stok bertambah: "+e.ingredient+" +"+e.quantity,11f,green))
            c.addView(label(e.employee+" • "+SimpleDateFormat("dd/MM/yyyy HH:mm",Locale("id","ID")).format(Date(e.timestamp)),10f,muted))
            if(e.note.isNotBlank()&&e.type=="EXPENSE")c.addView(label(e.note,11f,muted))
            content.addView(c)
        }
        content.addView(btn("KEMBALI",panel){tab="F&B";render()})
    }
    private fun editCashOpeningBalance(){
        if(role!="Owner"){Toast.makeText(this,"Hanya Owner yang boleh mengatur saldo awal",Toast.LENGTH_SHORT).show();return}
        val amount=field("Saldo awal kas (Rp)",prefs.getInt("cash_opening_balance",0).toString(),true)
        AlertDialog.Builder(this).setTitle("Saldo Awal Kas").setMessage("Isi uang modal/kembalian yang memang ada di laci saat shift dimulai.")
            .setView(amount).setPositiveButton("SIMPAN"){_,_->
                val v=amount.text.toString().toIntOrNull()
                if(v==null||v<0){Toast.makeText(this,"Nominal tidak valid",Toast.LENGTH_SHORT).show();return@setPositiveButton}
                prefs.edit().putInt("cash_opening_balance",v).apply();cashManagementPage()
            }.setNegativeButton("BATAL",null).show()
    }
    private fun cashExpenseDialog(){
        val amount=field("Nominal uang keluar (Rp)","",true)
        val category=field("Kategori: Bahan baku / Operasional / Lainnya","Bahan baku")
        val note=field("Keterangan pembelian (contoh: beli es batu dan gula)")
        val addStock=android.widget.CheckBox(this).apply{text="Pembelian ini menambah stok bahan";setTextColor(white)}
        val ingredient=field("Nama bahan (contoh: Es batu, Gula)")
        val unit=field("Satuan (contoh: kg, kantong, bungkus)","kg")
        val qty=field("Jumlah bahan yang dibeli","0",true)
        val box=dialogColumn()
        listOf(amount,category,note,addStock,ingredient,unit,qty).forEach{box.addView(it);gap(box,6)}
        addStock.setOnCheckedChangeListener{_,checked->ingredient.visibility=if(checked)View.VISIBLE else View.GONE;unit.visibility=if(checked)View.VISIBLE else View.GONE;qty.visibility=if(checked)View.VISIBLE else View.GONE}
        ingredient.visibility=View.GONE;unit.visibility=View.GONE;qty.visibility=View.GONE
        AlertDialog.Builder(this).setTitle("Pengeluaran Kasir").setMessage("Nominal ini mengurangi uang kas yang harus diserahkan.")
            .setView(ScrollView(this).apply{addView(box)}).setPositiveButton("SIMPAN"){_,_->
                val v=amount.text.toString().toIntOrNull()?:0
                val q=qty.text.toString().toIntOrNull()?:0
                if(v<=0||note.text.toString().isBlank()){Toast.makeText(this,"Isi nominal dan keterangan",Toast.LENGTH_LONG).show();return@setPositiveButton}
                var stockName=""
                if(addStock.isChecked){
                    stockName=ingredient.text.toString().trim()
                    val u=unit.text.toString().trim()
                    if(stockName.isBlank()||u.isBlank()||q<=0){Toast.makeText(this,"Isi nama, satuan dan jumlah bahan",Toast.LENGTH_LONG).show();return@setPositiveButton}
                    val rows=fnbIngredients();val i=rows.indexOfFirst{it.name.equals(stockName,true)}
                    if(i>=0){if(rows[i].unit!=u){Toast.makeText(this,"Satuan bahan tidak sama. Periksa bahan yang dipilih.",Toast.LENGTH_LONG).show();return@setPositiveButton};rows[i]=rows[i].copy(stock=rows[i].stock+q,cost=if(q>0)v/q else rows[i].cost)}
                    else rows.add(FnbIngredient(stockName,q,v/q,u))
                    saveFnbIngredients(rows)
                }
                addCashEntry("EXPENSE",v,category.text.toString().trim().ifBlank{"Lainnya"},note.text.toString().trim(),stockName,q)
                Toast.makeText(this,"Pengeluaran tersimpan. Kas berkurang Rp"+rupiah(v)+(if(stockName.isNotBlank())" dan stok bertambah." else "."),Toast.LENGTH_LONG).show()
                cashManagementPage()
            }.setNegativeButton("BATAL",null).show()
    }
    private fun internalUseDialog(){
        val menu=products()
        if(menu.isEmpty()){Toast.makeText(this,"Belum ada produk F&B",Toast.LENGTH_SHORT).show();return}
        val names=menu.map{it.name}.toTypedArray()
        val qty=field("Jumlah porsi","1",true)
        val reason=field("Alasan: Karyawan / Owner / Tester / Lainnya","Karyawan")
        AlertDialog.Builder(this).setTitle("Pemakaian Internal")
            .setItems(names){_,which->
                val product=menu[which]
                val box=dialogColumn();box.addView(label(product.name+" • Bukan transaksi penjualan",13f,cyan,true));box.addView(qty);box.addView(reason)
                AlertDialog.Builder(this).setTitle("Catat Pemakaian Internal").setView(box)
                    .setPositiveButton("SIMPAN"){_,_->
                        val q=qty.text.toString().toIntOrNull()?:0
                        val recipe=fnbRecipe(product.name)
                        if(q<=0||recipe.isEmpty()||!canConsumeRecipe(product.name,q)||!adjustRecipeStock(product.name,q)){
                            Toast.makeText(this,"Resep belum diatur atau stok bahan tidak cukup",Toast.LENGTH_LONG).show();return@setPositiveButton
                        }
                        val detail=product.name+" x"+q+" • "+reason.text.toString().trim().ifBlank{"Internal"}
                        addCashEntry("INTERNAL",0,"Pemakaian Internal",detail)
                        Toast.makeText(this,"Pemakaian tercatat. Stok bahan berkurang, omzet tidak bertambah.",Toast.LENGTH_LONG).show()
                        cashManagementPage()
                    }.setNegativeButton("BATAL",null).show()
            }.setNegativeButton("BATAL",null).show()
    }
'''
if "private fun cashManagementPage()" not in s:
    marker="    private fun foodPage(){"
    if marker not in s: raise SystemExit("foodPage marker missing for cash page")
    s=s.replace(marker,cash+"\n"+marker,1)

# Provide access for owner and staff on the F&B page.
if 'btn("KAS KECIL / PEMAKAIAN INTERNAL"' not in s:
    anchor='''        content.addView(summary);gap(content,8)'''
    if anchor not in s: raise SystemExit("F&B summary insertion anchor missing")
    s=s.replace(anchor,anchor+'''
        content.addView(btn("KAS KECIL / PEMAKAIAN INTERNAL",purple){cashManagementPage()})
''',1)

# Include petty cash and stock use in shift closing statement.
if "PENGELUARAN KASIR SHIFT" not in s:
    anchor='''                            appendLine("PENDAPATAN RENTAL PS: Rp"+rupiah(psRevenue))'''
    if anchor not in s: raise SystemExit("Shift report revenue anchor missing")
    addition='''                            val cashRows=cashLedger().filter{it.timestamp in shiftStart..closedAt && it.employee.equals(user,true)}
                            val expenses=cashRows.filter{it.type=="EXPENSE"}.sumOf{it.amount}
                            val internalRows=cashRows.filter{it.type=="INTERNAL"}
                            val opening=prefs.getInt("cash_opening_balance",0)
                            val cashExpected=opening+psRevenue+fnbRevenue-expenses
                            appendLine("SALDO AWAL KAS: Rp"+rupiah(opening))
                            appendLine("PENGELUARAN KASIR SHIFT: Rp"+rupiah(expenses))
                            cashRows.filter{it.type=="EXPENSE"}.forEach{appendLine(" - "+it.category+": Rp"+rupiah(it.amount)+" ("+it.note+")")}
                            appendLine("PEMAKAIAN INTERNAL: "+internalRows.size+" catatan (bukan omzet)")
                            internalRows.forEach{appendLine(" - "+it.note)}
                            appendLine("KAS FISIK YANG SEHARUSNYA: Rp"+rupiah(cashExpected))
'''
    s=s.replace(anchor,addition+anchor,1)

# Include ledger and cash due in report archive string too, while preserving existing sales report lines.
p.write_text(s,encoding="utf-8")
print("Added petty cash, ingredient purchases with stock-in, internal consumption and shift cash reconciliation")
