from pathlib import Path
import re,sys
root=Path(sys.argv[1]);p=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt";s=p.read_text(encoding="utf-8")
if "private data class FnbIngredient" not in s:
    a="    private data class FnbSale("
    if a not in s: raise SystemExit("FnbSale anchor missing")
    s=s.replace(a,"    private data class FnbIngredient(val name:String,val stock:Int,val cost:Int=0)\n"+a,1)
helpers=r'''
    private fun fnbIngredients():MutableList<FnbIngredient> = (prefs.getString("fnb_ingredients","")?:"").lines().filter{it.isNotBlank()}.mapNotNull{line->
        val a=line.split("|");if(a.size>=2)FnbIngredient(a[0],a[1].toIntOrNull()?:0,a.getOrNull(2)?.toIntOrNull()?:0)else null
    }.toMutableList()
    private fun saveFnbIngredients(rows:List<FnbIngredient>){prefs.edit().putString("fnb_ingredients",rows.joinToString("\n"){listOf(it.name.replace("|","/"),it.stock,it.cost).joinToString("|")}).apply()}
    private fun fnbRecipes():Map<String,Map<String,Int>>{
        val out=linkedMapOf<String,MutableMap<String,Int>>()
        (prefs.getString("fnb_recipes","")?:"").lines().filter{it.isNotBlank()}.forEach{line->val a=line.split("|");if(a.size>=3){val q=a[2].toIntOrNull()?:0;if(q>0)out.getOrPut(a[0]){linkedMapOf()}[a[1]]=q}}
        return out
    }
    private fun saveFnbRecipe(product:String,recipe:Map<String,Int>){
        val all=fnbRecipes().mapValues{it.value.toMutableMap()}.toMutableMap()
        if(recipe.isEmpty())all.remove(product)else all[product]=recipe.filterValues{it>0}.toMutableMap()
        prefs.edit().putString("fnb_recipes",all.flatMap{(n,items)->items.map{(ing,q)->listOf(n.replace("|","/"),ing.replace("|","/"),q).joinToString("|")}}.joinToString("\n")).apply()
    }
    private fun fnbRecipe(product:String)=fnbRecipes()[product]?:emptyMap()
    private fun fnbAvailableCount(product:String):Int{
        val recipe=fnbRecipe(product);if(recipe.isEmpty())return 0
        val stock=fnbIngredients().associateBy{it.name}
        return recipe.map{(n,q)->(stock[n]?.stock?:0)/q}.minOrNull()?:0
    }
    private fun canConsumeRecipe(product:String,qty:Int):Boolean{
        if(qty<=0)return false
        val recipe=fnbRecipe(product);if(recipe.isEmpty())return false
        val stock=fnbIngredients().associateBy{it.name}
        return recipe.all{(n,q)->(stock[n]?.stock?:-1)>=q*qty}
    }
    private fun canConsumeFnbCart(items:List<FnbCartItem>):Boolean{
        val required=linkedMapOf<String,Int>()
        items.forEach{item->val recipe=fnbRecipe(item.product);if(recipe.isEmpty())return false;recipe.forEach{(n,q)->required[n]=(required[n]?:0)+q*item.qty}}
        val stock=fnbIngredients().associateBy{it.name}
        return required.all{(n,q)->(stock[n]?.stock?:-1)>=q}
    }
    private fun consumeFnbCart(items:List<FnbCartItem>):Boolean{
        val required=linkedMapOf<String,Int>()
        items.forEach{item->val recipe=fnbRecipe(item.product);if(recipe.isEmpty())return false;recipe.forEach{(name,qty)->required[name]=(required[name]?:0)+qty*item.qty}}
        val rows=fnbIngredients().toMutableList()
        required.forEach{(name,qty)->
            val i=rows.indexOfFirst{it.name==name}
            if(i<0||rows[i].stock<qty)return false
            rows[i]=rows[i].copy(stock=rows[i].stock-qty)
        }
        saveFnbIngredients(rows)
        return true
    }
    private fun adjustRecipeStock(product:String,qty:Int):Boolean{
        if(qty==0)return true
        val recipe=fnbRecipe(product);if(recipe.isEmpty()||(qty>0&&!canConsumeRecipe(product,qty)))return false
        val rows=fnbIngredients().toMutableList()
        recipe.forEach{(n,q)->val i=rows.indexOfFirst{it.name==n};if(i<0)return false;val v=rows[i].stock-q*qty;if(v<0)return false;rows[i]=rows[i].copy(stock=v)}
        saveFnbIngredients(rows);return true
    }
    private fun fnbIngredientSettings(){
        if(role!="Owner")return
        title("Bahan & Stok F&B","Satuan stok: sachet. Bahan yang sama dapat dipakai beberapa produk.")
        content.addView(btn("+ TAMBAH BAHAN",green){editFnbIngredient(null)})
        fnbIngredients().forEach{ing->
            val c=card();val row=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL;gravity=Gravity.CENTER_VERTICAL}
            val info=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL;layoutParams=LinearLayout.LayoutParams(0,-2,1f)}
            info.addView(label(ing.name,15f,white,true));info.addView(label("Stok "+ing.stock+" sachet • Modal Rp"+rupiah(ing.cost),12f,cyan))
            row.addView(info)
            row.addView(btn("ISI STOK",green){editFnbIngredientStock(ing)})
            row.addView(btn("EDIT",blue){editFnbIngredient(ing)})
            row.addView(btn("HAPUS",red){if(fnbRecipes().any{it.value.containsKey(ing.name)})Toast.makeText(this,"Bahan masih dipakai resep",Toast.LENGTH_LONG).show()else{saveFnbIngredients(fnbIngredients().filterNot{it.name==ing.name});fnbIngredientSettings()}})
            c.addView(row);content.addView(c)
        }
        content.addView(btn("KELOLA RESEP PRODUK",purple){fnbRecipeSettings()})
        content.addView(btn("KEMBALI",panel){tab="F&B";render()})
    }
    private fun editFnbIngredient(old:FnbIngredient?){
        val n=field("Nama bahan",old?.name?:"");val q=field("Stok (sachet)",old?.stock?.toString()?:"0",true);val cost=field("Modal per sachet (Rp)",old?.cost?.toString()?:"0",true)
        val box=dialogColumn();listOf(n,q,cost).forEach{box.addView(it);gap(box,6)}
        AlertDialog.Builder(this).setTitle("Bahan F&B").setView(box).setPositiveButton("SIMPAN"){_,_->
            val name=n.text.toString().trim();val stock=q.text.toString().toIntOrNull()?:-1;val c=cost.text.toString().toIntOrNull()?:-1
            if(name.isBlank()||stock<0||c<0){Toast.makeText(this,"Periksa nama dan angka stok/modal",Toast.LENGTH_LONG).show();return@setPositiveButton}
            val rows=fnbIngredients()
            if(old==null&&rows.any{it.name.equals(name,true)}){Toast.makeText(this,"Nama bahan sudah ada",Toast.LENGTH_LONG).show();return@setPositiveButton}
            if(old!=null&&old.name!=name&&fnbRecipes().any{it.value.containsKey(old.name)}){Toast.makeText(this,"Bahan dipakai resep; jangan ganti nama",Toast.LENGTH_LONG).show();return@setPositiveButton}
            if(old==null)rows.add(FnbIngredient(name,stock,c))else{val i=rows.indexOfFirst{it.name==old.name};if(i>=0)rows[i]=FnbIngredient(name,stock,c)}
            saveFnbIngredients(rows);fnbIngredientSettings()
        }.setNegativeButton("BATAL",null).show()
    }
    private fun editFnbIngredientStock(ing:FnbIngredient){
        val stock=field("Jumlah stok fisik (sachet)",ing.stock.toString(),true)
        val reason=field("Catatan update (contoh: beli stok baru)")
        val box=dialogColumn()
        box.addView(label(ing.name,16f,white,true))
        box.addView(label("Stok saat ini: "+ing.stock+" sachet",12f,muted))
        box.addView(stock);gap(box,6);box.addView(reason)
        AlertDialog.Builder(this).setTitle("UPDATE STOK BAHAN").setView(box).setPositiveButton("SIMPAN"){_,_->
            val value=stock.text.toString().toIntOrNull()
            val note=reason.text.toString().trim()
            if(value==null||value<0||note.isBlank()){
                Toast.makeText(this,"Isi jumlah stok dan catatan update",Toast.LENGTH_LONG).show()
                return@setPositiveButton
            }
            val rows=fnbIngredients().toMutableList()
            val index=rows.indexOfFirst{it.name==ing.name}
            if(index<0){Toast.makeText(this,"Bahan tidak ditemukan",Toast.LENGTH_LONG).show();return@setPositiveButton}
            val old=rows[index]
            rows[index]=old.copy(stock=value)
            saveFnbIngredients(rows)
            if(value!=old.stock)stockAuditAdd(user,old.name,old.stock,value,old.cost,note)
            prefs.edit().putString("last_stock_update_employee",user).putLong("last_stock_update_at",System.currentTimeMillis()).apply()
            Toast.makeText(this,"Stok "+ing.name+" berhasil diperbarui",Toast.LENGTH_LONG).show()
            // Close the update flow cleanly and return to the F&B screen.
            // Do not open another BAHAN & STOK dialog on top of the current popup.
            tab="F&B"
            render()
        }.setNegativeButton("BATAL",null).show()
    }
    private fun fnbRecipeSettings(){
        if(role!="Owner")return
        title("Resep Produk F&B","Atur jumlah sachet bahan untuk satu porsi.")
        products().forEach{p->val r=fnbRecipe(p.name);val desc=if(r.isEmpty())"Resep belum dibuat"else r.entries.joinToString(" + "){it.key+" x"+it.value+" sachet"}
            val c=card();c.addView(label(p.name,15f,white,true));c.addView(label("Rp"+rupiah(p.price)+" • "+desc,12f,muted));c.addView(btn("ATUR RESEP",blue){editFnbRecipe(p.name)});content.addView(c)}
        content.addView(btn("KEMBALI",panel){fnbIngredientSettings()})
    }
    private fun editFnbRecipe(product:String){
        val ingredients=fnbIngredients();if(ingredients.isEmpty()){Toast.makeText(this,"Tambahkan bahan dahulu",Toast.LENGTH_LONG).show();fnbIngredientSettings();return}
        val old=fnbRecipe(product);val fields=ingredients.map{it to field(it.name+" sachet per porsi",old[it.name]?.toString()?: "0",true)}
        val box=dialogColumn();box.addView(label("Isi 0 bila tidak dipakai. Minuman campur dapat memakai dua bahan.",12f,muted))
        fields.forEach{(ing,input)->box.addView(label(ing.name+" • stok "+ing.stock+" sachet",13f,white,true));box.addView(input)}
        AlertDialog.Builder(this).setTitle("Resep "+product).setView(ScrollView(this).apply{addView(box)}).setPositiveButton("SIMPAN"){_,_->
            val recipe=linkedMapOf<String,Int>()
            fields.forEach{(ing,input)->val v=input.text.toString().toIntOrNull()?:-1;if(v<0){Toast.makeText(this,"Isi angka 0 atau lebih",Toast.LENGTH_LONG).show();return@setPositiveButton};if(v>0)recipe[ing.name]=v}
            if(recipe.isEmpty()){Toast.makeText(this,"Resep minimal satu bahan",Toast.LENGTH_LONG).show();return@setPositiveButton}
            saveFnbRecipe(product,recipe);fnbRecipeSettings()
        }.setNegativeButton("BATAL",null).show()
    }
    private fun fnbStockCountPage(){
        title("Update Stok Bahan F&B","Hitung stok fisik dalam sachet.")
        val rows=fnbIngredients();if(rows.isEmpty()){content.addView(label("Belum ada bahan. Minta Owner menambahkannya.",13f,muted));return}
        val fields=rows.map{it to field("Stok fisik sachet",it.stock.toString(),true)}
        fields.forEach{(ing,input)->val c=card();c.addView(label(ing.name,15f,white,true));c.addView(label("Sistem: "+ing.stock+" sachet",12f,muted));c.addView(input);content.addView(c)}
        val reason=field("Catatan update stok wajib diisi");content.addView(reason)
        content.addView(btn("SIMPAN STOK FISIK",green){
            val values=fields.map{it.second.text.toString().toIntOrNull()}
            if(values.any{it==null||it<0}||reason.text.toString().isBlank()){Toast.makeText(this,"Isi semua stok dan catatan dengan benar",Toast.LENGTH_LONG).show();return@btn}
            val updated=fnbIngredients().toMutableList()
            fields.forEachIndexed{i,pair->val idx=updated.indexOfFirst{it.name==pair.first.name};if(idx>=0){val old=updated[idx];val v=values[i]!!;if(v!=old.stock)stockAuditAdd(user,old.name,old.stock,v,old.cost,reason.text.toString());updated[idx]=old.copy(stock=v)}}
            saveFnbIngredients(updated);prefs.edit().putString("last_stock_update_employee",user).putLong("last_stock_update_at",System.currentTimeMillis()).apply();tab="F&B";render()
        })
    }
'''
if "private fun fnbIngredients()" not in s:
    marker="    private fun foodPage(){"
    if marker not in s:raise SystemExit("foodPage anchor missing")
    s=s.replace(marker,helpers+"\n"+marker,1)
