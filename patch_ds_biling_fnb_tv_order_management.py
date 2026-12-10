#!/usr/bin/env python3
from pathlib import Path
import re,sys

root=Path(sys.argv[1])
p=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

def replace_function(src,name,replacement):
    marker="    private fun "+name+"("
    start=src.find(marker)
    if start<0: raise SystemExit("Function not found: "+name)
    nxt=src.find("\n    private fun ",start+len(marker))
    if nxt<0: raise SystemExit("Function end not found: "+name)
    return src[:start]+replacement.rstrip()+"\n"+src[nxt+1:]

# The TV card is for ordering only. The bottom F&B tab is for management.
old='addAction("F&B",purple){foodTvContext=n;tab="F&B";render()}'
new='addAction("PESAN F&B",purple){foodTvContext=n;tab="F&B";render()}'
if old in s: s=s.replace(old,new,1)
elif 'addAction("PESAN F&B",purple)' not in s: raise SystemExit("TV card F&B action not found")

# Keep the internal tab key unchanged, but show a clearer label in bottom navigation.
nav='setOnClickListener{tab=t;if(t=="F&B")foodTvContext=null;render()}'
ni=s.find(nav)
if ni<0: raise SystemExit("Bottom navigation F&B tab anchor not found")
lo=max(0,ni-1400)
segment=s[lo:ni]
changed=False
for pat,repl in [('text=t','text=if(t=="F&B")"KELOLA F&B" else t'),
                 ('setText(t)','setText(if(t=="F&B")"KELOLA F&B" else t)'),
                 ('label(t,','label(if(t=="F&B")"KELOLA F&B" else t,')]:
    j=segment.rfind(pat)
    if j>=0:
        segment=segment[:j]+repl+segment[j+len(pat):]
        changed=True
        break
if changed: s=s[:lo]+segment+s[ni:]

# Add a durable audit trail for order corrections and cancellations.
audit=r'''
    private fun fnbAuditAdd(action:String,sale:FnbSale,newQty:Int){
        val clean=listOf(user,action,sale.tv,sale.product).map{it.replace("|","/").replace("\n"," ")}
        val line=listOf(System.currentTimeMillis().toString(),clean[0],clean[1],clean[2],clean[3],
            sale.qty.toString(),newQty.toString(),sale.orderId.toString()).joinToString("|")
        val old=prefs.getString("fnb_change_audit","")?:""
        prefs.edit().putString("fnb_change_audit",listOf(old,line).filter{it.isNotBlank()}.joinToString("\n")).apply()
    }
    private fun fnbSalesReportPage(){
        title("LAPORAN PENJUALAN F&B","Ringkasan penjualan F&B pada shift yang sedang berjalan.")
        val start=prefs.getLong("active_shift_started_at",prefs.getLong("shift_started_at",0L))
        val rows=fnbSales().filter{it.orderId>=start}.sortedByDescending{it.orderId}
        val revenue=rows.sumOf{it.qty*it.unitPrice}
        val c=card()
        c.addView(label("KARYAWAN SHIFT: "+(prefs.getString("active_shift_employee","")?:"Belum tercatat"),13f,cyan,true))
        c.addView(label("JUMLAH ITEM TERJUAL: "+rows.sumOf{it.qty}+" pcs",13f,white,true))
        c.addView(label("TOTAL PENJUALAN F&B",12f,muted))
        c.addView(label("Rp"+rupiah(revenue),24f,green,true))
        content.addView(c);gap(content,8)
        content.addView(label("PENJUALAN PER PRODUK",15f,white,true))
        rows.groupBy{it.product}.forEach{(name,items)->
            content.addView(label(name+" • "+items.sumOf{it.qty}+" pcs • Rp"+rupiah(items.sumOf{it.qty*it.unitPrice}),13f,muted))
        }
        if(rows.isEmpty())content.addView(label("Belum ada penjualan F&B pada shift ini.",12f,muted))
        content.addView(label("PENJUALAN PER KARYAWAN",15f,white,true))
        rows.groupBy{it.employee}.forEach{(employee,items)->
            content.addView(label(employee+" • "+items.sumOf{it.qty}+" pcs • Rp"+rupiah(items.sumOf{it.qty*it.unitPrice}),13f,muted))
        }
        content.addView(btn("LIHAT RIWAYAT PESANAN",blue){showFnbHistoryDialog()})
        content.addView(btn("KEMBALI KE KELOLA F&B",panel){tab="F&B";foodTvContext=null;render()})
    }

    private fun fnbAuditPage(){
        title("RIWAYAT KOREKSI F&B","Catatan edit dan pembatalan pesanan beserta karyawan yang melakukannya.")
        val rows=(prefs.getString("fnb_change_audit","")?:"").lines().filter{it.isNotBlank()}.sortedByDescending{it.substringBefore("|").toLongOrNull()?:0L}
        if(rows.isEmpty())content.addView(label("Belum ada koreksi atau pembatalan pesanan.",13f,muted))
        rows.take(100).forEach{line->
            val a=line.split("|")
            if(a.size>=8){
                val c=card()
                c.addView(label(a[2]+" • "+a[3],14f,white,true))
                c.addView(label("Produk: "+a[4]+" • Karyawan: "+a[1],12f,cyan,true))
                c.addView(label("Jumlah: "+a[5]+" → "+a[6],12f,muted))
                c.addView(label("Waktu: "+SimpleDateFormat("dd/MM/yyyy HH:mm",Locale("id","ID")).format(Date(a[0].toLongOrNull()?:0L)),11f,muted))
                content.addView(c)
            }
        }
        content.addView(btn("KEMBALI KE KELOLA F&B",panel){tab="F&B";foodTvContext=null;render()})
    }
'''
if "private fun fnbAuditAdd(" not in s:
    marker="    private fun foodPage(){"
    if marker not in s: raise SystemExit("foodPage insertion marker missing")
    s=s.replace(marker,audit+"\n"+marker,1)

