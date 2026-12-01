from pathlib import Path
import sys

root = Path(sys.argv[1])
remote = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
tvserver = root / "tvserver/src/main/java/id/dsgame/tvserver/TvServerService.kt"
s = remote.read_text()

def rep(old, new):
    global s
    if old not in s:
        raise SystemExit("Patch target not found: " + old[:100].replace("\n", " "))
    s = s.replace(old, new, 1)

rep('    private var selectedTv = 0\n', '    private var selectedTv = 0\n    private var foodTvContext: String? = null\n')
rep('    private data class Product(val name:String, val cost:Int, val price:Int, val stock:Int)\n', '''    private data class Product(val name:String, val cost:Int, val price:Int, val stock:Int)
    private data class FnbSale(val id:Long, val product:String, val qty:Int, val unitPrice:Int, val employee:String, val tv:String, val shiftId:Long)
''')
rep('        if (!prefs.contains("names")) saveTvs(listOf("TV 01"),listOf(""),listOf("8765"),listOf("60"))\n', '        if (!prefs.contains("names")) saveTvs(listOf("TV 01"),listOf(""),listOf("8765"),listOf("60"))\n        if (!prefs.contains("shift_started_at")) prefs.edit().putLong("shift_started_at",System.currentTimeMillis()).apply()\n')
rep('    private fun field(hintText:String,value:String="",numeric:Boolean=false)=EditText(this).apply{hint=hintText;setText(value);setSingleLine(true);setTextColor(white);setHintTextColor(muted);setPadding(dp(10),dp(8),dp(10),dp(8));if(numeric)inputType=InputType.TYPE_CLASS_NUMBER}\n', '''    private fun field(hintText:String,value:String="",numeric:Boolean=false)=EditText(this).apply{
        hint=hintText;setText(value);setSingleLine(true);setTextColor(white);setHintTextColor(muted)
        setPadding(dp(12),dp(10),dp(12),dp(10));background=android.graphics.drawable.GradientDrawable().apply{setColor(panel2);cornerRadius=dp(8).toFloat();setStroke(dp(1),Color.rgb(75,105,150))}
        if(numeric)inputType=InputType.TYPE_CLASS_NUMBER
    }
    private fun dialogColumn()=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL;setPadding(dp(14),dp(12),dp(14),dp(12));setBackgroundColor(navy)}
    private fun fnbSales():MutableList<FnbSale> = prefs.getString("fnb_sales","")!!.lines().filter{it.isNotBlank()}.mapNotNull{line->
        val a=line.split("|");if(a.size==7) FnbSale(a[0].toLongOrNull()?:0L,a[1],a[2].toIntOrNull()?:0,a[3].toIntOrNull()?:0,a[4],a[5],a[6].toLongOrNull()?:0L) else null
    }.toMutableList()
    private fun saveFnbSales(rows:List<FnbSale>){prefs.edit().putString("fnb_sales",rows.joinToString("\\n"){listOf(it.id,it.product.replace("|","/"),it.qty,it.unitPrice,it.employee.replace("|","/"),it.tv.replace("|","/"),it.shiftId).joinToString("|")}).apply()}
    private fun updateShiftCounters(productName:String, qtyDelta:Int, revenueDelta:Int){
        val index=products().indexOfFirst{it.name==productName}
        if(index>=0){prefs.edit().putInt("sales_$index",(prefs.getInt("sales_$index",0)+qtyDelta).coerceAtLeast(0)).putInt("revenue_$index",(prefs.getInt("revenue_$index",0)+revenueDelta).coerceAtLeast(0)).apply()}
    }
''')
rep('setOnClickListener{tab=t;render()}},LinearLayout.LayoutParams(0,-2,1f))}', 'setOnClickListener{tab=t;if(t=="F&B")foodTvContext=null;render()}},LinearLayout.LayoutParams(0,-2,1f))}')
rep('            row.addView(info);row.addView(btn("Menu",green){tvControl(i)});c.addView(row);content.addView(c);gap(content,7)\n', '''            row.addView(info)
            val actions=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL}
            actions.addView(btn("Menu TV",green){tvControl(i)})
            actions.addView(btn("F&B",purple){foodTvContext=n;tab="F&B";render()})
            row.addView(actions);c.addView(row);content.addView(c);gap(content,7)
''')
rep('val n=field("Nama TV");val ip=field("IP TV");val p=field("Port","8765",true)\n        val box=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL};box.addView(n);box.addView(ip);box.addView(p)', 'val n=field("Nama TV");val ip=field("IP TV");val p=field("Port","8765",true)\n        val box=dialogColumn();box.addView(n);gap(box,8);box.addView(ip);gap(box,8);box.addView(p)')
rep('val host=ips().getOrElse(i){""};val port=ports().getOrElse(i){"8765"};val box=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL}', 'val host=ips().getOrElse(i){""};val port=ports().getOrElse(i){"8765"};val box=dialogColumn()')