stock_label='label("Stok tersedia: '+chr(36)+'{p.stock}",13f,if(p.stock<=5)red else green,true)'
s=s.replace(stock_label,'label(if(fnbRecipe(p.name).isEmpty())"RESEP BELUM DIATUR" else "Stok tersedia: "+fnbAvailableCount(p.name)+" porsi",13f,if(fnbAvailableCount(p.name)<=5)red else green,true)',1)
s=s.replace('        content.addView(btn("UPDATE STOK F&B",blue){employeeStockUpdatePage()})',
'''        content.addView(btn("UPDATE STOK BAHAN (SACHET)",blue){fnbStockCountPage()})
        if(role=="Owner"){content.addView(btn("KELOLA BAHAN & STOK",purple){fnbIngredientSettings()});content.addView(btn("ATUR RESEP PRODUK",purple){fnbRecipeSettings()})}''',1)
pattern=r'        for\(item in items\)\{val i=ps.indexOfFirst\{it.name==item.product\};if\(i<0\|\|ps\[i\].stock<item.qty\)\{Toast.makeText\(this,"Stok \$\{item.product\} tidak cukup\. Periksa kembali\.",Toast.LENGTH_LONG\)\.show\(\);return\}\}'
s,n=re.subn(pattern,'        if(!canConsumeFnbCart(items)){Toast.makeText(this,"Resep belum diatur atau stok bahan tidak cukup untuk seluruh keranjang.",Toast.LENGTH_LONG).show();return}',s,count=1)
if n!=1:raise SystemExit("Cart validation pattern missing")
old='''                val pi=ps.indexOfFirst{it.name==item.product}
                ps[pi]=ps[pi].copy(stock=ps[pi].stock-item.qty)'''