# Employees may correct their own orders; Owner may correct any order.
s=s.replace('''        if(role!="Owner"){Toast.makeText(this,"Hanya Owner yang boleh mengubah transaksi",Toast.LENGTH_LONG).show();return}
        val rows=fnbSales();val index=rows.indexOfFirst{it.id==id};if(index<0)return
        val old=rows[index];''',
'''        val rows=fnbSales();val index=rows.indexOfFirst{it.id==id};if(index<0)return
        val old=rows[index]
        if(role!="Owner"&&!old.employee.equals(user,true)){Toast.makeText(this,"Karyawan hanya boleh mengoreksi pesanan miliknya sendiri",Toast.LENGTH_LONG).show();return}
        ''',1)
s=s.replace('''        if(role!="Owner"){Toast.makeText(this,"Hanya Owner yang boleh membatalkan transaksi",Toast.LENGTH_LONG).show();return}
        val rows=fnbSales();val index=rows.indexOfFirst{it.id==id};if(index<0)return
        val sale=rows[index]''',
'''        val rows=fnbSales();val index=rows.indexOfFirst{it.id==id};if(index<0)return
        val sale=rows[index]
        if(role!="Owner"&&!sale.employee.equals(user,true)){Toast.makeText(this,"Karyawan hanya boleh membatalkan pesanan miliknya sendiri",Toast.LENGTH_LONG).show();return}''',1)

# Record who changed an order, preserving the existing stock and bill adjustment logic.
edit_old='saveFnbSales(rows);render()'
edit_new='saveFnbSales(rows);fnbAuditAdd("EDIT",old,newQty);render()'
if edit_old not in s: raise SystemExit("F&B edit save anchor missing")
# Restrict replacement to editFnbSale body.
a=s.find("    private fun editFnbSale("); b=s.find("\n    private fun cancelFnbSale(",a)
if a<0 or b<0: raise SystemExit("F&B edit/cancel functions not found")
body=s[a:b]
if edit_old not in body: raise SystemExit("F&B edit audit anchor missing")
body=body.replace(edit_old,edit_new,1);s=s[:a]+body+s[b:]
a=s.find("    private fun cancelFnbSale("); b=s.find("\n    private fun ",a+10)
if a<0 or b<0: raise SystemExit("F&B cancel function not found")
body=s[a:b]
old_cancel='rows.removeAt(index);saveFnbSales(rows);render()'
new_cancel='rows.removeAt(index);saveFnbSales(rows);fnbAuditAdd("BATAL",sale,0);render()'
if old_cancel not in body: raise SystemExit("F&B cancel audit anchor missing")
body=body.replace(old_cancel,new_cancel,1);s=s[:a]+body+s[b:]

