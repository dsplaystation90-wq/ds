#!/usr/bin/env python3
from pathlib import Path
import re,sys
p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

if "private fun fnbAddIngredientStock(" not in s:
    marker="    private fun fnbRecipeSettings(){"
    if marker not in s: raise SystemExit("fnbRecipeSettings anchor missing")
    helper=r'''
    private fun fnbAddIngredientStock(ing:FnbIngredient){
        val qty=field("Jumlah stok yang MASUK (tambahan)", "", true)
        val note=field("Catatan pembelian / penambahan")
        val box=dialogColumn()
        box.addView(label(ing.name,16f,white,true))
        box.addView(label("Stok sebelum: "+ing.stock+" sachet",12f,muted))
        box.addView(qty);gap(box,6);box.addView(note)
        AlertDialog.Builder(this).setTitle("TAMBAH STOK BAHAN")
            .setMessage("Masukkan jumlah barang yang baru dibeli. Jumlah ini akan DITAMBAHKAN ke stok lama.")
            .setView(box).setPositiveButton("TAMBAHKAN"){_,_->
                val amount=qty.text.toString().toIntOrNull()
                if(amount==null||amount<=0||note.text.toString().trim().isBlank()){
                    Toast.makeText(this,"Isi jumlah tambahan lebih dari 0 dan catatan",Toast.LENGTH_LONG).show()
                    return@setPositiveButton
                }
                val rows=fnbIngredients().toMutableList()
                val index=rows.indexOfFirst{it.name.equals(ing.name,true)}
                if(index<0){Toast.makeText(this,"Bahan lama tidak ditemukan. Tidak dibuatkan duplikat.",Toast.LENGTH_LONG).show();return@setPositiveButton}
                val old=rows[index]
                rows[index]=old.copy(stock=old.stock+amount)
                saveFnbIngredients(rows)
                stockAuditAdd(user,old.name,old.stock,old.stock+amount,old.cost,note.text.toString().trim())
                prefs.edit().putString("last_stock_update_employee",user).putLong("last_stock_update_at",System.currentTimeMillis()).apply()
                Toast.makeText(this,"Berhasil menambahkan "+amount+" sachet "+old.name+". Stok sekarang "+(old.stock+amount),Toast.LENGTH_LONG).show()
                fnbIngredientSettings()
            }.setNegativeButton("BATAL",null).show()
    }
'''
    s=s.replace(marker,helper+"\n"+marker,1)

pattern=r'    private fun fnbIngredientSettings\(\)\{.*?\n    \}\n    private fun editFnbIngredient'
replacement=r'''    private fun fnbIngredientSettings(){
        if(role!="Owner")return
        val rows=fnbIngredients()
        val names=rows.map{it.name+" • stok "+it.stock+" sachet"}.toTypedArray()
        val builder=AlertDialog.Builder(this).setTitle("BAHAN & STOK F&B")
            .setItems(names){_,which->
                val selected=rows[which]
                AlertDialog.Builder(this).setTitle(selected.name)
                    .setItems(arrayOf("TAMBAH STOK MASUK (+)","KOREKSI STOK FISIK","EDIT NAMA & MODAL","HAPUS BAHAN")){_,action->
                        when(action){
                            0->fnbAddIngredientStock(selected)
                            1->editFnbIngredientStock(selected)
                            2->editFnbIngredient(selected)
                            3->{
                                if(fnbRecipes().any{it.value.containsKey(selected.name)})
                                    Toast.makeText(this,"Bahan masih dipakai resep produk",Toast.LENGTH_LONG).show()
                                else{saveFnbIngredients(fnbIngredients().filterNot{it.name.equals(selected.name,true)});fnbIngredientSettings()}
                            }
                        }
                    }.setNegativeButton("KEMBALI",null).show()
            }
            .setPositiveButton("+ TAMBAH BAHAN BARU"){_,_->editFnbIngredient(null)}
            .setNeutralButton("ATUR RESEP"){_,_->fnbRecipeSettings()}
            .setNegativeButton("TUTUP",null)
        if(rows.isEmpty())builder.setMessage("Belum ada bahan. Tambahkan bahan baru terlebih dahulu.")
        builder.show()
    }
    private fun editFnbIngredient'''
s,n=re.subn(pattern,replacement,s,count=1,flags=re.S)
if n!=1: raise SystemExit("Bahan & Stok popup replacement failed")

