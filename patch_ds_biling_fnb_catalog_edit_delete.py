#!/usr/bin/env python3
from pathlib import Path
import sys

root=Path(sys.argv[1])
p=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

helpers = r'''
    private fun editCatalogProduct(old:Product){
        val name=field("Nama produk",old.name)
        val cost=field("Harga pokok (Rp)",old.cost.toString(),true)
        val price=field("Harga jual (Rp)",old.price.toString(),true)
        val box=dialogColumn()
        listOf(name,cost,price).forEach{box.addView(it);gap(box,7)}
        AlertDialog.Builder(this).setTitle("EDIT PRODUK F&B").setView(box)
            .setPositiveButton("SIMPAN"){_,_->
                val newName=name.text.toString().trim()
                val newCost=cost.text.toString().toIntOrNull()
                val newPrice=price.text.toString().toIntOrNull()
                if(newName.isBlank()||newCost==null||newPrice==null||newCost<0||newPrice<0){
                    Toast.makeText(this,"Nama dan harga harus diisi dengan benar",Toast.LENGTH_LONG).show();return@setPositiveButton
                }
                val rows=products()
                val index=rows.indexOfFirst{it.name==old.name}
                if(index<0)return@setPositiveButton
                if(rows.any{it.name.equals(newName,true)&&it.name!=old.name}){
                    Toast.makeText(this,"Nama produk sudah digunakan",Toast.LENGTH_LONG).show();return@setPositiveButton
                }
                rows[index]=old.copy(name=newName,cost=newCost,price=newPrice)
                saveProducts(rows)
                if(newName!=old.name){
                    val recipe=fnbRecipe(old.name)
                    if(recipe.isNotEmpty()){saveFnbRecipe(newName,recipe);saveFnbRecipe(old.name,emptyMap())}
                }
                Toast.makeText(this,"Produk diperbarui. Transaksi lama tetap memakai harga saat transaksi.",Toast.LENGTH_LONG).show()
                render()
            }.setNegativeButton("BATAL",null).show()
    }

    private fun deleteCatalogProduct(old:Product){
        AlertDialog.Builder(this).setTitle("HAPUS PRODUK?")
            .setMessage("Produk \""+old.name+"\" akan dihapus dari daftar menu dan resep aktif. Riwayat penjualan, struk, serta harga transaksi lama tetap disimpan.")
            .setNegativeButton("BATAL",null)
            .setPositiveButton("HAPUS"){_,_->
                val rows=products()
                rows.removeAll{it.name==old.name}
                saveProducts(rows)
                saveFnbRecipe(old.name,emptyMap())
                fnbCart.removeAll{it.product==old.name}
                if(fnbCart.isEmpty())fnbCartTv=null
                Toast.makeText(this,"Produk dihapus dari menu; riwayat transaksi tetap tersimpan.",Toast.LENGTH_LONG).show()
                render()
            }.show()
    }
'''
if "private fun editCatalogProduct(" not in s:
    anchor="    private fun productEditor(){"
    if anchor not in s: raise SystemExit("productEditor anchor missing")
    s=s.replace(anchor,helpers+"\n"+anchor,1)

old='''            c.addView(label(product.name,14f,white,true))
            c.addView(label("Harga jual Rp"+rupiah(product.price)+" • "+(if(fnbRecipe(product.name).isEmpty())"Resep belum diatur" else "Stok "+available+" porsi"),12f,if(available<=5)yellow else green))
            content.addView(c);gap(content,5)'''
new='''            c.addView(label(product.name,14f,white,true))
            c.addView(label("Harga jual Rp"+rupiah(product.price)+" • "+(if(fnbRecipe(product.name).isEmpty())"Resep belum diatur" else "Stok "+available+" porsi"),12f,if(available<=5)yellow else green))
            if(role=="Owner"){
                val actions=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
                actions.addView(btn("EDIT",blue){editCatalogProduct(product)},LinearLayout.LayoutParams(0,-2,1f))
                actions.addView(btn("HAPUS",red){deleteCatalogProduct(product)},LinearLayout.LayoutParams(0,-2,1f))
                c.addView(actions)
            }
            content.addView(c);gap(content,5)'''
if old not in s: raise SystemExit("F&B management product row anchor missing")
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")
print("Owner product EDIT/HAPUS controls added; historical F&B sale snapshots preserved.")