# Cart additions use recipe-backed available portions, not the legacy product.stock field.
add_cart=r'''    private fun addToFnbCart(i:Int,tv:String?){
        val ps=products();if(i !in ps.indices)return
        val p=ps[i];val targetTv=tv?:"Kasir"
        if(fnbCart.isNotEmpty()&&fnbCartTv!=targetTv){Toast.makeText(this,"Selesaikan keranjang TV sebelumnya terlebih dahulu",Toast.LENGTH_LONG).show();return}
        if(fnbRecipe(p.name).isEmpty()){Toast.makeText(this,"Resep produk belum diatur oleh Owner",Toast.LENGTH_LONG).show();return}
        val already=fnbCart.filter{it.product==p.name}.sumOf{it.qty}
        val available=(fnbAvailableCount(p.name)-already).coerceAtLeast(0)
        if(available<=0){Toast.makeText(this,"Stok bahan tidak mencukupi",Toast.LENGTH_SHORT).show();return}
        val qty=field("Jumlah porsi","1",true);val box=dialogColumn();box.addView(qty)
        AlertDialog.Builder(this).setTitle("Tambah "+p.name)
            .setMessage("Stok tersedia untuk ditambahkan: "+available+" porsi")
            .setView(box).setPositiveButton("TAMBAHKAN"){_,_->
                val q=qty.text.toString().toIntOrNull()?:0
                if(q<=0||q>available){Toast.makeText(this,"Jumlah melebihi stok bahan",Toast.LENGTH_SHORT).show();return@setPositiveButton}
                val candidate=fnbCart.toMutableList()
                val old=candidate.indexOfFirst{it.product==p.name}
                if(old>=0)candidate[old]=candidate[old].copy(qty=candidate[old].qty+q) else candidate.add(FnbCartItem(p.name,q,p.price))
                if(!canConsumeFnbCart(candidate)){Toast.makeText(this,"Stok bahan gabungan tidak cukup",Toast.LENGTH_LONG).show();return@setPositiveButton}
                fnbCart.clear();fnbCart.addAll(candidate);fnbCartTv=targetTv;render()
            }.setNegativeButton("BATAL",null).show()
    }
'''
s=replace_function(s,"addToFnbCart",add_cart)

