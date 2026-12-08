#!/usr/bin/env python3
from pathlib import Path
import re, sys

p = Path(sys.argv[1]) / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text(encoding="utf-8")

# Replace the ingredients page with a compact popup menu.
pattern = r'    private fun fnbIngredientSettings\(\)\{.*?\n    \}\n    private fun editFnbIngredient'
replacement = r'''    private fun fnbIngredientSettings(){
        if(role!="Owner")return
        val rows=fnbIngredients()
        val names=rows.map{it.name+" • "+it.stock+" sachet"}.toTypedArray()
        val builder=AlertDialog.Builder(this).setTitle("BAHAN & STOK F&B")
            .setItems(names){_,which->
                val selected=rows[which]
                AlertDialog.Builder(this).setTitle(selected.name)
                    .setItems(arrayOf("ISI / TAMBAH STOK","EDIT NAMA & MODAL","HAPUS BAHAN")){_,action->
                        when(action){
                            0->editFnbIngredientStock(selected)
                            1->editFnbIngredient(selected)
                            2->{
                                if(fnbRecipes().any{it.value.containsKey(selected.name)})
                                    Toast.makeText(this,"Bahan masih dipakai resep produk",Toast.LENGTH_LONG).show()
                                else{
                                    saveFnbIngredients(fnbIngredients().filterNot{it.name==selected.name})
                                    fnbIngredientSettings()
                                }
                            }
                        }
                    }.setNegativeButton("KEMBALI",null).show()
            }
            .setPositiveButton("+ TAMBAH BAHAN"){_,_->editFnbIngredient(null)}
            .setNeutralButton("ATUR RESEP"){_,_->fnbRecipeSettings()}
            .setNegativeButton("TUTUP",null)
        if(rows.isEmpty())builder.setMessage("Belum ada bahan. Tekan + TAMBAH BAHAN untuk mulai.")
        builder.show()
    }
    private fun editFnbIngredient'''
s,n=re.subn(pattern,replacement,s,count=1,flags=re.S)
if n!=1:
    raise SystemExit("Fungsi Bahan & Stok tidak ditemukan untuk dijadikan popup")

# Add persistent search state and a search field/button to the category selection.
if "private var fnbSearchQuery" not in s:
    marker = "    private var selectedFnbCategory="
    if marker not in s:
        raise SystemExit("State kategori F&B tidak ditemukan")
    s=s.replace(marker,"    private var fnbSearchQuery=\"\"\n"+marker,1)

needle = '''        content.addView(catRow);gap(content,7)
        content.addView(label("DAFTAR MENU",15f,white,true))
        val all=products()
        val visible=all.withIndex().filter{selectedFnbCategory=="Semua"||fnbCategory(it.value.name)==selectedFnbCategory}'''
replacement = '''        content.addView(catRow);gap(content,7)
        content.addView(label("CARI MENU",13f,white,true))
        val searchInput=field("Ketik nama produk, misalnya kopi / mie",fnbSearchQuery)
        content.addView(searchInput)
        val searchActions=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
        searchActions.addView(btn("CARI",blue){fnbSearchQuery=searchInput.text.toString().trim();render()},LinearLayout.LayoutParams(0,-2,1f))
        searchActions.addView(btn("RESET",panel){fnbSearchQuery="";selectedFnbCategory="Semua";render()},LinearLayout.LayoutParams(0,-2,1f))
        content.addView(searchActions);gap(content,7)
        content.addView(label("DAFTAR MENU",15f,white,true))
        val all=products()
        val query=fnbSearchQuery.trim().lowercase(Locale.ROOT)
        val visible=all.withIndex().filter{
            (selectedFnbCategory=="Semua"||fnbCategory(it.value.name)==selectedFnbCategory) &&
            (query.isBlank()||it.value.name.lowercase(Locale.ROOT).contains(query))
        }'''
if needle not in s:
    raise SystemExit("Area kategori F&B tidak cocok; pencarian tidak dapat dipasang dengan aman")
s=s.replace(needle,replacement,1)


# Make ATUR RESEP a compact popup selector instead of a long page.
pattern = r'    private fun fnbRecipeSettings\\(\\)\\{.*?\\n    \\}\\n    private fun editFnbRecipe'
replacement = r'''    private fun fnbRecipeSettings(){
        if(role!="Owner")return
        val rows=products()
        val names=rows.map{p->
            val recipe=fnbRecipe(p.name)
            p.name+" • "+if(recipe.isEmpty())"Resep belum diatur" else recipe.entries.joinToString(" + "){it.key+" x"+it.value}
        }.toTypedArray()
        val builder=AlertDialog.Builder(this)
            .setTitle("ATUR RESEP PRODUK F&B")
            .setItems(names){_,which->editFnbRecipe(rows[which].name)}
            .setNegativeButton("TUTUP",null)
        if(rows.isEmpty())builder.setMessage("Belum ada produk F&B.")
        builder.show()
    }
    private fun editFnbRecipe'''
s,n=re.subn(pattern,replacement,s,count=1,flags=re.S)
if n!=1:
    raise SystemExit("Fungsi fnbRecipeSettings tidak ditemukan; batal agar fitur resep tidak rusak")

p.write_text(s,encoding="utf-8")
print("Popup Bahan & Stok and searchable F&B category/product list applied.")
