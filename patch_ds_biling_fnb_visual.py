from pathlib import Path
import sys

root=Path(sys.argv[1])
p=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

if "private var selectedFnbCategory" not in s:
    marker="    private fun foodPage(){"
    if marker not in s: raise SystemExit("foodPage anchor missing")
    helpers=r'''
    private var selectedFnbCategory="Semua"
    private fun fnbCategory(name:String):String{
        val n=name.lowercase(Locale.ROOT)
        return when{
            listOf("kopi","teh","susu","joss","jus","es ","air","minum","cokelat","coklat","matcha").any{n.contains(it)}->"Minuman"
            listOf("mie","mi ","roti","sosis","nugget","kentang","burger","sandwich","goreng").any{n.contains(it)}->"Makanan Ringan"
            listOf("snack","keripik","chips","chiki","wafer","biskuit","biscuit","ciki").any{n.contains(it)}->"Snack"
            else->"Lainnya"
        }
    }
    private fun changeFnbCartQty(product:String,delta:Int){
        val i=fnbCart.indexOfFirst{it.product==product};if(i<0)return
        val item=fnbCart[i];val next=item.qty+delta
        if(next<=0){fnbCart.removeAt(i)}else{
            val candidate=fnbCart.toMutableList();candidate[i]=item.copy(qty=next)
            if(!canConsumeFnbCart(candidate)){Toast.makeText(this,"Stok bahan tidak cukup",Toast.LENGTH_SHORT).show();return}
            fnbCart[i]=item.copy(qty=next)
        }
        if(fnbCart.isEmpty())fnbCartTv=null
        render()
    }
'''
    s=s.replace(marker,helpers+"\n"+marker,1)