# Split the F&B page: card TV = ordering only; bottom tab = product, stock and report management.
food=r'''    private fun foodPage(){
        val tvContext=foodTvContext
        if(tvContext!=null){
            title("PESAN F&B • "+tvContext,"Pilih menu, atur jumlah, lalu masukkan ke tagihan TV ini.")
            content.addView(btn("← KEMBALI KE KARTU TV",panel){foodTvContext=null;tab="Beranda";render()})
            if(fnbCart.isNotEmpty()&&fnbCartTv!=tvContext){
                content.addView(label("Keranjang masih terhubung ke "+(fnbCartTv?:"TV lain")+". Selesaikan atau kosongkan dahulu.",13f,red,true))
                content.addView(btn("KOSONGKAN KERANJANG",red){fnbCart.clear();fnbCartTv=null;render()})
                return
            }
            content.addView(label("DAFTAR MENU",16f,white,true))
            val categories=listOf("Semua","Minuman","Makanan Ringan","Snack","Lainnya")
            val catRow=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
            categories.forEach{cat->catRow.addView(btn(if(selectedFnbCategory==cat)"✓ "+cat else cat,
                if(selectedFnbCategory==cat)blue else panel){selectedFnbCategory=cat;render()},
                LinearLayout.LayoutParams(0,-2,1f))}
            content.addView(catRow)
            val ps=products()
            val visible=ps.withIndex().filter{selectedFnbCategory=="Semua"||fnbCategory(it.value.name)==selectedFnbCategory}
            if(visible.isEmpty())content.addView(label("Belum ada produk pada kategori ini.",12f,muted))
            visible.forEach{entry->
                val i=entry.index;val product=entry.value
                val recipeReady=fnbRecipe(product.name).isNotEmpty()
                val available=if(recipeReady)fnbAvailableCount(product.name) else 0
                val qty=fnbCart.firstOrNull{it.product==product.name}?.qty?:0
                val c=card()
                val row=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL;gravity=Gravity.CENTER_VERTICAL}
                val info=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL;layoutParams=LinearLayout.LayoutParams(0,-2,1f)}
                info.addView(label(product.name,15f,white,true))
                info.addView(label("Rp"+rupiah(product.price),13f,cyan,true))
                info.addView(label(if(!recipeReady)"Resep belum diatur" else "Tersedia "+available+" porsi",11f,if(available<=5)yellow else green))
                row.addView(info)
                if(qty>0){
                    row.addView(btn("−",panel){changeFnbCartQty(product.name,-1)})
                    row.addView(label(" "+qty+" ",14f,white,true))
                }
                row.addView(btn(if(available>qty)"＋ TAMBAH" else "HABIS",if(available>qty)green else panel){
                    if(available>qty)addToFnbCart(i,tvContext) else Toast.makeText(this,"Stok bahan tidak mencukupi",Toast.LENGTH_SHORT).show()
                })
                c.addView(row);content.addView(c);gap(content,5)
            }
            val cart=card()
            cart.addView(label("KERANJANG • "+tvContext,16f,white,true))
            if(fnbCart.isEmpty())cart.addView(label("Belum ada pesanan.",12f,muted))
            else{
                fnbCart.forEach{item->
                    val row=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL;gravity=Gravity.CENTER_VERTICAL}
                    row.addView(label(item.product+" × "+item.qty,13f,white,true),LinearLayout.LayoutParams(0,-2,1f))
                    row.addView(label("Rp"+rupiah(item.qty*item.unitPrice),12f,cyan,true))
                    row.addView(btn("−",panel){changeFnbCartQty(item.product,-1)})
                    row.addView(btn("+",blue){changeFnbCartQty(item.product,1)})
                    cart.addView(row)
                }
                val total=fnbCart.sumOf{it.qty*it.unitPrice}
                cart.addView(label("TOTAL PESANAN",11f,muted))
                cart.addView(label("Rp"+rupiah(total),23f,green,true))
                cart.addView(btn("MASUKKAN KE TAGIHAN "+tvContext.uppercase(Locale.getDefault()),green){checkoutFnbCart()})
                cart.addView(btn("KOSONGKAN KERANJANG",panel){fnbCart.clear();fnbCartTv=null;render()})
            }
            content.addView(cart)
            return
        }

        title("KELOLA F&B","Pengaturan produk, persediaan bahan, dan laporan penjualan.")
        val summary=card()
        summary.addView(label("DS BILING • FOOD & BEVERAGE",16f,white,true))
        summary.addView(label(products().size.toString()+" PRODUK • "+fnbIngredients().size+" JENIS BAHAN",12f,cyan))
        content.addView(summary);gap(content,8)
        if(role=="Owner"){
            val manage=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
            manage.addView(btn("+ TAMBAH / EDIT PRODUK",purple){productEditor()},LinearLayout.LayoutParams(0,-2,1f))
            manage.addView(btn("BAHAN & STOK",blue){fnbIngredientSettings()},LinearLayout.LayoutParams(0,-2,1f))
            content.addView(manage)
            content.addView(btn("ATUR RESEP PRODUK",panel){fnbRecipeSettings()})
            content.addView(btn("UPDATE STOK BAHAN MASUK",green){fnbIngredientSettings()})
            content.addView(btn("DAFTAR MENU STOK HABIS",red){fnbOutOfStockPage()})
        }
        content.addView(label("DAFTAR PRODUK & STOK TERSEDIA",15f,white,true))
        products().forEach{product->
            val available=if(fnbRecipe(product.name).isEmpty())0 else fnbAvailableCount(product.name)
            val c=card()
            c.addView(label(product.name,14f,white,true))
            c.addView(label("Harga jual Rp"+rupiah(product.price)+" • "+(if(fnbRecipe(product.name).isEmpty())"Resep belum diatur" else "Stok "+available+" porsi"),12f,if(available<=5)yellow else green))
            content.addView(c);gap(content,5)
        }
        content.addView(btn("RIWAYAT PESANAN & KOREKSI F&B",blue){showFnbHistoryDialog()})
        content.addView(btn("RIWAYAT EDIT / PEMBATALAN PESANAN",panel){fnbAuditPage()})
        content.addView(btn("LAPORAN PENJUALAN F&B",green){fnbSalesReportPage()})
    }
'''
s=replace_function(s,"foodPage",food)