if "private fun fnbOutOfStockPage()" not in s:
    marker="    private fun fnbStockCountPage(){"
    if marker not in s: raise SystemExit("fnbStockCountPage anchor missing")
    helper=r'''
    private fun fnbOutOfStockPage(){
        title("DAFTAR MENU STOK HABIS","Produk yang tidak dapat dijual karena bahan kosong atau resep belum diatur.")
        val ingredients=fnbIngredients()
        val emptyIngredients=ingredients.filter{it.stock<=0}
        content.addView(label("BAHAN HABIS",15f,white,true))
        if(emptyIngredients.isEmpty())content.addView(label("Tidak ada bahan dengan stok 0.",12f,green))
        emptyIngredients.forEach{ing->
            val c=card()
            c.addView(label(ing.name+" • 0 sachet",14f,red,true))
            c.addView(btn("TAMBAH STOK",green){fnbAddIngredientStock(ing)})
            content.addView(c)
        }
        val unavailable=products().filter{p->fnbRecipe(p.name).isEmpty()||fnbAvailableCount(p.name)<=0}
        content.addView(label("PRODUK TIDAK TERSEDIA",15f,white,true))
        if(unavailable.isEmpty())content.addView(label("Semua produk memiliki stok bahan yang cukup.",12f,green))
        unavailable.forEach{p->
            val recipe=fnbRecipe(p.name)
            val reasons=if(recipe.isEmpty())"Resep belum diatur" else recipe.entries.filter{entry->
                val ing=ingredients.firstOrNull{it.name.equals(entry.key,true)}
                ing==null||(ing.stock/entry.value)<=0
            }.joinToString(", "){entry->entry.key+" (stok "+(ingredients.firstOrNull{it.name.equals(entry.key,true)}?.stock?:0)+" sachet)"}
            val c=card()
            c.addView(label(p.name,14f,white,true))
            c.addView(label(if(recipe.isEmpty())reasons else if(reasons.isBlank())"Stok tidak mencukupi" else reasons,12f,red))
            c.addView(btn("ATUR RESEP",blue){editFnbRecipe(p.name)})
            content.addView(c)
        }
        content.addView(btn("KEMBALI KE F&B",panel){tab="F&B";render()})
    }
'''
    s=s.replace(marker,helper+"\n"+marker,1)

anchor='''        content.addView(stock);gap(content,9)'''
if anchor in s and 'btn("DAFTAR MENU STOK HABIS"' not in s:
    s=s.replace(anchor,anchor+'''
        content.addView(btn("DAFTAR MENU STOK HABIS",red){fnbOutOfStockPage()})
''',1)
elif 'btn("DAFTAR MENU STOK HABIS"' not in s:
    anchor='''        content.addView(btn("UPDATE STOK BAHAN (SACHET)",blue){fnbAddStockPopup()})'''
    if anchor in s:s=s.replace(anchor,anchor+'''\n        content.addView(btn("DAFTAR MENU STOK HABIS",red){fnbOutOfStockPage()})''',1)
    else:raise SystemExit("Cannot find F&B home insertion point for stock-out list")

pattern=r'    private fun fnbAddStockPopup\(\)\{.*?\n    \}'
replacement=r'''    private fun fnbAddStockPopup(){
        if(role!="Owner" && role!="Karyawan"){
            Toast.makeText(this,"Silakan login sebagai Owner atau Karyawan",Toast.LENGTH_LONG).show();return
        }
        val ingredients=fnbIngredients()
        if(ingredients.isEmpty()){
            AlertDialog.Builder(this).setTitle("UPDATE STOK F&B")
                .setMessage("Belum ada bahan terdaftar. Owner harus menambahkan bahan terlebih dahulu.")
                .setPositiveButton("TUTUP",null).show();return
        }
        val names=ingredients.map{it.name+" • "+it.stock+" sachet"}.toTypedArray()
        AlertDialog.Builder(this).setTitle("PILIH BAHAN YANG SUDAH ADA")
            .setItems(names){_,which->fnbAddIngredientStock(ingredients[which])}
            .setNegativeButton("BATAL",null).show()
    }'''
s,n=re.subn(pattern,replacement,s,count=1,flags=re.S)
if n!=1:raise SystemExit("Could not enforce existing-ingredient restock picker")

p.write_text(s,encoding="utf-8")
print("F&B inventory consistency: additive restock, separate physical correction, no duplicate ingredient creation, and explicit out-of-stock page installed.")
