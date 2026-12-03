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
    private data class FnbSale(val id:Long, val product:String, val qty:Int, val unitPrice:Int, val employee:String, val tv:String, val shiftId:Long, val orderId:Long=id)
    private data class FnbCartItem(val product:String,val qty:Int,val unitPrice:Int)
    private val fnbCart=mutableListOf<FnbCartItem>()
    private var fnbCartTv:String?=null
''')
rep('        if (!prefs.contains("names")) saveTvs(listOf("TV 01"),listOf(""),listOf("8765"),listOf("60"))\n', '        if (!prefs.contains("names")) saveTvs(listOf("TV 01"),listOf(""),listOf("8765"),listOf("60"))\n        if (!prefs.contains("shift_started_at")) prefs.edit().putLong("shift_started_at",System.currentTimeMillis()).apply()\n')
rep('    private fun field(hintText:String,value:String="",numeric:Boolean=false)=EditText(this).apply{hint=hintText;setText(value);setSingleLine(true);setTextColor(white);setHintTextColor(muted);setPadding(dp(10),dp(8),dp(10),dp(8));if(numeric)inputType=InputType.TYPE_CLASS_NUMBER}\n', '''    private fun field(hintText:String,value:String="",numeric:Boolean=false)=EditText(this).apply{
        hint=hintText;setText(value);setSingleLine(true);setTextColor(white);setHintTextColor(muted)
        setPadding(dp(12),dp(10),dp(12),dp(10));background=android.graphics.drawable.GradientDrawable().apply{setColor(panel2);cornerRadius=dp(8).toFloat();setStroke(dp(1),Color.rgb(75,105,150))}
        if(numeric)inputType=InputType.TYPE_CLASS_NUMBER
    }
    private fun dialogColumn()=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL;setPadding(dp(14),dp(12),dp(14),dp(12));setBackgroundColor(navy)}
    private fun fnbSales():MutableList<FnbSale> = prefs.getString("fnb_sales","")!!.lines().filter{it.isNotBlank()}.mapNotNull{line->
        val a=line.split("|");if(a.size>=7) FnbSale(a[0].toLongOrNull()?:0L,a[1],a[2].toIntOrNull()?:0,a[3].toIntOrNull()?:0,a[4],a[5],a[6].toLongOrNull()?:0L,if(a.size>=8)a[7].toLongOrNull()?:a[0].toLongOrNull()?:0L else a[0].toLongOrNull()?:0L) else null
    }.toMutableList()
    private fun saveFnbSales(rows:List<FnbSale>){prefs.edit().putString("fnb_sales",rows.joinToString("\\n"){listOf(it.id,it.product.replace("|","/"),it.qty,it.unitPrice,it.employee.replace("|","/"),it.tv.replace("|","/"),it.shiftId,it.orderId).joinToString("|")}).apply()}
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
        title(if(tvContext==null)"Pesanan & Stok F&B" else "Pesanan F&B • ${tvContext}", "Tambahkan beberapa produk ke keranjang, lalu cetak satu struk thermal.")
        if(tvContext!=null) content.addView(btn("← Kembali ke Dashboard TV",panel){foodTvContext=null;tab="Beranda";render()})
        val ps=products()
        if(ps.isEmpty()) content.addView(label("Belum ada produk F&B. Tambahkan produk melalui pengaturan Owner.",13f,muted))
        ps.forEachIndexed{i,p->
            val c=card();val row=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL;gravity=Gravity.CENTER_VERTICAL}
            val info=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL;layoutParams=LinearLayout.LayoutParams(0,-2,1f)}
            info.addView(label(p.name,16f,white,true))
            info.addView(label("Harga jual Rp${rupiah(p.price)}",12f,cyan))
            info.addView(label("Stok tersedia: ${p.stock}",13f,if(p.stock<=5)red else green,true))
            row.addView(info);row.addView(btn("+ Keranjang",green){addToFnbCart(i,tvContext)});c.addView(row);content.addView(c);gap(content,7)
        }
        if(role=="Owner")content.addView(btn("+ Tambah / Edit Produk",purple){productEditor()})
        content.addView(label("KERANJANG PESANAN",16f,white,true));gap(content,5)
        if(fnbCart.isEmpty())content.addView(label("Keranjang masih kosong.",13f,muted))
        else{
            fnbCart.forEach{item->
                val row=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL;gravity=Gravity.CENTER_VERTICAL}
                val info=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL;layoutParams=LinearLayout.LayoutParams(0,-2,1f)}
                info.addView(label("${item.product} × ${item.qty}",14f,white,true))
                info.addView(label("Rp${rupiah(item.qty*item.unitPrice)}",12f,cyan))
                row.addView(info);row.addView(btn("Hapus",red){fnbCart.removeAll{it.product==item.product};if(fnbCart.isEmpty())fnbCartTv=null;render()})
                content.addView(row);gap(content,4)
            }
            val total=fnbCart.sumOf{it.qty*it.unitPrice}
            content.addView(label("TOTAL KERANJANG: Rp${rupiah(total)}",17f,green,true))
            content.addView(btn("PROSES & CETAK 1 STRUK THERMAL",green){checkoutFnbCart()})
            content.addView(btn("Kosongkan Keranjang",panel){fnbCart.clear();fnbCartTv=null;render()})
        }
        content.addView(label("RIWAYAT TRANSAKSI F&B",16f,white,true));gap(content,5)
        val sales=fnbSales().sortedByDescending{it.id}
        if(sales.isEmpty()) content.addView(label("Belum ada transaksi F&B.",13f,muted))
        sales.forEach{sale->
            val c=card();val row=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL;gravity=Gravity.CENTER_VERTICAL}
            val info=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL;layoutParams=LinearLayout.LayoutParams(0,-2,1f)}
            info.addView(label("${sale.product} × ${sale.qty}",14f,white,true))
            info.addView(label("${sale.tv} • ${sale.employee} • ${SimpleDateFormat("dd/MM HH:mm",Locale.US).format(Date(sale.orderId))}",11f,muted))
            info.addView(label("Total Rp${rupiah(sale.qty*sale.unitPrice)}",12f,cyan,true))
            row.addView(info)
            val actions=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL}
            if(!names().contains(sale.tv) && sale.id==sales.filter{it.orderId==sale.orderId}.minOf{it.id})actions.addView(btn("PRINT 1 STRUK F&B",green){showReceiptEditor(buildFnbReceipt(sales.filter{it.orderId==sale.orderId}))})
            actions.addView(btn("Edit",blue){editFnbSale(sale.id)})
            actions.addView(btn("Batal",red){cancelFnbSale(sale.id)})
            row.addView(actions)
            c.addView(row);content.addView(c);gap(content,5)
        }
    }
    private fun addToFnbCart(i:Int,tv:String?){
        val ps=products();if(i !in ps.indices)return
        val p=ps[i];val targetTv=tv?:"Kasir"
        if(fnbCart.isNotEmpty() && fnbCartTv!=targetTv){Toast.makeText(this,"Selesaikan atau kosongkan keranjang sebelum pindah TV",Toast.LENGTH_LONG).show();return}
        val already=fnbCart.filter{it.product==p.name}.sumOf{it.qty}
        val available=p.stock-already
        if(available<=0){Toast.makeText(this,"Stok tidak mencukupi",Toast.LENGTH_SHORT).show();return}
        val qty=field("Jumlah","1",true);val box=dialogColumn();box.addView(qty)
        AlertDialog.Builder(this).setTitle("Tambah ${p.name} ke keranjang").setMessage("Stok tersedia untuk ditambahkan: $available").setView(box).setPositiveButton("Tambah"){_,_->
            val q=qty.text.toString().toIntOrNull()?:0
            if(q<=0||q>available){Toast.makeText(this,"Jumlah melebihi stok",Toast.LENGTH_SHORT).show();return@setPositiveButton}
            val old=fnbCart.indexOfFirst{it.product==p.name}
            if(old>=0)fnbCart[old]=fnbCart[old].copy(qty=fnbCart[old].qty+q) else fnbCart.add(FnbCartItem(p.name,q,p.price))
            fnbCartTv=targetTv;render()
        }.setNegativeButton("Batal",null).show()
    }
    private fun checkoutFnbCart(){
        if(fnbCart.isEmpty())return
        val items=fnbCart.toList();val ps=products()
        for(item in items){val i=ps.indexOfFirst{it.name==item.product};if(i<0||ps[i].stock<item.qty){Toast.makeText(this,"Stok ${item.product} tidak cukup. Periksa kembali.",Toast.LENGTH_LONG).show();return}}
        val total=items.sumOf{it.qty*it.unitPrice}
        AlertDialog.Builder(this).setTitle("Proses transaksi F&B?").setMessage("${items.size} jenis produk • Total Rp${rupiah(total)}\\nSatu struk thermal akan dicetak.").setPositiveButton("Simpan & Cetak"){_,_->
            val orderTime=System.currentTimeMillis()
            val shift=prefs.getLong("shift_started_at",0L)
            val linkedTv=fnbCartTv
            val linkedIndex=names().indexOf(linkedTv ?: "")
            val linkedToRental=linkedIndex>=0 && timerState(linkedIndex)!="IDLE"
            val tv=if(linkedToRental) linkedTv!! else "Kasir"
            val employee=user
            val rows=fnbSales()
            val added=items.mapIndexed{index,item->
                val pi=ps.indexOfFirst{it.name==item.product}
                ps[pi]=ps[pi].copy(stock=ps[pi].stock-item.qty)
                updateShiftCounters(item.product,item.qty,item.qty*item.unitPrice)
                FnbSale(orderTime*100L+index,item.product,item.qty,item.unitPrice,employee,tv,shift,orderTime)
            }
            saveProducts(ps);rows.addAll(added);saveFnbSales(rows)
            fnbCart.clear();fnbCartTv=null;render()
            if(linkedToRental){
                Toast.makeText(this,"Pesanan F&B berhasil dimasukkan ke tagihan rental "+linkedTv+". Struk gabungan dicetak saat tagihan PS ditutup.",Toast.LENGTH_LONG).show()
            }else{
                showReceiptEditor(buildFnbReceipt(added))
            }
        }.setNegativeButton("Periksa lagi",null).show()
    }
    private fun sellProduct(i:Int,tv:String?){
        val ps=products();if(i !in ps.indices)return
        val p=ps[i];if(p.stock<=0){Toast.makeText(this,"Stok habis",Toast.LENGTH_SHORT).show();return}
        val qty=field("Jumlah","1",true);val box=dialogColumn();box.addView(qty)
        AlertDialog.Builder(this).setTitle("Penjualan ${p.name}").setView(box).setPositiveButton("Simpan Transaksi"){_,_->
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
        AlertDialog.Builder(this).setTitle("Edit transaksi ${old.product}").setMessage("Gunakan jika jumlah transaksi salah atau pembayaran gagal.").setView(box).setPositiveButton("Simpan Perubahan"){_,_->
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
        AlertDialog.Builder(this).setTitle("Batalkan transaksi?").setMessage("${sale.product} × ${sale.qty} akan dikembalikan ke stok. Gunakan untuk transaksi gagal atau salah input.").setPositiveButton("Ya, Batalkan"){_,_->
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

# Bluetooth ESC/POS thermal receipt printing for paired 58 mm printers
remote = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
manifest = root / "remote/src/main/AndroidManifest.xml"
s = remote.read_text()
def rrep(old, new):
    global s
    if old not in s: raise SystemExit("Receipt patch target missing: " + old[:80])
    s = s.replace(old, new, 1)
rrep("import android.app.Activity\n", """import android.app.Activity
import android.bluetooth.BluetoothAdapter
import android.bluetooth.BluetoothSocket
import android.content.Intent
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.net.Uri
""")
rrep("import java.net.HttpURLConnection\n", """import java.io.OutputStream
import java.nio.charset.Charset
import java.util.UUID
import java.net.HttpURLConnection
""")
rrep('    override fun onCreate(savedInstanceState:Bundle?){super.onCreate(savedInstanceState);ensureDefaults();showLogin()}\n',
'''    override fun onCreate(savedInstanceState:Bundle?){super.onCreate(savedInstanceState);ensureDefaults();showLogin()}

    override fun onActivityResult(requestCode:Int,resultCode:Int,data:Intent?){
        super.onActivityResult(requestCode,resultCode,data)
        if(requestCode==580 && resultCode==RESULT_OK){
            val uri=data?.data ?: return
            try { contentResolver.takePersistableUriPermission(uri,Intent.FLAG_GRANT_READ_URI_PERMISSION) } catch(_:Exception) {}
            prefs.edit().putString("receipt_logo_uri",uri.toString()).apply()
            Toast.makeText(this,"Logo struk berhasil dipilih",Toast.LENGTH_SHORT).show()
        }
    }
''')
# Riwayat transaksi sudah menampilkan satu tombol cetak per orderId pada tampilan keranjang.
rrep('val rows=fnbSales();rows.add(sale);saveFnbSales(rows);updateShiftCounters(p.name,q,q*p.price);render()',
'''val rows=fnbSales();rows.add(sale);saveFnbSales(rows);updateShiftCounters(p.name,q,q*p.price);render()
                showReceiptEditor(buildFnbReceipt(listOf(sale)))''')
rrep('val sections=listOf("Keamanan & Password","Kelola Produk F&B","Harga Rental & Paket LOS","Kelola TV","Laporan & Riwayat","Backup Data")',
'val sections=listOf("Keamanan & Password","Kelola Produk F&B","Edit Paket LOS","Kelola TV","Pesan Sambutan TV","Printer & Desain Struk","Laporan & Riwayat","Backup Data")')
rrep('"Laporan & Riwayat"->{tab="Tagihan";render()};else->backupInfo()',
'"Pesan Sambutan TV"->welcomeSettings();"Printer & Desain Struk"->printSettings();"Laporan & Riwayat"->{tab="Tagihan";render()};else->backupInfo()')
marker='    private fun backupInfo(){'
if marker not in s: raise SystemExit("Receipt insertion point missing")
extra = r'''    private fun printSettings(){
        title("Printer & Desain Struk","Thermal Bluetooth 58 mm • ESC/POS")
        content.addView(btn("Pilih Printer Bluetooth",blue){choosePrinter()})
        val mac=prefs.getString("receipt_printer_mac","") ?: ""
        content.addView(label(if(mac.isBlank())"Printer belum dipilih" else "Printer tersimpan: $mac",12f,muted))
        content.addView(btn("Cetak Tes Printer",green){showReceiptEditor("DS GAME\\nTES CETAK PRINTER\\nBluetooth 58 mm\\n\\nTerima kasih")})
        content.addView(btn("Pilih / Ganti Logo Struk",purple){
            val intent=Intent(Intent.ACTION_OPEN_DOCUMENT).apply{addCategory(Intent.CATEGORY_OPENABLE);type="image/*";addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION)}
            startActivityForResult(intent,580)
        })
        content.addView(label(if((prefs.getString("receipt_logo_uri","")?:"").isBlank())"Logo default: DS GAME" else "Logo gambar sudah dipilih",12f,muted))
        content.addView(btn("Edit Nama, Header & Ucapan",panel){editReceiptBranding()})
        content.addView(label("Pasangkan printer dari Pengaturan Bluetooth Android sebelum memilihnya di sini.",11f,muted))
    }
    private fun editReceiptBranding(){
        val name=field("Nama usaha",prefs.getString("receipt_name","DS GAME")!!)
        val header=field("Keterangan bawah nama",prefs.getString("receipt_header","RENTAL PLAYSTATION & CAFE")!!)
        val address=field("Alamat / nomor telepon",prefs.getString("receipt_address","")!!)
        val footer=field("Ucapan terima kasih",prefs.getString("receipt_footer","TERIMA KASIH")!!)
        val box=dialogColumn();listOf(name,header,address,footer).forEach{box.addView(it);gap(box,7)}
        AlertDialog.Builder(this).setTitle("Edit Desain Struk").setView(box).setPositiveButton("Simpan"){_,_->
            prefs.edit().putString("receipt_name",name.text.toString()).putString("receipt_header",header.text.toString()).putString("receipt_address",address.text.toString()).putString("receipt_footer",footer.text.toString()).apply()
            Toast.makeText(this,"Desain struk disimpan",Toast.LENGTH_SHORT).show()
        }.setNegativeButton("Batal",null).show()
    }
    private fun choosePrinter(){
        val adapter=BluetoothAdapter.getDefaultAdapter()
        if(adapter==null||!adapter.isEnabled){Toast.makeText(this,"Aktifkan Bluetooth terlebih dahulu",Toast.LENGTH_LONG).show();return}
        val devices=try{adapter.bondedDevices?.toList()?.sortedBy{it.name ?: it.address} ?: emptyList()}catch(e:SecurityException){emptyList()}
        if(devices.isEmpty()){AlertDialog.Builder(this).setTitle("Belum ada perangkat terpasang").setMessage("Pasangkan VSC TM-58UB melalui Pengaturan Bluetooth Android, lalu kembali.").setPositiveButton("Buka Bluetooth"){_,_->startActivity(Intent(android.provider.Settings.ACTION_BLUETOOTH_SETTINGS))}.setNegativeButton("Tutup",null).show();return}
        val labels=devices.map{"${it.name ?: "Printer Bluetooth"}\\n${it.address}"}.toTypedArray()
        AlertDialog.Builder(this).setTitle("Pilih Printer Thermal").setItems(labels){_,which->val d=devices[which];prefs.edit().putString("receipt_printer_mac",d.address).apply();Toast.makeText(this,"Printer dipilih: ${d.name ?: d.address}",Toast.LENGTH_SHORT).show()}.setNegativeButton("Batal",null).show()
    }
    private fun buildFnbReceipt(items:List<FnbSale>):String{
        if(items.isEmpty())return ""
        val first=items.first();val date=SimpleDateFormat("dd/MM/yyyy HH:mm",Locale("id","ID")).format(Date(first.orderId))
        val total=items.sumOf{it.qty*it.unitPrice}
        return buildString{
            appendLine(prefs.getString("receipt_name","DS GAME"));appendLine(prefs.getString("receipt_header","RENTAL PLAYSTATION & CAFE"))
            val address=prefs.getString("receipt_address","") ?: "";if(address.isNotBlank())appendLine(address)
            appendLine("--------------------------------");appendLine("STRUK PEMBAYARAN F&B");appendLine("No: FNB-${first.orderId}");appendLine("Tanggal: $date")
            appendLine("TV: ${first.tv}");appendLine("Kasir: ${first.employee}");appendLine("--------------------------------")
            items.forEach{item->appendLine(item.product);appendLine("${item.qty} x Rp${rupiah(item.unitPrice)} = Rp${rupiah(item.qty*item.unitPrice)}")}
            appendLine("--------------------------------");appendLine("TOTAL: Rp${rupiah(total)}")
            appendLine("--------------------------------");appendLine(prefs.getString("receipt_footer","TERIMA KASIH"))
        }
    }
    private fun showReceiptEditor(initial:String){
        val editor=EditText(this).apply{setText(initial);setTextColor(white);setHintTextColor(muted);textSize=13f;setSingleLine(false);minLines=12;gravity=Gravity.TOP;setPadding(dp(12),dp(10),dp(12),dp(10));background=android.graphics.drawable.GradientDrawable().apply{setColor(panel2);cornerRadius=dp(8).toFloat()}}
        val box=dialogColumn();box.addView(label("Periksa dan edit isi struk sebelum dicetak:",12f,cyan,true));box.addView(editor,LinearLayout.LayoutParams(-1,dp(280)))
        AlertDialog.Builder(this).setTitle("Edit Struk 58 mm").setView(ScrollView(this).apply{addView(box)}).setPositiveButton("PRINT"){_,_->printReceipt(editor.text.toString())}.setNegativeButton("Tutup",null).show()
    }
    private fun printReceipt(text:String){
        val adapter=BluetoothAdapter.getDefaultAdapter();if(adapter==null||!adapter.isEnabled){Toast.makeText(this,"Aktifkan Bluetooth",Toast.LENGTH_LONG).show();return}
        val mac=prefs.getString("receipt_printer_mac","") ?: "";if(mac.isBlank()){choosePrinter();return}
        thread{var socket:BluetoothSocket?=null;try{
            val device=adapter.getRemoteDevice(mac);socket=device.createRfcommSocketToServiceRecord(UUID.fromString("00001101-0000-1000-8000-00805F9B34FB"));adapter.cancelDiscovery();socket.connect()
            val out=socket.outputStream;out.write(byteArrayOf(0x1B,0x40));out.write(byteArrayOf(0x1B,0x61,0x01))
            val logo=prefs.getString("receipt_logo_uri","") ?: "";if(logo.isNotBlank())printLogo(out,Uri.parse(logo))
            out.write(byteArrayOf(0x1B,0x61,0x00))
            // Thermal printers often cannot render UTF-8; send clean ASCII using the standard PC437 page.
            out.write(byteArrayOf(0x1B,0x74,0x00))
            val cleaned=text.map{ch->if(ch.code in 32..126 || ch=='\n' || ch=='\r' || ch=='\t') ch else ' '}.joinToString("")
                .replace(Regex("[ \\t]+")," ")
            out.write(cleaned.toByteArray(Charset.forName("US-ASCII")))
            out.write(byteArrayOf(0x0A,0x0A,0x0A,0x1D,0x56,0x00));out.flush()
            runOnUiThread{Toast.makeText(this,"Struk berhasil dikirim ke printer",Toast.LENGTH_LONG).show()}
        }catch(e:Exception){runOnUiThread{Toast.makeText(this,"Gagal mencetak: ${e.message}",Toast.LENGTH_LONG).show()}}finally{try{socket?.close()}catch(_:Exception){}}}
    }
    private fun printLogo(out:OutputStream,uri:Uri){try{
        val bitmap=contentResolver.openInputStream(uri)?.use{BitmapFactory.decodeStream(it)} ?: return
        val width=384;val height=(bitmap.height.toFloat()*width/bitmap.width).toInt().coerceAtLeast(1).coerceAtMost(240);val scaled=Bitmap.createScaledBitmap(bitmap,width,height,true)
        val rowBytes=(width+7)/8;val data=ByteArray(rowBytes*height)
        for(y in 0 until height)for(x in 0 until width){val c=scaled.getPixel(x,y);val gray=(Color.red(c)*299+Color.green(c)*587+Color.blue(c)*114)/1000;if(gray<160){val k=y*rowBytes+x/8;data[k]=(data[k].toInt() or (0x80 shr (x%8))).toByte()}}
        out.write(byteArrayOf(0x1B,0x61,0x01));out.write(byteArrayOf(0x1D,0x76,0x30,0x00,(rowBytes and 255).toByte(),(rowBytes shr 8).toByte(),(height and 255).toByte(),(height shr 8).toByte()));out.write(data);out.write(byteArrayOf(10))
        scaled.recycle();if(bitmap!==scaled)bitmap.recycle()
    }catch(_:Exception){}}

'''
s=s.replace(marker, extra + marker, 1)
remote.write_text(s)
m=manifest.read_text()
if "android.permission.BLUETOOTH" not in m:
    m=m.replace('<uses-permission android:name="android.permission.INTERNET"/>','<uses-permission android:name="android.permission.INTERNET"/>\\n    <uses-permission android:name="android.permission.BLUETOOTH"/>\\n    <uses-permission android:name="android.permission.BLUETOOTH_ADMIN"/>')
manifest.write_text(m)
# PS console catalog and per-TV unit pricing
u=remote.read_text()
def r2(old,new):
    global u
    if old not in u: raise SystemExit("PS patch target missing: "+old[:80])
    u=u.replace(old,new,1)
r2('    private data class PsSale(val timestamp:Long,val date:String,val time:String,val tv:String,val minutes:Int,val amount:Int,val employee:String)\n',
'''    private data class PsSale(val timestamp:Long,val date:String,val time:String,val tv:String,val minutes:Int,val amount:Int,val employee:String,val psUnit:String="PS umum",val rate:Int=0)
    private data class PsUnit(val id:String,val name:String,val rate:Int)
    private fun psUnits():MutableList<PsUnit> = prefs.getString("ps_units","")!!.lines().filter{it.isNotBlank()}.mapNotNull{val a=it.split("|");if(a.size>=3)PsUnit(a[0],a[1],a[2].toIntOrNull()?:0)else null}.toMutableList()
    private fun savePsUnits(rows:List<PsUnit>){prefs.edit().putString("ps_units",rows.joinToString("\\\\n"){it.id+"|"+it.name.replace("|","/")+"|"+it.rate}).apply()}
    private fun tvUnitAssignments():MutableList<String> = prefs.getString("tv_ps_units","")!!.lines().toMutableList()
    private fun assignedUnits(i:Int):List<PsUnit>{val ids=tvUnitAssignments().getOrElse(i){""}.split(",").filter{it.isNotBlank()}.toSet();return psUnits().filter{it.id in ids}}
    private fun tvOffline(i:Int)=prefs.getString("tv_modes","")!!.lines().getOrElse(i){"ONLINE"}=="OFFLINE"
    private fun saveTvMode(i:Int,offline:Boolean){val old=prefs.getString("tv_modes","")!!.lines();val rows=names().indices.map{idx->if(idx==i){if(offline)"OFFLINE" else "ONLINE"}else old.getOrElse(idx){"ONLINE"}};prefs.edit().putString("tv_modes",rows.joinToString("\\\\n")).apply()}
    private fun saveTvAssignments(i:Int,ids:Set<String>){val old=tvUnitAssignments();val rows=names().indices.map{idx->if(idx==i)ids.joinToString(",")else old.getOrElse(idx){""}};prefs.edit().putString("tv_ps_units",rows.joinToString("\\\\n")).apply()}
''')
r2('''        if (!prefs.contains("names")) saveTvs(listOf("TV 01"),listOf(""),listOf("8765"),listOf("60"))
''','''        if (!prefs.contains("names")) saveTvs(listOf("TV 01"),listOf(""),listOf("8765"),listOf("60"))
        if (!prefs.contains("ps_units")) prefs.edit().putString("ps_units","PS3-1|PS3 Unit 1|100\\\\nPS4-1|PS4 Unit 1|150\\\\nPS5-1|PS5 Unit 1|200").apply()
''')
r2('''    private fun recordPsSession(tv:String, minutes:Int) {
        val rate=prefs.getInt("rental_minute",500)
''','''    private fun recordPsSession(tv:String, minutes:Int, unit:PsUnit?=null) {
        val rate=unit?.rate ?: prefs.getInt("rental_minute",500)
''')
r2('''        val line=listOf(now.toString(),date,time,tv,minutes.toString(),amount.toString(),user).joinToString("|")
''','''        val line=listOf(now.toString(),date,time,tv,minutes.toString(),amount.toString(),user,(unit?.name?:"PS umum").replace("|","/"),rate.toString()).joinToString("|")
''')
r2('''        val a=it.split("|"); if(a.size==7) PsSale(a[0].toLongOrNull()?:0L,a[1],a[2],a[3],a[4].toIntOrNull()?:0,a[5].toIntOrNull()?:0,a[6]) else null
''','''        val a=it.split("|"); if(a.size>=7) PsSale(a[0].toLongOrNull()?:0L,a[1],a[2],a[3],a[4].toIntOrNull()?:0,a[5].toIntOrNull()?:0,a[6],a.getOrElse(7){"PS umum"},a.getOrElse(8){"0"}.toIntOrNull()?:0) else null
''')
# Add TV offline flag and unit assignment UI into the existing TV control dialog.
r2('''        val host=ips().getOrElse(i){""};val port=ports().getOrElse(i){"8765"};val box=dialogColumn()
''','''        val host=ips().getOrElse(i){""};val port=ports().getOrElse(i){"8765"};val box=dialogColumn()
        val availableUnits=assignedUnits(i)
        val selectedUnit=if(availableUnits.isNotEmpty())availableUnits.first() else null
        if(selectedUnit!=null)box.addView(label("Unit PS: "+selectedUnit.name+" • Rp"+rupiah(selectedUnit.rate)+"/menit",13f,cyan,true))
''')
# Before dialog is displayed, add LOS buttons for all assigned units, including independent offline sessions.
r2('''        AlertDialog.Builder(this).setTitle(names().getOrElse(i){"TV"}).setView(ScrollView(this).apply{addView(box)}).setNegativeButton("Tutup",null).show()
''','''        if(role=="Owner")box.addView(btn("Pengaturan TV / Unit PS",purple){tvSettings(i)})
        availableUnits.forEach{unit->
            box.addView(btn("Mulai Paket LOS • "+unit.name,green){
                val key="los_started_"+i+"_"+unit.id
                if(prefs.getLong(key,0L)>0L)Toast.makeText(this,"LOS unit ini sedang berjalan",Toast.LENGTH_SHORT).show()
                else{prefs.edit().putLong(key,System.currentTimeMillis()).apply();Toast.makeText(this,"Paket LOS dimulai",Toast.LENGTH_SHORT).show()}
            })
            box.addView(btn("Akhiri LOS • "+unit.name,red){
                val key="los_started_"+i+"_"+unit.id;val began=prefs.getLong(key,0L)
                if(began<=0L)Toast.makeText(this,"Belum ada sesi LOS aktif",Toast.LENGTH_SHORT).show()
                else{val elapsed=((System.currentTimeMillis()-began)/60000L).toInt().coerceAtLeast(1);recordPsSession(names().getOrElse(i){"TV"},elapsed,unit);prefs.edit().remove(key).apply();Toast.makeText(this,"LOS "+elapsed+" menit • Rp"+rupiah(elapsed*unit.rate),Toast.LENGTH_LONG).show()}
            })
        }
        AlertDialog.Builder(this).setTitle(names().getOrElse(i){"TV"}).setView(ScrollView(this).apply{addView(box)}).setNegativeButton("Tutup",null).show()
''')
# Add settings controls and owner unit editor.
r2('''"Harga Rental & Paket LOS"->rentalSettings();"Kelola TV"->addTv();''',
'''"Edit Paket LOS"->psUnitSettings();"Kelola TV"->addTv();''')
insert = r'''    private fun tvSettings(i:Int){
        val all=psUnits();val selected=assignedUnits(i).map{it.id}.toSet()
        val tvNames=names();val tvIps=ips();val tvPorts=ports();val tvMins=mins()
        val currentName=tvNames.getOrElse(i){"TV "+(i+1)}
        val currentIp=tvIps.getOrElse(i){""};val currentPort=tvPorts.getOrElse(i){"8765"}
        val nameField=field("Nama TV, contoh TV 1",currentName)
        val ipField=field("Alamat IP TV, contoh 192.168.1.114",currentIp)
        val portField=field("Port server","$currentPort",true)
        val checks=all.map{unit->CheckBox(this).apply{text=unit.name+" • Rp"+rupiah(unit.rate)+"/menit";setTextColor(white);isChecked=unit.id in selected}}
        val box=dialogColumn()
        box.addView(label("EDIT IDENTITAS TV",14f,cyan,true))
        box.addView(label("Koreksi nama TV atau IP jika salah ketik. Perubahan tidak menghapus unit PS yang sudah ditetapkan.",11f,muted))
        box.addView(nameField);gap(box,7);box.addView(ipField);gap(box,7);box.addView(portField);gap(box,12)
        box.addView(label("UNIT PS YANG TERHUBUNG",14f,cyan,true))
        box.addView(label("Satu TV dapat memiliki beberapa unit PS.",11f,muted))
        checks.forEach{box.addView(it)}
        val offline=CheckBox(this).apply{text="TV offline / tidak terhubung jaringan";setTextColor(white);isChecked=tvOffline(i)}
        box.addView(offline)
        AlertDialog.Builder(this).setTitle("Edit TV / Unit PS").setView(ScrollView(this).apply{addView(box)}).setPositiveButton("Simpan Perubahan"){_,_->
            val newName=nameField.text.toString().trim()
            val newIp=ipField.text.toString().trim()
            val newPort=portField.text.toString().trim()
            val portValue=newPort.toIntOrNull()
            if(newName.isBlank()){Toast.makeText(this,"Nama TV tidak boleh kosong",Toast.LENGTH_LONG).show();return@setPositiveButton}
            if(portValue==null||portValue !in 1..65535){Toast.makeText(this,"Port harus berupa angka 1 sampai 65535",Toast.LENGTH_LONG).show();return@setPositiveButton}
            if(newIp.isNotBlank() && !newIp.matches(Regex("^(?:(?:25[0-5]|2[0-4][0-9]|1?[0-9]?[0-9])\\.){3}(?:25[0-5]|2[0-4][0-9]|1?[0-9]?[0-9])$"))){
                Toast.makeText(this,"Format IP tidak valid. Contoh: 192.168.1.114",Toast.LENGTH_LONG).show();return@setPositiveButton
            }
            val updatedNames=tvNames.toMutableList();val updatedIps=tvIps.toMutableList();val updatedPorts=tvPorts.toMutableList()
            while(updatedNames.size<=i)updatedNames.add("TV "+(updatedNames.size+1))
            while(updatedIps.size<=i)updatedIps.add("")
            while(updatedPorts.size<=i)updatedPorts.add("8765")
            updatedNames[i]=newName;updatedIps[i]=newIp;updatedPorts[i]=portValue.toString()
            saveTvs(updatedNames,updatedIps,updatedPorts,tvMins)
            saveTvAssignments(i,checks.mapIndexedNotNull{idx,cb->if(cb.isChecked)all[idx].id else null}.toSet())
            saveTvMode(i,offline.isChecked)
            Toast.makeText(this,"Nama TV dan IP berhasil diperbarui",Toast.LENGTH_SHORT).show()
            render()
        }.setNegativeButton("Batal",null).show()
    }
    private fun psUnitSettings(){
        val box=dialogColumn()
        psUnits().forEach{unit->val row=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL};row.addView(label(unit.name+" • Rp"+rupiah(unit.rate)+"/menit",13f,white,true),LinearLayout.LayoutParams(0,-2,1f));row.addView(btn("Edit",blue){editPsUnit(unit)});row.addView(btn("Hapus",red){savePsUnits(psUnits().filter{it.id!=unit.id});psUnitSettings()});box.addView(row);gap(box,5)}
        box.addView(btn("+ Tambah Unit PS",green){editPsUnit(null)})
        AlertDialog.Builder(this).setTitle("Daftar Unit PS & Tarif LOS").setView(ScrollView(this).apply{addView(box)}).setPositiveButton("Selesai",null).show()
    }
    private fun editPsUnit(old:PsUnit?){
        val name=field("Nama unit, contoh PS3 Unit 1",old?.name?:"");val rate=field("Tarif per menit (Rp)",old?.rate?.toString()?:"100",true)
        val box=dialogColumn();box.addView(name);gap(box,7);box.addView(rate)
        AlertDialog.Builder(this).setTitle(if(old==null)"Tambah Unit PS" else "Edit Unit PS").setView(box).setPositiveButton("Simpan"){_,_->
            val n=name.text.toString().trim();val r=rate.text.toString().toIntOrNull()?:0
            if(n.isBlank()||r<=0){Toast.makeText(this,"Nama dan tarif harus diisi",Toast.LENGTH_SHORT).show();return@setPositiveButton}
            val rows=psUnits();if(old==null)rows.add(PsUnit(System.currentTimeMillis().toString(),n,r))else{val idx=rows.indexOfFirst{it.id==old.id};if(idx>=0)rows[idx]=old.copy(name=n,rate=r)};savePsUnits(rows);psUnitSettings()
        }.setNegativeButton("Batal",null).show()
    }
'''
u=u.replace('    private fun backupInfo(){',insert+'    private fun backupInfo(){',1)
remote.write_text(u)


# Use the selected console's configured price for normal online timer sessions too.
r2('recordPsSession(names().getOrElse(i){"TV"},duration);send("/start?minutes=$duration")',
   'recordPsSession(names().getOrElse(i){"TV"},duration,selectedUnit);send("/start?minutes=$duration")')
remote.write_text(u)


# Prompt cashier to choose which console on a shared TV is being rented.
r2('recordPsSession(names().getOrElse(i){"TV"},duration,selectedUnit);send("/start?minutes=$duration")',
'''if(availableUnits.size>1){
    val options=availableUnits.map{it.name+" • Rp"+rupiah(it.rate)+"/menit"}.toTypedArray()
    AlertDialog.Builder(this).setTitle("Pilih Unit PS").setItems(options){_,which->
        val chosen=availableUnits[which];recordPsSession(names().getOrElse(i){"TV"},duration,chosen);send("/start?minutes=$duration")
    }.show()
}else{recordPsSession(names().getOrElse(i){"TV"},duration,selectedUnit);send("/start?minutes=$duration")}''')
remote.write_text(u)


# Ensure the multi-console selection click callback returns Unit.
r2('''if(availableUnits.size>1){
    val options=availableUnits.map{it.name+" • Rp"+rupiah(it.rate)+"/menit"}.toTypedArray()
    AlertDialog.Builder(this).setTitle("Pilih Unit PS").setItems(options){_,which->
        val chosen=availableUnits[which];recordPsSession(names().getOrElse(i){"TV"},duration,chosen);send("/start?minutes=$duration")
    }.show()
}else{recordPsSession(names().getOrElse(i){"TV"},duration,selectedUnit);send("/start?minutes=$duration")}''',
'''if(availableUnits.size>1){
    val options=availableUnits.map{it.name+" • Rp"+rupiah(it.rate)+"/menit"}.toTypedArray()
    AlertDialog.Builder(this).setTitle("Pilih Unit PS").setItems(options){_,which->
        val chosen=availableUnits[which];recordPsSession(names().getOrElse(i){"TV"},duration,chosen);send("/start?minutes=$duration")
    }.show()
}else{recordPsSession(names().getOrElse(i){"TV"},duration,selectedUnit);send("/start?minutes=$duration")}
Unit''')

# Add Owner-editable welcome message in the settings list.
# Removed obsolete settings replacements; current settings are patched by the package script.
u=u.replace('    private fun backupInfo(){',"    private fun welcomeSettings(){\n        val enabled=CheckBox(this).apply{text=\"Tampilkan pesan saat tombol MULAI ditekan\";setTextColor(white);isChecked=prefs.getBoolean(\"tv_welcome_enabled\",true)}\n        val message=field(\"Pesan sambutan di TV\",prefs.getString(\"tv_welcome_message\",\"SELAMAT BERMAIN DI DS GAME\")?:\"\")\n        val box=dialogColumn();box.addView(enabled);gap(box,8);box.addView(message)\n        box.addView(label(\"Pesan dikirim ke tampilan TV melalui fitur pesan yang sudah tersedia.\",11f,muted))\n        AlertDialog.Builder(this).setTitle(\"Pesan Sambutan TV\").setView(box).setPositiveButton(\"Simpan\"){_,_->prefs.edit().putBoolean(\"tv_welcome_enabled\",enabled.isChecked).putString(\"tv_welcome_message\",message.text.toString()).apply();Toast.makeText(this,\"Pesan sambutan disimpan\",Toast.LENGTH_SHORT).show()}.setNegativeButton(\"Batal\",null).show()\n    }\n"+'    private fun backupInfo(){',1)
remote.write_text(u)

# Session billing ledger

r2('''val line=listOf(now.toString(),date,time,tv,minutes.toString(),amount.toString(),user,(unit?.name?:"PS umum").replace("|","/"),rate.toString()).joinToString("|")''',
'''val line=listOf(now.toString(),date,time,tv,minutes.toString(),amount.toString(),user,(unit?.name?:"PS umum").replace("|","/"),rate.toString()).joinToString("|")
        val receiptRows=(prefs.getString("ps_receipt_rows","")?:"").lines().filter{it.isNotBlank()}.toMutableList()
        receiptRows.add(listOf(now.toString(),tv.replace("|","/"),(unit?.name?:"PS umum").replace("|","/"),minutes.toString(),rate.toString(),amount.toString()).joinToString("|"))
        prefs.edit().putString("ps_receipt_rows",receiptRows.joinToString("\\n")).apply()''')
r2('''val sale=FnbSale(System.currentTimeMillis(),p.name,q,p.price,user,tv?:"Kasir",shift)''',
'''val saleTime=System.currentTimeMillis()
                if(tv!=null && prefs.getLong("bill_started_"+tv,0L)==0L)prefs.edit().putLong("bill_started_"+tv,saleTime).apply()
                val sale=FnbSale(saleTime,p.name,q,p.price,user,tv?:"Kasir",shift)''')

remote.write_text(u)

u=u.replace('    private fun backupInfo(){',"    private fun receiptPsRows():List<List<String>>=(prefs.getString(\"ps_receipt_rows\",\"\")?:\"\").lines().filter{it.isNotBlank()}.map{it.split(\"|\")}\n    private fun receiptFnbRows(tv:String):List<FnbSale>{\n        val start=prefs.getLong(\"bill_started_\"+tv,0L)\n        return fnbSales().filter{it.tv==tv && (start==0L || it.id>=start)}\n    }\n    private fun receiptPsRowsForTv(tv:String):List<List<String>>{\n        val start=prefs.getLong(\"bill_started_\"+tv,0L)\n        return receiptPsRows().filter{r->r.size>=6 && r[1]==tv && (start==0L || (r[0].toLongOrNull()?:0L)>=start)}\n    }\n    private fun tvBillTotals(tv:String):Triple<Int,Int,Int>{\n        val ps=receiptPsRowsForTv(tv).sumOf{it[5].toIntOrNull()?:0}\n        val fnb=receiptFnbRows(tv).sumOf{it.qty*it.unitPrice}\n        val idx=names().indexOf(tv)\n        val los=if(idx<0)0 else assignedUnits(idx).sumOf{unit->\n            val began=prefs.getLong(\"los_started_\"+idx+\"_\"+unit.id,0L)\n            if(began>0L) (((System.currentTimeMillis()-began)/60000L).toInt().coerceAtLeast(1))*unit.rate else 0\n        }\n        return Triple(ps+los,fnb,ps+los+fnb)\n    }\n    private fun buildCombinedReceipt(tv:String):String{\n        val psRows=receiptPsRowsForTv(tv);val fnbRows=receiptFnbRows(tv);val totals=tvBillTotals(tv);val idx=names().indexOf(tv)\n        return buildString{\n            appendLine(prefs.getString(\"receipt_name\",\"DS GAME\"));appendLine(prefs.getString(\"receipt_header\",\"RENTAL PLAYSTATION & CAFE\"))\n            val address=prefs.getString(\"receipt_address\",\"\")?:\"\";if(address.isNotBlank())appendLine(address)\n            appendLine(\"--------------------------------\");appendLine(\"STRUK TAGIHAN RENTAL & CAFE\")\n            appendLine(\"TV: \"+tv);appendLine(\"Tanggal: \"+SimpleDateFormat(\"dd/MM/yyyy HH:mm\",Locale(\"id\",\"ID\")).format(Date()))\n            appendLine(\"--------------------------------\");appendLine(\"RINCIAN PS\")\n            if(psRows.isEmpty())appendLine(\"Belum ada sesi PS selesai\")\n            psRows.forEach{r->appendLine(r[2]+\" • \"+r[3]+\" menit\");appendLine(r[3]+\" x Rp\"+rupiah(r[4].toIntOrNull()?:0)+\" = Rp\"+rupiah(r[5].toIntOrNull()?:0))}\n            if(idx>=0)assignedUnits(idx).forEach{unit->\n                val began=prefs.getLong(\"los_started_\"+idx+\"_\"+unit.id,0L)\n                if(began>0L){val mins=((System.currentTimeMillis()-began)/60000L).toInt().coerceAtLeast(1);appendLine(unit.name+\" • LOS berjalan \"+mins+\" menit\");appendLine(\"Rp\"+rupiah(mins*unit.rate))}\n            }\n            appendLine(\"TOTAL PS: Rp\"+rupiah(totals.first))\n            appendLine(\"--------------------------------\");appendLine(\"RINCIAN F&B\")\n            if(fnbRows.isEmpty())appendLine(\"Tidak ada pesanan F&B\")\n            fnbRows.forEach{sale->appendLine(sale.product+\" x \"+sale.qty);appendLine(\"Rp\"+rupiah(sale.unitPrice)+\" x \"+sale.qty+\" = Rp\"+rupiah(sale.qty*sale.unitPrice))}\n            appendLine(\"TOTAL F&B: Rp\"+rupiah(totals.second))\n            appendLine(\"--------------------------------\");appendLine(\"TOTAL SEMUA: Rp\"+rupiah(totals.third))\n            appendLine(\"--------------------------------\");appendLine(prefs.getString(\"receipt_footer\",\"TERIMA KASIH\"))\n        }\n    }\n"+'    private fun backupInfo(){',1)
remote.write_text(u)

# TV card totals and combined print action

r2('''            row.addView(info)
            val actions=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL}
            actions.addView(btn("Menu TV",green){tvControl(i)})
            actions.addView(btn("F&B",purple){foodTvContext=n;tab="F&B";render()})
            row.addView(actions);c.addView(row);content.addView(c);gap(content,7)''',
'''            val tvName=names().getOrElse(i){"TV"};val totals=tvBillTotals(tvName)
            info.addView(label("PS: Rp"+rupiah(totals.first)+" • F&B: Rp"+rupiah(totals.second),11f,cyan,true))
            info.addView(label("TOTAL TAGIHAN: Rp"+rupiah(totals.third),13f,green,true))
            row.addView(info)
            val actions=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL}
            actions.addView(btn("Menu TV",green){tvControl(i)})
            actions.addView(btn("F&B",purple){foodTvContext=tvName;tab="F&B";render()})
            actions.addView(btn("Cetak Tagihan",blue){showReceiptEditor(buildCombinedReceipt(tvName))})
            actions.addView(btn("■ STOP RENTAL",red){
                updateLocalTimer(i,"/stop")
                val stopHost=ips().getOrElse(i){""};val stopPort=ports().getOrElse(i){"8765"}
                if(stopHost.isNotBlank())thread{try{val stop=(URL("http://$stopHost:$stopPort/stop").openConnection() as HttpURLConnection).apply{connectTimeout=4000;readTimeout=4000};stop.responseCode;stop.disconnect()}catch(_:Exception){}}
                Toast.makeText(this,"Timer dihentikan. TV dikembalikan ke kondisi normal.",Toast.LENGTH_LONG).show()
            })
            row.addView(actions);c.addView(row);content.addView(c);gap(content,7)''')
remote.write_text(u)

# Session start timestamps and TV welcome message.
r2('''val chosen=availableUnits[which];recordPsSession(names().getOrElse(i){"TV"},duration,chosen)''',
'''val chosen=availableUnits[which];val tvName=names().getOrElse(i){"TV"};prefs.edit().putLong("bill_started_"+tvName,System.currentTimeMillis()).apply();recordPsSession(tvName,duration,chosen)''')
r2('''}else{recordPsSession(names().getOrElse(i){"TV"},duration,selectedUnit)''',
''' }else{val tvName=names().getOrElse(i){"TV"};prefs.edit().putLong("bill_started_"+tvName,System.currentTimeMillis()).apply();recordPsSession(tvName,duration,selectedUnit)''')
r2('''else{prefs.edit().putLong(key,System.currentTimeMillis()).apply();Toast.makeText(this,"Paket LOS dimulai",Toast.LENGTH_SHORT).show()}''',
'''else{val now=System.currentTimeMillis();val tvName=names().getOrElse(i){"TV"};prefs.edit().putLong(key,now).putLong("bill_started_"+tvName,now).apply();Toast.makeText(this,"Paket LOS dimulai",Toast.LENGTH_SHORT).show()}''')

remote.write_text(u)

# Kotlin syntax correction and TV welcome overlay on start

u=remote.read_text()
u=u.replace('private fun receiptPsRows():List<List<String>>=', 'private fun receiptPsRows():List<List<String>> =')
u=u.replace('recordPsSession(tvName,duration,chosen);send("/start?minutes=$duration")',
'''recordPsSession(tvName,duration,chosen);send("/start?minutes=$duration")
        val welcome=prefs.getString("tv_welcome_message","SELAMAT BERMAIN DI DS GAME")?:""
        if(prefs.getBoolean("tv_welcome_enabled",true)&&welcome.isNotBlank()){
            send("/text?text="+URLEncoder.encode(welcome,"UTF-8"))
            thread{Thread.sleep(12000);send("/clear")}
        }''')
u=u.replace('recordPsSession(tvName,duration,selectedUnit);send("/start?minutes=$duration")',
'''recordPsSession(tvName,duration,selectedUnit);send("/start?minutes=$duration")
        val welcome=prefs.getString("tv_welcome_message","SELAMAT BERMAIN DI DS GAME")?:""
        if(prefs.getBoolean("tv_welcome_enabled",true)&&welcome.isNotBlank()){
            send("/text?text="+URLEncoder.encode(welcome,"UTF-8"))
            thread{Thread.sleep(12000);send("/clear")}
        }''')
remote.write_text(u)


# Run licensing patch after the existing UI/F&B patch.
if __name__ == "__main__" and len(sys.argv) > 1:
    # --- HP/TV live connection check and actionable command errors ---
    from pathlib import Path as _Path
    _remote = _Path(sys.argv[1]) / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
    _rs = _remote.read_text(encoding="utf-8")
    _old_status = 'info.addView(label(if(ip.isBlank())"● IP belum diisi" else "● Menunggu pemeriksaan koneksi",12f,yellow,true));info.addView(label("--:--:--",22f,white,true))'
    _new_status = 'val connection=label(if(ip.isBlank())"● IP belum diisi" else "● Memeriksa koneksi...",12f,yellow,true);info.addView(connection);if(ip.isNotBlank())checkTvConnection(ip,ports().getOrElse(i){"8765"},connection);info.addView(label("--:--:--",22f,white,true))'
    if _old_status in _rs:
        _rs = _rs.replace(_old_status, _new_status, 1)
    elif _new_status not in _rs:
        raise SystemExit("Dashboard connection status patch target not found")
    _helper = '''    private fun checkTvConnection(host:String, port:String, target:TextView) {
        thread {
            var connected = false
            try {
                val c = (URL("http://$host:$port/").openConnection() as HttpURLConnection).apply {
                    requestMethod = "GET"; connectTimeout = 2500; readTimeout = 2500; useCaches = false
                }
                val code = c.responseCode
                val body = (if(code in 200..299) c.inputStream else c.errorStream)?.bufferedReader()?.use { it.readText() }?.trim().orEmpty()
                connected = code == 200 && body == "OK"
                c.disconnect()
            } catch (_: Exception) { }
            runOnUiThread {
                if (!isFinishing) {
                    target.text = if (connected) "● TERHUBUNG" else "● TIDAK TERHUBUNG"
                    target.setTextColor(if (connected) green else red)
                }
            }
        }
    }

'''
    if "private fun checkTvConnection(" not in _rs:
        _mark = "    private fun dashboard(){"
        if _mark not in _rs: raise SystemExit("Dashboard insertion point not found")
        _rs = _rs.replace(_mark, _helper + _mark, 1)
    # Replace silent command failures with visible feedback and validate HTTP status.
    _old_send = 'fun send(path:String){if(host.isBlank()){Toast.makeText(this,"Isi IP TV dahulu",Toast.LENGTH_SHORT).show();return};thread{try{val c=URL("http://$host:$port$path").openConnection() as HttpURLConnection;c.connectTimeout=3000;c.readTimeout=3000;c.inputStream.close();c.disconnect()}catch(_:Exception){} }}'
    _new_send = '''fun send(path:String){
            if(host.isBlank()){Toast.makeText(this,"Isi IP TV dahulu",Toast.LENGTH_SHORT).show();return}
            thread {
                var error:String?=null
                try {
                    val c=(URL("http://$host:$port$path").openConnection() as HttpURLConnection).apply { connectTimeout=4000;readTimeout=4000;requestMethod="GET" }
                    val code=c.responseCode
                    if(code !in 200..299) error="TV membalas HTTP $code"
                    c.disconnect()
                } catch(e:Exception) { error=e.localizedMessage ?: "Periksa IP dan koneksi TV" }
                if(error!=null) runOnUiThread { Toast.makeText(this,"Gagal mengirim ke TV: $error",Toast.LENGTH_LONG).show() }
            }
        }'''
    if _old_send in _rs:
        _rs = _rs.replace(_old_send, _new_send, 1)
    elif "Gagal mengirim ke TV:" not in _rs:
        raise SystemExit("TV command sender patch target not found")
    _remote.write_text(_rs, encoding="utf-8")

    # Display the active IPv4 address even on Android versions restricting WifiManager.connectionInfo.
    _tv = _Path(sys.argv[1]) / "tvserver/src/main/java/id/dsgame/tvserver/MainActivity.kt"
    _ts = _tv.read_text(encoding="utf-8")
    if "import java.net.NetworkInterface" not in _ts:
        _ts = _ts.replace("import android.text.format.Formatter", "import android.text.format.Formatter\nimport java.net.NetworkInterface\nimport java.net.Inet4Address", 1)
    _start = _ts.index("    private fun getIpAddress(): String {")
    _end = _ts.index("\n}", _start)
    _new_ip = '''    private fun getIpAddress(): String {
        return try {
            val addresses = NetworkInterface.getNetworkInterfaces()?.toList()
                ?.flatMap { it.inetAddresses.toList() }
                ?.filterIsInstance<Inet4Address>()
                ?.filter { !it.isLoopbackAddress && it.hostAddress != null }
                ?: emptyList()
            val local = addresses.firstOrNull { it.hostAddress.startsWith("192.168.") || it.hostAddress.startsWith("10.") || it.hostAddress.startsWith("172.") }
                ?: addresses.firstOrNull()
            local?.hostAddress ?: "IP belum tersedia"
        } catch (_: Exception) { "IP belum tersedia" }
    }'''
    _ts = _ts[:_start] + _new_ip + _ts[_end:]
    _tv.write_text(_ts, encoding="utf-8")




# --- DS BILING timer repair, broadcast messages and image transfer ---
if __name__ == "__main__" and len(sys.argv) > 1:
    from pathlib import Path as _P
    _root = _P(sys.argv[1])
    _remote = _root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
    _tv = _root / "tvserver/src/main/java/id/dsgame/tvserver/TvServerService.kt"
    _rs = _remote.read_text(encoding="utf-8")

    def _rp(old, new):
        global _rs
        if old in _rs: _rs = _rs.replace(old, new, 1)

    # Use separate hour/minute fields. Keep legacy manual minutes if the source differs.
    _rp('val min=field("Durasi manual (menit)","60",true);val msg=field("Pesan bawah layar")',
        'val hours=field("Durasi JAM","1",true);val minutePart=field("Durasi MENIT","0",true);val msg=field("Pesan bawah layar")')
    _rp('min.setText((hour*60).toString())','hours.setText(hour.toString());minutePart.setText("0")')
    _rp('box.addView(label("Atau isi sendiri jumlah menit:",12f,muted));box.addView(min);box.addView(msg)',
        'box.addView(label("Atur durasi lebih detail:",12f,muted));box.addView(hours);box.addView(minutePart);box.addView(msg)')
    _rp('val duration=min.text.toString().toIntOrNull()?:0',
        'val duration=(hours.text.toString().toIntOrNull()?:0)*60+(minutePart.text.toString().toIntOrNull()?:0)')

    # TV controls: clear message, sleep, wake, clear image, choose image for this TV.
    _rp('"Kirim pesan" to {send("/text?text="+URLEncoder.encode(msg.text.toString(),"UTF-8"))})',
        '"Kirim pesan" to {send("/text?text="+URLEncoder.encode(msg.text.toString(),"UTF-8"))},"Hapus pesan TV" to {send("/clear")},"Sleep / Layar Hitam" to {send("/sleep")},"Bangunkan TV" to {send("/wake")},"Hapus gambar TV" to {send("/clearimage")},"Kirim gambar ke TV" to {pendingImageTvIndex=i;val pick=Intent(Intent.ACTION_OPEN_DOCUMENT).apply{addCategory(Intent.CATEGORY_OPENABLE);type="image/*";addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)};startActivityForResult(pick,581)})')

    # Add broadcast messaging option to Settings.
    _rp('"Pesan Sambutan TV"->welcomeSettings();',
        '"Pesan Sambutan TV"->welcomeSettings();"Kirim Pesan ke Semua TV"->broadcastMessage();')
    if "private fun broadcastMessage()" not in _rs:
        _rp('    private fun backupInfo(){',
'''    private fun broadcastMessage(){
        val msg=field("Pesan untuk seluruh TV")
        AlertDialog.Builder(this).setTitle("Kirim Pesan ke Semua TV").setView(msg)
            .setPositiveButton("Kirim"){_,_->val value=msg.text.toString().trim()
                if(value.isNotBlank()) names().indices.forEach{i->sendToTv(ips().getOrElse(i){""},ports().getOrElse(i){"8765"},"/text?text="+URLEncoder.encode(value,"UTF-8"))}
            }.setNegativeButton("Batal",null).show()
    }
    private fun sendToTv(host:String,port:String,path:String){
        if(host.isBlank())return
        thread{try{val c=(URL("http://"+host+":"+port+path).openConnection() as HttpURLConnection).apply{connectTimeout=3500;readTimeout=3500};c.responseCode;c.disconnect()}catch(_:Exception){}}
    }
    private fun backupInfo(){''')

    if "pendingImageTvIndex" not in _rs:
        _rp('private var foodTvContext:String?=null','private var foodTvContext:String?=null\n    private var pendingImageTvIndex:Int=-1')
    if "private fun sendImageToTv(" not in _rs:
        _rp('    private fun dashboard(){',
'''    private fun sendImageToTv(index:Int,uri:android.net.Uri){
        val host=ips().getOrElse(index){""};val port=ports().getOrElse(index){"8765"}
        if(host.isBlank()){Toast.makeText(this,"IP TV belum diisi",Toast.LENGTH_LONG).show();return}
        thread{
            try{
                val bytes=contentResolver.openInputStream(uri)?.use{it.readBytes()} ?: throw Exception("Gambar tidak bisa dibaca")
                if(bytes.size>8*1024*1024)throw Exception("Ukuran gambar maksimal 8 MB")
                val c=(URL("http://"+host+":"+port+"/image").openConnection() as HttpURLConnection).apply{
                    requestMethod="POST";doOutput=true;connectTimeout=10000;readTimeout=15000
                    setRequestProperty("Content-Type","application/octet-stream")
                }
                c.outputStream.use{it.write(bytes)}
                val code=c.responseCode;c.disconnect()
                if(code !in 200..299)throw Exception("TV membalas HTTP "+code)
                runOnUiThread{Toast.makeText(this,"Gambar berhasil dikirim ke "+names().getOrElse(index){"TV"},Toast.LENGTH_LONG).show()}
            }catch(e:Exception){runOnUiThread{Toast.makeText(this,"Gagal kirim gambar: "+e.localizedMessage,Toast.LENGTH_LONG).show()}}
        }
    }
    private fun dashboard(){''')

    # Extend existing onActivityResult (used by the receipt logo picker).
    _rp('''if(requestCode==580 && resultCode==RESULT_OK){''',
        '''if(requestCode==581 && resultCode==RESULT_OK){
            val uri=data?.data
            if(uri!=null && pendingImageTvIndex>=0)sendImageToTv(pendingImageTvIndex,uri)
            pendingImageTvIndex=-1
        }
        if(requestCode==580 && resultCode==RESULT_OK){''')
    _remote.write_text(_rs, encoding="utf-8")

    # TV HTTP server accepts POST /image binary data and displays it full-screen.
    _ts = _tv.read_text(encoding="utf-8")
    if "import java.io.ByteArrayOutputStream" not in _ts:
        _ts = _ts.replace("import java.net.ServerSocket",
            "import java.net.ServerSocket\nimport java.io.ByteArrayOutputStream\nimport android.graphics.BitmapFactory\nimport android.widget.ImageView",1)
    _ts = _ts.replace('@Volatile private var message = ""',
        '@Volatile private var message = ""\n    @Volatile private var imageBytes: ByteArray? = null\n    @Volatile private var activeConsole = ""\n    @Volatile private var sleepMode = false',1)
    old = '''val input = socket.getInputStream().bufferedReader()
                                val first = input.readLine() ?: ""
                                while (input.readLine()?.isNotEmpty() == true) { }
                                val path = first.split(" ").getOrNull(1) ?: "/"'''
    new = '''val raw = socket.getInputStream()
                                val headerBuffer = ByteArrayOutputStream()
                                var matched = 0
                                while (headerBuffer.size() < 16384 && matched < 4) {
                                    val b = raw.read()
                                    if (b < 0) break
                                    headerBuffer.write(b)
                                    matched = when { matched == 0 && b == 13 -> 1; matched == 1 && b == 10 -> 2; matched == 2 && b == 13 -> 3; matched == 3 && b == 10 -> 4; b == 13 -> 1; else -> 0 }
                                }
                                val headerText = headerBuffer.toString("UTF-8")
                                val first = headerText.lineSequence().firstOrNull().orEmpty()
                                val method = first.substringBefore(" ")
                                val path = first.split(" ").getOrNull(1) ?: "/"
                                val length = headerText.lineSequence().firstOrNull { it.startsWith("Content-Length:", true) }?.substringAfter(":")?.trim()?.toIntOrNull() ?: 0
                                val requestBody = if (method == "POST" && length in 1..(8*1024*1024)) {
                                    val data = ByteArray(length); var offset = 0
                                    while (offset < length) { val count = raw.read(data, offset, length-offset); if (count < 0) break; offset += count }
                                    if (offset == length) data else ByteArray(0)
                                } else ByteArray(0)'''
    if old in _ts: _ts = _ts.replace(old,new,1)
    _ts = _ts.replace('''                                when {
                                    path.startsWith("/start?") -> {''',
        '''                                if (method == "POST" && path == "/image" && requestBody.isNotEmpty()) {
                                    imageBytes = requestBody; message = ""; black = false; sleepMode = false
                                } else when {
                                    path == "/clearimage" -> imageBytes = null
                                    path == "/clear" -> message = ""
                                    path == "/sleep" -> { sleepMode = true; imageBytes = null }
                                    path == "/wake" || path == "/unlock" -> { black = false; sleepMode = false }
                                    path.startsWith("/start?") -> {''',1)
    _ts = _ts.replace('endAt = System.currentTimeMillis() + mins.coerceIn(1, 1440) * 60000L',
        'endAt = System.currentTimeMillis() + mins.coerceIn(1, 1440) * 60000L\n                                        activeConsole = java.net.URLDecoder.decode(path.substringAfter("ps=", "").substringBefore("&"), "UTF-8")\n                                        sleepMode = false\n                                        imageBytes = null',1)
    _ts = _ts.replace('path == "/stop" -> { endAt = 0L; pausedRemaining = 0L; lossMode = false; lossStart = 0L; black = false; message = "" }',
        'path == "/stop" -> { endAt = 0L; pausedRemaining = 0L; lossMode = false; lossStart = 0L; black = false; sleepMode = false; message = ""; activeConsole = ""; imageBytes = null }',1)
    _ts = _ts.replace('val shouldShow = black || lossMode || (endAt > 0 && (showRemaining || remaining <= 5 * 60 * 1000L)) || message.isNotBlank()',
        'val shouldShow = sleepMode || imageBytes != null || black || endAt > 0 || pausedRemaining > 0L || message.isNotBlank()',1)
    # LOS duration is tracked internally for billing, but never shown as a TV overlay.
    _ts = _ts.replace('val shouldShow = sleepMode || imageBytes != null || black || lossMode || endAt > 0 || pausedRemaining > 0L || message.isNotBlank()',
        'val shouldShow = sleepMode || imageBytes != null || black || endAt > 0 || pausedRemaining > 0L || message.isNotBlank()',1)
    _ts = _ts.replace('''        if (!shouldShow) { removeOverlay(); return }
        val text = when {''',
        '''        if (!shouldShow) { removeOverlay(); return }
        val currentImage = imageBytes
        if (currentImage != null) {
            runOnMain {
                val iv = overlay as? ImageView ?: ImageView(this).also { view ->
                    view.scaleType = ImageView.ScaleType.FIT_CENTER
                    overlay = view
                    try {
                        val type = if (Build.VERSION.SDK_INT >= 26) WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY else WindowManager.LayoutParams.TYPE_SYSTEM_ALERT
                        wm?.addView(view, WindowManager.LayoutParams(WindowManager.LayoutParams.MATCH_PARENT, WindowManager.LayoutParams.MATCH_PARENT, type, WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL, PixelFormat.TRANSLUCENT).apply { gravity = Gravity.CENTER })
                    } catch (_: Exception) { overlay = null }
                }
                iv.setBackgroundColor(Color.BLACK)
                iv.setImageBitmap(BitmapFactory.decodeByteArray(currentImage, 0, currentImage.size))
            }
            return
        }
        val text = when {''',1)
    _ts = _ts.replace('''            black -> "WAKTU HABIS\\nSILAKAN HUBUNGI KASIR"''',
        '''            sleepMode -> ""
            black -> "WAKTU HABIS\\nSILAKAN HUBUNGI KASIR"''',1)
    _ts = _ts.replace('''            else -> {
                val sec = (remaining / 1000).coerceAtLeast(0)
                "SISA WAKTU  %02d:%02d".format(sec / 60, sec % 60)
            }''',
        '''            pausedRemaining > 0L -> { val sec=(pausedRemaining/1000).coerceAtLeast(0); (if(activeConsole.isBlank()) "" else activeConsole+"\\n")+"TIMER DIJEDA\\nSISA %02d:%02d:%02d".format(sec/3600,(sec/60)%60,sec%60) }
            else -> {
                val sec = (remaining / 1000).coerceAtLeast(0)
                (if(activeConsole.isBlank()) "" else activeConsole+"\\n")+"SISA WAKTU %02d:%02d:%02d".format(sec/3600,(sec/60)%60,sec%60)
            }''',1)
    _tv.write_text(_ts, encoding="utf-8")


# --- Build correction: restore consistent duration field and declare image target ---
if __name__ == "__main__" and len(sys.argv) > 1:
    import re as _re
    from pathlib import Path as _Path
    _root_fix = _Path(sys.argv[1])
    _remote_fix = _root_fix / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
    _src_fix = _remote_fix.read_text(encoding="utf-8")
    _src_fix = _src_fix.replace(
        'val hours=field("Durasi JAM","1",true);val minutePart=field("Durasi MENIT","0",true);val msg=field("Pesan bawah layar")',
        'val min=field("Durasi manual (menit)","60",true);val msg=field("Pesan bawah layar")')
    _src_fix = _src_fix.replace(
        'hours.setText(hour.toString());minutePart.setText("0")',
        'min.setText((hour*60).toString())')
    _src_fix = _src_fix.replace(
        'box.addView(label("Atur durasi lebih detail:",12f,muted));box.addView(hours);box.addView(minutePart);box.addView(msg)',
        'box.addView(label("Atau isi sendiri jumlah menit:",12f,muted));box.addView(min);box.addView(msg)')
    _src_fix = _src_fix.replace(
        'val duration=(hours.text.toString().toIntOrNull()?:0)*60+(minutePart.text.toString().toIntOrNull()?:0)',
        'val duration=min.text.toString().toIntOrNull()?:0')
    if "pendingImageTvIndex" in _src_fix and "private var pendingImageTvIndex" not in _src_fix:
        _src_fix = _re.sub(
            r'(class\s+MainActivity[^{]*\{)',
            r'\1\n    private var pendingImageTvIndex: Int = -1',
            _src_fix, count=1)
    _remote_fix.write_text(_src_fix, encoding="utf-8")


# --- Android TV launcher visibility: expose TV app in Android TV Home ---
if __name__ == "__main__" and len(sys.argv) > 1:
    import xml.etree.ElementTree as _ET
    from pathlib import Path as _PathTV
    _root_tv = _PathTV(sys.argv[1])
    _manifest_tv = _root_tv / "tvserver/src/main/AndroidManifest.xml"
    if not _manifest_tv.exists():
        _candidates = list((_root_tv / "tvserver").rglob("AndroidManifest.xml"))
        if _candidates:
            _manifest_tv = _candidates[0]
    if _manifest_tv.exists():
        _tree_tv = _ET.parse(_manifest_tv)
        _app_tv = _tree_tv.getroot()
        _ns_tv = "{http://schemas.android.com/apk/res/android}"
        _changed_tv = False
        for _filter_tv in _app_tv.findall(".//intent-filter"):
            _actions_tv = [_a.get(_ns_tv + "name") for _a in _filter_tv.findall("action")]
            _cats_tv = [_c.get(_ns_tv + "name") for _c in _filter_tv.findall("category")]
            if "android.intent.action.MAIN" in _actions_tv and "android.intent.category.LAUNCHER" in _cats_tv:
                if "android.intent.category.LEANBACK_LAUNCHER" not in _cats_tv:
                    _ET.SubElement(_filter_tv, "category", {_ns_tv + "name": "android.intent.category.LEANBACK_LAUNCHER"})
                    _changed_tv = True
        if _changed_tv:
            _ET.register_namespace("android", "http://schemas.android.com/apk/res/android")
            _tree_tv.write(_manifest_tv, encoding="utf-8", xml_declaration=True)
            print("Added LEANBACK_LAUNCHER to TV launcher activity")
        else:
            print("TV launcher category already present or MAIN/LAUNCHER filter not found")
    else:
        raise SystemExit("tvserver AndroidManifest.xml not found")


# --- Install the DS BILING logo as the launcher icon for HP and Android TV ---
if __name__ == "__main__" and len(sys.argv) > 1:
    import base64 as _b64_icon
    import re as _re_icon
    from pathlib import Path as _Path_icon
    _root_icon = _Path_icon(sys.argv[1])
    _asset_icon = _Path_icon(__file__).parent / "assets/ds_biling_icon.png.b64"
    if not _asset_icon.exists():
        raise SystemExit("DS BILING icon asset not found: " + str(_asset_icon))
    _icon_bytes = _b64_icon.b64decode(_asset_icon.read_text(encoding="ascii").strip())
    _modules_icon = ["remote", "tvserver"]
    for _module_icon in _modules_icon:
        _res_icon = _root_icon / _module_icon / "src/main/res"
        # A module may omit an empty res directory in its source ZIP; create it for launcher assets.
        _res_icon.mkdir(parents=True, exist_ok=True)
        for _density_icon, _size_icon in [("mipmap-mdpi", 48), ("mipmap-hdpi", 72), ("mipmap-xhdpi", 96), ("mipmap-xxhdpi", 144), ("mipmap-xxxhdpi", 192)]:
            _dir_icon = _res_icon / _density_icon
            _dir_icon.mkdir(parents=True, exist_ok=True)
            # Android scales the square transparent PNG for each launcher density.
            (_dir_icon / "ic_launcher.png").write_bytes(_icon_bytes)
        _manifest_icon = _root_icon / _module_icon / "src/main/AndroidManifest.xml"
        if not _manifest_icon.exists():
            _manifest_icon = next((_root_icon / _module_icon).rglob("AndroidManifest.xml"), None)
        if _manifest_icon is None or not _manifest_icon.exists():
            raise SystemExit("AndroidManifest.xml not found for " + _module_icon)
        _manifest_text_icon = _manifest_icon.read_text(encoding="utf-8")
        if 'android:icon="@mipmap/ic_launcher"' not in _manifest_text_icon:
            if _re_icon.search(r'<application\b', _manifest_text_icon):
                _manifest_text_icon = _re_icon.sub(r'<application\b', '<application android:icon="@mipmap/ic_launcher"', _manifest_text_icon, count=1)
            else:
                raise SystemExit("application tag not found in " + str(_manifest_icon))
        _manifest_icon.write_text(_manifest_text_icon, encoding="utf-8")
        print("Installed DS BILING launcher icon for " + _module_icon)