start=s.index("    private fun foodPage(){")
end=s.index("    private fun addToFnbCart(",start)
new=r'''    private fun foodPage(){
        val tvContext=foodTvContext
        title(if(tvContext==null)"F&B DS GAME" else "F&B • "+tvContext,
            "Menu, stok bahan, dan pesanan dalam satu halaman.")
        if(tvContext!=null)content.addView(btn("← Kembali ke Dashboard TV",panel){foodTvContext=null;tab="Beranda";render()})

        val summary=card()
        summary.addView(label("DS BILING  •  FOOD & BEVERAGE",17f,white,true))
        summary.addView(label("Pilih menu • Atur jumlah • Proses pesanan",11f,cyan))
        val summaryRow=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL;gravity=Gravity.CENTER_VERTICAL}
        val info=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL;layoutParams=LinearLayout.LayoutParams(0,-2,1f)}
        info.addView(label(products().size.toString()+" PRODUK",14f,white,true))
        info.addView(label(fnbIngredients().size.toString()+" JENIS BAHAN",11f,muted))
        summaryRow.addView(info)
        summaryRow.addView(btn("RIWAYAT",panel){tab="Tagihan";render()})
        summary.addView(summaryRow);content.addView(summary);gap(content,8)

        if(role=="Owner"){
            val manage=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
            manage.addView(btn("+ PRODUK",purple){productEditor()},LinearLayout.LayoutParams(0,-2,1f))
            manage.addView(btn("BAHAN & STOK",blue){fnbIngredientSettings()},LinearLayout.LayoutParams(0,-2,1f))
            content.addView(manage)
            content.addView(btn("ATUR RESEP PRODUK",panel){fnbRecipeSettings()})
        }

        val stock=card()
        val stockHead=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL;gravity=Gravity.CENTER_VERTICAL}
        val stockTitle=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL;layoutParams=LinearLayout.LayoutParams(0,-2,1f)}
        stockTitle.addView(label("STOK BAHAN",15f,white,true))
        stockTitle.addView(label("Persediaan dalam satuan sachet",10f,muted))
        stockHead.addView(stockTitle)
        stockHead.addView(btn("UPDATE",blue){fnbStockCountPage()})
        stock.addView(stockHead)
        val ingredients=fnbIngredients()
        if(ingredients.isEmpty())stock.addView(label("Belum ada bahan. Owner tambahkan bahan dan atur resep.",12f,muted))
        else ingredients.forEach{ing->
            val r=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL;gravity=Gravity.CENTER_VERTICAL}
            r.addView(label(ing.name,12f,white,true),LinearLayout.LayoutParams(0,-2,1f))
            r.addView(label(ing.stock.toString()+" sachet",12f,if(ing.stock<=5)red else green,true))
            stock.addView(r)
        }
        content.addView(stock);gap(content,9)

        content.addView(label("PILIH KATEGORI",15f,white,true))
        val categories=listOf("Semua","Minuman","Makanan Ringan","Snack","Lainnya")
        val catRow=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
        categories.forEach{cat->
            catRow.addView(btn(if(selectedFnbCategory==cat)"✓ "+cat else cat,
                if(selectedFnbCategory==cat)blue else panel){selectedFnbCategory=cat;render()},
                LinearLayout.LayoutParams(0,-2,1f))
        }
        content.addView(catRow);gap(content,7)
        content.addView(label("DAFTAR MENU",15f,white,true))
        val all=products()
        val visible=all.withIndex().filter{selectedFnbCategory=="Semua"||fnbCategory(it.value.name)==selectedFnbCategory}
        if(visible.isEmpty())content.addView(label("Belum ada produk pada kategori ini. Periksa nama produk atau pilih Semua.",12f,muted))
        visible.forEach{entry->
            val i=entry.index;val p=entry.value
            val available=if(fnbRecipe(p.name).isEmpty())0 else fnbAvailableCount(p.name)
            val c=card()
            val row=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL;gravity=Gravity.CENTER_VERTICAL}
            val info=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL;layoutParams=LinearLayout.LayoutParams(0,-2,1f);setPadding(dp(5),dp(3),dp(5),dp(3))}
            val emoji=when(fnbCategory(p.name)){"Minuman"->"☕";"Makanan Ringan"->"🍜";"Snack"->"🍟";else->"🧾"}
            info.addView(label(emoji+"  "+p.name,15f,white,true))
            info.addView(label("Rp"+rupiah(p.price),14f,cyan,true))
            info.addView(label(if(fnbRecipe(p.name).isEmpty())"Resep belum diatur" else "Stok: "+available+" porsi",
                11f,if(available<=5)red else green,true))
            row.addView(info)
            row.addView(btn(if(available>0)"＋ TAMBAH" else "HABIS",if(available>0)green else panel){
                if(available>0)addToFnbCart(i,tvContext)else Toast.makeText(this,"Atur resep atau periksa stok bahan",Toast.LENGTH_SHORT).show()
            })
            c.addView(row);content.addView(c);gap(content,5)
        }

        val cart=card()
        cart.addView(label("KERANJANG PESANAN",16f,white,true))
        if(fnbCart.isEmpty())cart.addView(label("Belum ada pesanan. Tekan TAMBAH pada menu.",12f,muted))
        else{
            fnbCart.forEach{item->
                val r=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL;gravity=Gravity.CENTER_VERTICAL}
                val info=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL;layoutParams=LinearLayout.LayoutParams(0,-2,1f)}
                info.addView(label(item.product,13f,white,true))
                info.addView(label("Rp"+rupiah(item.qty*item.unitPrice),11f,cyan))
                r.addView(info)
                r.addView(btn("−",panel){changeFnbCartQty(item.product,-1)})
                r.addView(label("  "+item.qty+"  ",14f,white,true))
                r.addView(btn("+",blue){changeFnbCartQty(item.product,1)})
                cart.addView(r);gap(cart,4)
            }
            val total=fnbCart.sumOf{it.qty*it.unitPrice}
            cart.addView(label("TOTAL PESANAN",11f,muted))
            cart.addView(label("Rp"+rupiah(total),23f,green,true))
            cart.addView(btn("PROSES PESANAN & CETAK STRUK",green){checkoutFnbCart()})
            cart.addView(btn("KOSONGKAN KERANJANG",panel){fnbCart.clear();fnbCartTv=null;render()})
        }
        content.addView(cart);gap(content,9)

        content.addView(label("RIWAYAT TRANSAKSI F&B",15f,white,true))
        val sales=fnbSales().sortedByDescending{it.id}
        if(sales.isEmpty())content.addView(label("Belum ada transaksi F&B.",12f,muted))
        sales.forEach{sale->
            val c=card();val row=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL;gravity=Gravity.CENTER_VERTICAL}
            val info=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL;layoutParams=LinearLayout.LayoutParams(0,-2,1f)}
            info.addView(label(sale.product+" × "+sale.qty,13f,white,true))
            info.addView(label(sale.tv+" • "+sale.employee+" • "+SimpleDateFormat("dd/MM HH:mm",Locale.US).format(Date(sale.orderId)),10f,muted))
            info.addView(label("Rp"+rupiah(sale.qty*sale.unitPrice),11f,cyan,true))
            row.addView(info)
            val actions=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL}
            if(sale.id==sales.filter{it.orderId==sale.orderId}.minOf{it.id})actions.addView(btn("CETAK",green){showReceiptEditor(buildFnbReceipt(sales.filter{it.orderId==sale.orderId}))})
            actions.addView(btn("EDIT",blue){editFnbSale(sale.id)})
            actions.addView(btn("BATAL",red){cancelFnbSale(sale.id)})
            row.addView(actions);c.addView(row);content.addView(c);gap(content,5)
        }
    }
'''
s=s[:start]+new+s[end:]
p.write_text(s,encoding="utf-8")
print("Applied visual F&B redesign: stock panel, category tabs, product cards and cart quantity controls")