if old not in s:raise SystemExit("Cart deduction anchor missing")
s=s.replace(old,'',1)
s=s.replace('            val rows=fnbSales()\n            val added=items.mapIndexed{index,item->',
'''            if(!consumeFnbCart(items)){Toast.makeText(this,"Stok bahan tidak cukup untuk seluruh keranjang",Toast.LENGTH_LONG).show();return@setPositiveButton}
            val rows=fnbSales()
            val added=items.mapIndexed{index,item->''',1)
s=s.replace('            saveProducts(ps);rows.addAll(added);saveFnbSales(rows)','            rows.addAll(added);saveFnbSales(rows)',1)
pattern=r'    private fun sellProduct\(i:Int,tv:String\?\)\{.*?\n    \}\n    private fun editFnbSale'
replacement=r'''    private fun sellProduct(i:Int,tv:String?){
        val ps=products();if(i !in ps.indices)return
        val p=ps[i];if(fnbRecipe(p.name).isEmpty()){Toast.makeText(this,"Atur resep produk dahulu",Toast.LENGTH_LONG).show();return}
        val available=fnbAvailableCount(p.name);if(available<=0){Toast.makeText(this,"Stok bahan tidak cukup",Toast.LENGTH_SHORT).show();return}
        val qty=field("Jumlah porsi","1",true);val box=dialogColumn();box.addView(qty)
        AlertDialog.Builder(this).setTitle("Penjualan "+p.name).setMessage("Stok tersedia: "+available+" porsi").setView(box).setPositiveButton("Simpan Transaksi"){_,_->
            val q=qty.text.toString().toIntOrNull()?:0
            if(q>0&&canConsumeRecipe(p.name,q)&&adjustRecipeStock(p.name,q)){
                val shift=prefs.getLong("shift_started_at",0L);val sale=FnbSale(System.currentTimeMillis(),p.name,q,p.price,user,tv?:"Kasir",shift)
                val rows=fnbSales();rows.add(sale);saveFnbSales(rows);updateShiftCounters(p.name,q,q*p.price);render()
            }else Toast.makeText(this,"Jumlah melebihi stok bahan",Toast.LENGTH_SHORT).show()
        }.setNegativeButton("Batal",null).show()
    }
    private fun editFnbSale'''