start=s.index('    private fun foodPage(){')
end=s.index('    private fun closeShift(){', start)
new = '''    private fun foodPage(){
        val tvContext=foodTvContext
        title(if(tvContext==null)"Pesanan & Stok F&B" else "Pesanan F&B • \${tvContext}", "Pilih produk untuk transaksi. Transaksi yang salah bisa diedit atau dibatalkan.")
        if(tvContext!=null) content.addView(btn("← Kembali ke Dashboard TV",panel){foodTvContext=null;tab="Beranda";render()})
        val ps=products()
        if(ps.isEmpty()) content.addView(label("Belum ada produk F&B. Tambahkan produk melalui pengaturan Owner.",13f,muted))
        ps.forEachIndexed{i,p->
            val c=card();val row=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL;gravity=Gravity.CENTER_VERTICAL}
            val info=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL;layoutParams=LinearLayout.LayoutParams(0,-2,1f)}
            info.addView(label(p.name,16f,white,true))
            info.addView(label("Harga jual Rp\${rupiah(p.price)}",12f,cyan))
            info.addView(label("Stok tersedia: \${p.stock}",13f,if(p.stock<=5)red else green,true))
            row.addView(info);row.addView(btn("+ Jual",green){sellProduct(i,tvContext)});c.addView(row);content.addView(c);gap(content,7)
        }
        if(role=="Owner")content.addView(btn("+ Tambah / Edit Produk",purple){productEditor()})
        content.addView(label("RIWAYAT TRANSAKSI F&B",16f,white,true));gap(content,5)
        val sales=fnbSales().sortedByDescending{it.id}
        if(sales.isEmpty()) content.addView(label("Belum ada transaksi F&B.",13f,muted))
        sales.forEach{sale->
            val c=card();val row=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL;gravity=Gravity.CENTER_VERTICAL}
            val info=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL;layoutParams=LinearLayout.LayoutParams(0,-2,1f)}
            info.addView(label("\${sale.product} × \${sale.qty}",14f,white,true))
            info.addView(label("\${sale.tv} • \${sale.employee} • \${SimpleDateFormat("dd/MM HH:mm",Locale.US).format(Date(sale.id))}",11f,muted))
            info.addView(label("Total Rp\${rupiah(sale.qty*sale.unitPrice)}",12f,cyan,true))
            row.addView(info);row.addView(btn("Edit",blue){editFnbSale(sale.id)});row.addView(btn("Batal",red){cancelFnbSale(sale.id)})
            c.addView(row);content.addView(c);gap(content,5)
        }
    }
    private fun sellProduct(i:Int,tv:String?){
        val ps=products();if(i !in ps.indices)return
        val p=ps[i];if(p.stock<=0){Toast.makeText(this,"Stok habis",Toast.LENGTH_SHORT).show();return}
        val qty=field("Jumlah","1",true);val box=dialogColumn();box.addView(qty)
        AlertDialog.Builder(this).setTitle("Penjualan \${p.name}").setView(box).setPositiveButton("Simpan Transaksi"){_,_->
            val q=qty.text.toString().toIntOrNull()?:0
            if(q>0&&q<=p.stock){
                ps[i]=p.copy(stock=p.stock-q);saveProducts(ps)
                val shift=prefs.getLong("shift_started_at",0L)
                val sale=FnbSale(System.currentTimeMillis(),p.name,q,p.price,user,tv?:"Kasir",shift)
                val rows=fnbSales();rows.add(sale);saveFnbSales(rows);updateShiftCounters(p.name,q,q*p.price);render()
            }else Toast.makeText(this,"Jumlah melebihi stok",Toast.LENGTH_SHORT).show()
        }.setNegativeButton("Batal",null).show()
    }
    private fun editFnbSale(id:Long){
        val rows=fnbSales();val index=rows.indexOfFirst{it.id==id};if(index<0)return
        val old=rows[index];val input=field("Jumlah baru",old.qty.toString(),true);val box=dialogColumn();box.addView(input)
        AlertDialog.Builder(this).setTitle("Edit transaksi \${old.product}").setMessage("Gunakan jika jumlah transaksi salah atau pembayaran gagal.").setView(box).setPositiveButton("Simpan Perubahan"){_,_->
            val newQty=input.text.toString().toIntOrNull()?:-1
            val ps=products();val pi=ps.indexOfFirst{it.name==old.product}
            if(newQty<0||pi<0){Toast.makeText(this,"Data transaksi tidak valid",Toast.LENGTH_SHORT).show();return@setPositiveButton}
            val delta=newQty-old.qty
            if(delta>ps[pi].stock){Toast.makeText(this,"Stok tidak cukup untuk perubahan ini",Toast.LENGTH_SHORT).show();return@setPositiveButton}
            ps[pi]=ps[pi].copy(stock=ps[pi].stock-delta);saveProducts(ps)
            if(old.shiftId==prefs.getLong("shift_started_at",0L)) updateShiftCounters(old.product,delta,delta*old.unitPrice)
            if(newQty==0) rows.removeAt(index) else rows[index]=old.copy(qty=newQty)
            saveFnbSales(rows);render()
        }.setNegativeButton("Batal",null).show()
    }
    private fun cancelFnbSale(id:Long){
        val rows=fnbSales();val index=rows.indexOfFirst{it.id==id};if(index<0)return
        val sale=rows[index]
        AlertDialog.Builder(this).setTitle("Batalkan transaksi?").setMessage("\${sale.product} × \${sale.qty} akan dikembalikan ke stok. Gunakan untuk transaksi gagal atau salah input.").setPositiveButton("Ya, Batalkan"){_,_->
            val ps=products();val pi=ps.indexOfFirst{it.name==sale.product}
            if(pi>=0){ps[pi]=ps[pi].copy(stock=ps[pi].stock+sale.qty);saveProducts(ps)}
            if(sale.shiftId==prefs.getLong("shift_started_at",0L)) updateShiftCounters(sale.product,-sale.qty,-sale.qty*sale.unitPrice)
            rows.removeAt(index);saveFnbSales(rows);render()
        }.setNegativeButton("Jangan",null).show()
    }
    private fun productEditor(){
        val name=field("Nama produk");val cost=field("Harga pokok (Rp)","0",true);val price=field("Harga jual (Rp)","0",true);val stock=field("Stok awal","0",true)
        val box=dialogColumn();listOf(name,cost,price,stock).forEach{box.addView(it);gap(box,7)}
        AlertDialog.Builder(this).setTitle("Produk F&B Baru").setView(box).setPositiveButton("Simpan"){_,_->
            val productName=name.text.toString().trim()
            if(productName.isNotBlank()){val ps=products();ps.add(Product(productName,cost.text.toString().toIntOrNull()?:0,price.text.toString().toIntOrNull()?:0,stock.text.toString().toIntOrNull()?:0));saveProducts(ps);render()}
        }.setNegativeButton("Batal",null).show()
    }

'''
s = s[:start] + new + s[end:]
rep('            ps.indices.forEach{i->prefs.edit().putInt("sales_$i",0).putInt("revenue_$i",0).apply()}\n', '            ps.indices.forEach{i->prefs.edit().putInt("sales_$i",0).putInt("revenue_$i",0).apply()}\n            prefs.edit().putLong("shift_started_at",System.currentTimeMillis()).apply()\n')
rep('val box=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL};box.addView(owner);box.addView(staff);box.addView(name)', 'val box=dialogColumn();box.addView(owner);gap(box,7);box.addView(staff);gap(box,7);box.addView(name)')
rep('val box=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL};box.addView(rate);box.addView(los)', 'val box=dialogColumn();box.addView(rate);gap(box,7);box.addView(los)')
remote.write_text(s)

t = tvserver.read_text()
if 'import android.graphics.Typeface\n' not in t:
    t=t.replace('import android.graphics.PixelFormat\n','import android.graphics.PixelFormat\nimport android.graphics.Typeface\n')
t=t.replace('it.setTextColor(Color.WHITE); it.textSize = 24f; it.gravity = Gravity.CENTER','it.setTextColor(Color.WHITE); it.textSize = 27f; it.typeface = Typeface.DEFAULT_BOLD; it.setShadowLayer(3f, 0f, 2f, Color.BLACK); it.gravity = Gravity.CENTER')
t=t.replace('                    textSize = 20f\n','                    textSize = 24f\n                    typeface = Typeface.DEFAULT_BOLD\n                    setShadowLayer(3f, 0f, 2f, Color.BLACK)\n')
t=t.replace('                text = text\n','                this.text = text\n')
tvserver.write_text(t)
print("DS GAME UI/F&B patch applied")
