#!/usr/bin/env python3
from pathlib import Path
import sys

root=Path(sys.argv[1])
p=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

if "private fun fnbStockManagementPage()" not in s:
    marker="    private fun fnbOutOfStockPage(){"
    if marker not in s: raise SystemExit("fnbOutOfStockPage anchor missing")
    helper=r'''
    private fun fnbStockManagementPage(){
        val rows=fnbIngredients()
        val box=dialogColumn()
        box.addView(label("STOK BAHAN F&B",17f,white,true))
        box.addView(label("Persediaan bahan saat ini. Pilih tindakan pada bahan yang ingin diubah.",12f,muted))
        gap(box,8)
        if(rows.isEmpty()){
            box.addView(label("Belum ada bahan. Minta Owner menambahkan data bahan terlebih dahulu.",13f,muted))
        }
        rows.forEach{ing->
            val c=card()
            c.addView(label(ing.name,15f,white,true))
            c.addView(label("STOK TERSEDIA: "+ing.stock+" sachet",13f,if(ing.stock<=0)red else green,true))
            c.addView(btn("＋ STOK MASUK",green){fnbAddIngredientStock(ing)})
            gap(c,5)
            c.addView(btn("KOREKSI STOK FISIK",blue){editFnbIngredientStock(ing)})
            box.addView(c);gap(box,8)
        }
        val scroll=ScrollView(this).apply{
            isFillViewport=true
            isVerticalScrollBarEnabled=true
            addView(box)
        }
        val dialog=AlertDialog.Builder(this)
            .setTitle("LIHAT & UPDATE STOK BAHAN")
            .setView(scroll)
            .setNegativeButton("TUTUP",null)
            .create()
        dialog.setOnShowListener{
            val metrics=resources.displayMetrics
            dialog.window?.setLayout((metrics.widthPixels*0.94f).toInt(),(metrics.heightPixels*0.82f).toInt())
            dialog.window?.setSoftInputMode(android.view.WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE)
        }
        dialog.show()
        dialog.window?.setLayout((resources.displayMetrics.widthPixels*0.94f).toInt(),(resources.displayMetrics.heightPixels*0.82f).toInt())
    }

    private fun fnbOutOfStockPopup(){
        val unavailable=products().filter{p->fnbRecipe(p.name).isEmpty()||fnbAvailableCount(p.name)<=0}
        val message=if(unavailable.isEmpty()){
            "Semua menu memiliki stok bahan yang cukup dan siap dipesan."
        }else{
            unavailable.joinToString("\n\n"){product->
                val recipe=fnbRecipe(product.name)
                val reason=if(recipe.isEmpty())"Resep belum diatur oleh Owner" else {
                    val lacking=recipe.entries.filter{entry->
                        val ing=fnbIngredients().firstOrNull{it.name.equals(entry.key,true)}
                        ing==null||ing.stock<entry.value
                    }.joinToString(", "){entry->
                        val ing=fnbIngredients().firstOrNull{it.name.equals(entry.key,true)}
                        entry.key+" (stok "+(ing?.stock?:0)+" sachet; perlu "+entry.value+")"
                    }
                    if(lacking.isBlank())"Stok bahan tidak cukup untuk membuat 1 porsi" else lacking
                }
                "• "+product.name+"\n  "+reason
            }
        }
        AlertDialog.Builder(this)
            .setTitle(if(unavailable.isEmpty())"STOK MENU AMAN" else "DAFTAR MENU STOK HABIS")
            .setMessage(message)
            .setPositiveButton("TUTUP",null)
            .apply{
                if(unavailable.isNotEmpty())setNeutralButton("LIHAT STOK BAHAN"){_,_->fnbStockManagementPage()}
            }.show()
    }
'''
    s=s.replace(marker,helper+"\n"+marker,1)

# Rename the Owner-only master-data entry so it is not confused with stock updates.
s=s.replace('btn("BAHAN & STOK",blue){fnbIngredientSettings()}',
            'btn("DATA BAHAN",blue){fnbIngredientSettings()}',1)

# The incoming-stock button must add quantities, not reopen the same master-data list.
old='content.addView(btn("UPDATE STOK BAHAN MASUK",green){fnbIngredientSettings()})'
new='content.addView(btn("UPDATE STOK BAHAN MASUK",green){fnbAddStockPopup()})'
if old not in s: raise SystemExit("UPDATE STOK BAHAN MASUK button anchor missing")
s=s.replace(old,new,1)

# Replace the old full-page stock-out navigation with the requested popup.
old='content.addView(btn("DAFTAR MENU STOK HABIS",red){fnbOutOfStockPage()})'
new='content.addView(btn("DAFTAR MENU STOK HABIS",red){fnbOutOfStockPopup()})'
if old not in s: raise SystemExit("DAFTAR MENU STOK HABIS button anchor missing")
s=s.replace(old,new,1)

# Make stock controls available to employees too, without exposing ingredient costs.
anchor='''            content.addView(btn("DAFTAR MENU STOK HABIS",red){fnbOutOfStockPopup()})
        }
        content.addView(label("CARI PRODUK F&B",13f,white,true))'''
replacement='''            content.addView(btn("DAFTAR MENU STOK HABIS",red){fnbOutOfStockPopup()})
        }else{
            content.addView(btn("LIHAT & UPDATE STOK BAHAN",blue){fnbStockManagementPage()})
            content.addView(btn("UPDATE STOK BAHAN MASUK",green){fnbAddStockPopup()})
            content.addView(btn("DAFTAR MENU STOK HABIS",red){fnbOutOfStockPopup()})
        }
        content.addView(label("CARI PRODUK F&B",13f,white,true))'''
if anchor not in s: raise SystemExit("F&B home employee insertion anchor missing")
s=s.replace(anchor,replacement,1)

p.write_text(s,encoding="utf-8")
print("Separated F&B master ingredients, current stock management, incoming stock entry, and out-of-stock popup.")