s,n=re.subn(pattern,replacement,s,count=1,flags=re.S)
if n!=1:raise SystemExit("sellProduct function anchor missing")
old='''            val ps=products();val pi=ps.indexOfFirst{it.name==old.product}
            if(newQty<0||pi<0){Toast.makeText(this,"Data transaksi tidak valid",Toast.LENGTH_SHORT).show();return@setPositiveButton}
            val delta=newQty-old.qty
            if(delta>ps[pi].stock){Toast.makeText(this,"Stok tidak cukup untuk perubahan ini",Toast.LENGTH_SHORT).show();return@setPositiveButton}
            ps[pi]=ps[pi].copy(stock=ps[pi].stock-delta);saveProducts(ps)'''
new='''            if(newQty<0||fnbRecipe(old.product).isEmpty()){Toast.makeText(this,"Data transaksi tidak valid atau resep belum ada",Toast.LENGTH_SHORT).show();return@setPositiveButton}
            val delta=newQty-old.qty
            if(delta>0&&!canConsumeRecipe(old.product,delta)){Toast.makeText(this,"Stok bahan tidak cukup",Toast.LENGTH_SHORT).show();return@setPositiveButton}
            if(!adjustRecipeStock(old.product,delta)){Toast.makeText(this,"Gagal menyesuaikan stok bahan",Toast.LENGTH_LONG).show();return@setPositiveButton}'''
