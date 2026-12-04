from pathlib import Path
import re,sys

root=Path(sys.argv[1])
p=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

start=s.index("    private fun foodPage(){")
end=s.index("    private fun addToFnbCart(",start)
new=r'''    private fun foodPage(){
        val tvContext=foodTvContext
        title(if(tvContext==null)"F&B DS GAME" else "F&B • "+tvContext,
            "Pilih produk, masukkan ke keranjang, lalu proses satu transaksi.")
        if(tvContext!=null)content.addView(btn("← Kembali ke Dashboard TV",panel){foodTvContext=null;tab="Beranda";render()})

        val summary=card()
        summary.addView(label("PESANAN MAKANAN & MINUMAN",16f,white,true))
        summary.addView(label("Menu • Harga • Stok bahan otomatis",12f,cyan))
        val summaryRow=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL;gravity=Gravity.CENTER_VERTICAL}
        val productCount=products().size
        val ingredientCount=fnbIngredients().size
        val left=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL;layoutParams=LinearLayout.LayoutParams(0,-2,1f)}
        left.addView(label("$productCount Produk",15f,white,true))
        left.addView(label("$ingredientCount Bahan",11f,muted))
        summaryRow.addView(left)
        summaryRow.addView(btn("RIWAYAT",panel){tab="Tagihan";render()})
        summary.addView(summaryRow)
        content.addView(summary);gap(content,8)

        if(role=="Owner"){
            val manage=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
            manage.addView(btn("+ PRODUK",purple){productEditor()},LinearLayout.LayoutParams(0,-2,1f))
            manage.addView(btn("BAHAN & STOK",blue){fnbIngredientSettings()},LinearLayout.LayoutParams(0,-2,1f))
            content.addView(manage)
            content.addView(btn("ATUR RESEP PRODUK",panel){fnbRecipeSettings()})
        }
        content.addView(btn("UPDATE STOK BAHAN (SACHET)",blue){fnbStockCountPage()})
        gap(content,7)
        content.addView(label("PILIH MENU",17f,white,true))
        content.addView(label("Stok yang ditampilkan adalah jumlah porsi yang bisa dibuat dari bahan tersedia.",11f,muted))
        val ps=products()
        if(ps.isEmpty())content.addView(label("Belum ada produk F&B. Owner dapat menambahkan produk.",13f,muted))
        ps.forEachIndexed{i,p->
            val available=if(fnbRecipe(p.name).isEmpty())0 else fnbAvailableCount(p.name)
            val c=card()
            val row=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL;gravity=Gravity.CENTER_VERTICAL}
            val info=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL;layoutParams=LinearLayout.LayoutParams(0,-2,1f);setPadding(dp(4),dp(3),dp(6),dp(3))}
            info.addView(label(p.name,16f,white,true))
            info.addView(label("Rp"+rupiah(p.price),15f,cyan,true))
            info.addView(label(if(fnbRecipe(p.name).isEmpty())"Resep belum diatur" else "Tersedia $available porsi",
                12f,if(available<=5)red else green,true))
            row.addView(info)
            row.addView(btn(if(available>0)"＋ TAMBAH" else "HABIS",if(available>0)green else panel){if(available>0)addToFnbCart(i,tvContext) else Toast.makeText(this,"Stok bahan tidak cukup atau resep belum diatur",Toast.LENGTH_SHORT).show()})
            c.addView(row)
            content.addView(c);gap(content,6)
        }

        val cartCard=card()
        cartCard.addView(label("KERANJANG PESANAN",16f,white,true))
        if(fnbCart.isEmpty())cartCard.addView(label("Belum ada pesanan. Tekan TAMBAH pada menu.",12f,muted))
        else{
            fnbCart.forEach{item->
                val row=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL;gravity=Gravity.CENTER_VERTICAL}
                val info=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL;layoutParams=LinearLayout.LayoutParams(0,-2,1f)}
                info.addView(label(item.product+" × "+item.qty,14f,white,true))
                info.addView(label("Rp"+rupiah(item.qty*item.unitPrice),12f,cyan))
                row.addView(info)
                row.addView(btn("HAPUS",red){fnbCart.removeAll{it.product==item.product};if(fnbCart.isEmpty())fnbCartTv=null;render()})
                cartCard.addView(row);gap(cartCard,4)
            }
            val total=fnbCart.sumOf{it.qty*it.unitPrice}
            cartCard.addView(label("TOTAL FNB",11f,muted))
            cartCard.addView(label("Rp"+rupiah(total),22f,green,true))
            cartCard.addView(btn("PROSES PESANAN & CETAK STRUK",green){checkoutFnbCart()})
            cartCard.addView(btn("KOSONGKAN KERANJANG",panel){fnbCart.clear();fnbCartTv=null;render()})
        }
        content.addView(cartCard);gap(content,10)

        content.addView(label("RIWAYAT TRANSAKSI F&B",16f,white,true))
        val sales=fnbSales().sortedByDescending{it.id}
        if(sales.isEmpty())content.addView(label("Belum ada transaksi F&B.",13f,muted))
        sales.forEach{sale->
            val c=card();val row=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL;gravity=Gravity.CENTER_VERTICAL}
            val info=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL;layoutParams=LinearLayout.LayoutParams(0,-2,1f)}
            info.addView(label(sale.product+" × "+sale.qty,14f,white,true))
            info.addView(label(sale.tv+" • "+sale.employee+" • "+SimpleDateFormat("dd/MM HH:mm",Locale.US).format(Date(sale.orderId)),11f,muted))
            info.addView(label("Rp"+rupiah(sale.qty*sale.unitPrice),12f,cyan,true))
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
print("FNB home screen redesign applied")