# Orders placed from a TV card always attach to that TV's bill, even if the rental timer is not running yet.
old='val linkedToRental=linkedIndex>=0 && timerState(linkedIndex)!="IDLE"'
if old in s: s=s.replace(old,'val linkedToRental=linkedIndex>=0',1)
elif 'val linkedToRental=linkedIndex>=0' not in s: raise SystemExit("F&B checkout TV-link condition missing")

# Return to the TV dashboard after an order from a TV card is successfully saved.
old='''prefs.edit().putLong("pay_fnb_order_"+fnbOrderId,bill.id).apply()
            fnbCart.clear();fnbCartTv=null;render()'''
new='''prefs.edit().putLong("pay_fnb_order_"+fnbOrderId,bill.id).apply()
            fnbCart.clear();fnbCartTv=null
            if(linkedToRental&&foodTvContext!=null){foodTvContext=null;tab="Beranda"}
            render()'''
if old in s: s=s.replace(old,new,1)
elif 'if(linkedToRental&&foodTvContext!=null)' not in s: raise SystemExit("F&B checkout completion anchor missing")

# Keep the checkout confirmation consistent with the TV-card ordering flow.
s=s.replace('setPositiveButton("Simpan & Cetak"){_,_->','setPositiveButton(if(fnbCartTv!=null)"Masukkan ke Tagihan" else "Simpan & Cetak"){_,_->',1)

# Keep payment totals, stock, and sales synchronized if a correction is rejected.
edit_old='''            if(!adjustRecipeStock(old.product,delta)){Toast.makeText(this,"Gagal menyesuaikan stok bahan",Toast.LENGTH_LONG).show();return@setPositiveButton}
            if(old.shiftId==prefs.getLong("shift_started_at",0L)) updateShiftCounters(old.product,delta,delta*old.unitPrice)
            if(!payAdjustFnbOrder(old.orderId,delta*old.unitPrice))return@setPositiveButton'''
edit_new='''            if(!payAdjustFnbOrder(old.orderId,delta*old.unitPrice))return@setPositiveButton
            if(!adjustRecipeStock(old.product,delta)){
                payAdjustFnbOrder(old.orderId,-delta*old.unitPrice)
                Toast.makeText(this,"Gagal menyesuaikan stok bahan; tagihan dikembalikan seperti semula",Toast.LENGTH_LONG).show()
                return@setPositiveButton
            }
            if(old.shiftId==prefs.getLong("shift_started_at",0L)) updateShiftCounters(old.product,delta,delta*old.unitPrice)'''
if edit_old in s: s=s.replace(edit_old,edit_new,1)
cancel_old='''            if(!adjustRecipeStock(sale.product,-sale.qty)){Toast.makeText(this,"Gagal mengembalikan stok bahan",Toast.LENGTH_LONG).show();return@setPositiveButton}
            if(sale.shiftId==prefs.getLong("shift_started_at",0L)) updateShiftCounters(sale.product,-sale.qty,-sale.qty*sale.unitPrice)
            if(!payAdjustFnbOrder(sale.orderId,-sale.qty*sale.unitPrice))return@setPositiveButton'''
cancel_new='''            if(!payAdjustFnbOrder(sale.orderId,-sale.qty*sale.unitPrice))return@setPositiveButton
            if(!adjustRecipeStock(sale.product,-sale.qty)){
                payAdjustFnbOrder(sale.orderId,sale.qty*sale.unitPrice)
                Toast.makeText(this,"Gagal mengembalikan stok bahan; tagihan dikembalikan seperti semula",Toast.LENGTH_LONG).show()
                return@setPositiveButton
            }
            if(sale.shiftId==prefs.getLong("shift_started_at",0L)) updateShiftCounters(sale.product,-sale.qty,-sale.qty*sale.unitPrice)'''
if cancel_old in s: s=s.replace(cancel_old,cancel_new,1)

p.write_text(s,encoding="utf-8")
print("DS BILING F&B split applied: TV card order-only flow, management-only bottom tab, TV bill linking and correction audit.")