if old not in s:raise SystemExit("edit stock block missing")
s=s.replace(old,new,1)
old='''            val ps=products();val pi=ps.indexOfFirst{it.name==sale.product}
            if(pi>=0){ps[pi]=ps[pi].copy(stock=ps[pi].stock+sale.qty);saveProducts(ps)}'''
new='''            if(!adjustRecipeStock(sale.product,-sale.qty)){Toast.makeText(this,"Gagal mengembalikan stok bahan",Toast.LENGTH_LONG).show();return@setPositiveButton}'''
if old not in s:raise SystemExit("cancel stock block missing")
s=s.replace(old,new,1)
pattern=r'    private fun employeeStockUpdatePage\(\)\{.*?\n    \}\n'
s,n=re.subn(pattern,'    private fun employeeStockUpdatePage(){ fnbStockCountPage() }\n',s,count=1,flags=re.S)
if n!=1:raise SystemExit("employeeStockUpdatePage missing")
s=s.replace('products().forEach{p->content.addView(label(p.name+" • "+p.stock+" pcs",13f,if(p.stock<=5)red else muted))}','fnbIngredients().forEach{p->content.addView(label(p.name+" • "+p.stock+" sachet",13f,if(p.stock<=5)red else muted))}')
s=s.replace('products().forEach{appendLine(it.name+": "+it.stock+" pcs")}','fnbIngredients().forEach{appendLine(it.name+": "+it.stock+" sachet")}')
s=s.replace('rows.sumOf{it.qty}+" pcs • Rp"','rows.sumOf{it.qty}+" porsi • Rp"')
s=s.replace('items.sumOf{it.qty}+" pcs • Rp"','items.sumOf{it.qty}+" porsi • Rp"')
p.write_text(s,encoding="utf-8")
print("FNB recipe stock patch applied")
