#!/usr/bin/env python3
from pathlib import Path
import sys
p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")
if "private data class StaffAccount" not in s:
    anchor="    private fun hash(s:String)="
    if anchor not in s: raise SystemExit("hash helper anchor missing")
    s=s.replace(anchor,"    private data class StaffAccount(val name:String,val pinHash:String,val active:Boolean)\n"+anchor,1)
if "private fun employeeAccounts()" not in s:
    anchor="    private fun ensureDefaults() {"
    helpers=r'''
    private fun employeeAccounts():MutableList<StaffAccount>{
        val raw=prefs.getString("employee_accounts","") ?: ""
        if(raw.isBlank()){
            val legacyHash=prefs.getString("staff_pin_hash","") ?: ""
            if(legacyHash.isNotBlank()){
                val legacyName=(prefs.getString("staff_name","Karyawan") ?: "Karyawan").trim().ifBlank{"Karyawan"}
                val migrated=StaffAccount(legacyName.replace("|","/"),legacyHash,true)
                prefs.edit().putString("employee_accounts",listOf(migrated.name,migrated.pinHash,"1").joinToString("|")).apply()
                return mutableListOf(migrated)
            }
            return mutableListOf()
        }
        return raw.lines().filter{it.isNotBlank()}.mapNotNull{line->
            val a=line.split("|")
            if(a.size>=3) StaffAccount(a[0],a[1],a[2]=="1") else null
        }.toMutableList()
    }
    private fun saveEmployeeAccounts(rows:List<StaffAccount>){
        prefs.edit().putString("employee_accounts",rows.joinToString("\n"){listOf(it.name.replace("|","/"),it.pinHash,if(it.active)"1" else "0").joinToString("|")}).apply()
    }
    private fun employeeAccountsPage(){
        if(role!="Owner"){Toast.makeText(this,"Hanya Owner yang boleh mengelola akun",Toast.LENGTH_LONG).show();return}
        title("Kelola Akun Karyawan","Hanya Owner yang dapat membuat, mengganti PIN, atau menonaktifkan akun.")
        val rows=employeeAccounts()
        if(rows.isEmpty())content.addView(label("Belum ada akun karyawan. Tekan Tambah Karyawan.",13f,muted))
        rows.forEach{account->
            val c=card()
            c.addView(label(account.name,16f,white,true))
            c.addView(label(if(account.active)"AKUN AKTIF" else "AKUN NONAKTIF",11f,if(account.active)green else red,true))
            val actions=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
            actions.addView(btn("Edit Nama / PIN",blue){editEmployeeAccount(account)})
            actions.addView(btn(if(account.active)"Nonaktifkan" else "Aktifkan",if(account.active)red else green){
                val current=employeeAccounts()
                val index=current.indexOfFirst{it.name.equals(account.name,true)}
                if(index>=0){current[index]=current[index].copy(active=!current[index].active);saveEmployeeAccounts(current);employeeAccountsPage()}
            })
            c.addView(actions);content.addView(c);gap(content,7)
        }
        content.addView(btn("+ TAMBAH KARYAWAN",green){editEmployeeAccount(null)})
    }
    private fun editEmployeeAccount(old:StaffAccount?){
        if(role!="Owner")return
        val name=field("Nama karyawan",old?.name?:"")
        val pin=field(if(old==null)"PIN karyawan baru (minimal 4 angka)" else "PIN baru (kosongkan jika tidak diganti)","",true)
        val box=dialogColumn()
        box.addView(name);gap(box,8);box.addView(pin)
        AlertDialog.Builder(this).setTitle(if(old==null)"Tambah Akun Karyawan" else "Edit Akun Karyawan")
            .setView(box).setPositiveButton("SIMPAN"){_,_->
                val n=name.text.toString().trim()
                val p=pin.text.toString()
                val rows=employeeAccounts()
                if(n.isBlank()||n.contains("|")){Toast.makeText(this,"Nama karyawan wajib diisi",Toast.LENGTH_LONG).show();return@setPositiveButton}
                if(old==null && p.length<4){Toast.makeText(this,"PIN minimal 4 angka",Toast.LENGTH_LONG).show();return@setPositiveButton}
                if(old==null && rows.any{it.name.equals(n,true)}){Toast.makeText(this,"Nama karyawan sudah digunakan",Toast.LENGTH_LONG).show();return@setPositiveButton}
                if(old!=null && rows.any{!it.name.equals(old.name,true)&&it.name.equals(n,true)}){Toast.makeText(this,"Nama karyawan sudah digunakan",Toast.LENGTH_LONG).show();return@setPositiveButton}
                if(old==null)rows.add(StaffAccount(n,hash(p),true))
                else{
                    val i=rows.indexOfFirst{it.name.equals(old.name,true)}
                    if(i>=0){
                        if(p.isNotBlank()&&p.length<4){Toast.makeText(this,"PIN minimal 4 angka",Toast.LENGTH_LONG).show();return@setPositiveButton}
                        rows[i]=old.copy(name=n,pinHash=if(p.isBlank())old.pinHash else hash(p))
                    }
                }
                saveEmployeeAccounts(rows)
                Toast.makeText(this,"Akun karyawan berhasil disimpan",Toast.LENGTH_SHORT).show()
                employeeAccountsPage()
            }.setNegativeButton("Batal",null).show()
    }
'''
    s=s.replace(anchor,helpers+"\n"+anchor,1)
old='''            if(hash(pin.text.toString())==prefs.getString("staff_pin_hash","")){
                role="Karyawan";user=enteredName
                prefs.edit().putString("last_employee_name",enteredName).putString("active_shift_employee",enteredName).putLong("active_shift_started_at",System.currentTimeMillis()).apply()
                tab="Beranda";render()
            }else Toast.makeText(this,"PIN Karyawan salah",Toast.LENGTH_SHORT).show()'''
new='''            val account=employeeAccounts().firstOrNull{it.active && it.name.equals(enteredName,true) && it.pinHash==hash(pin.text.toString())}
            if(account!=null){
                role="Karyawan";user=account.name
                prefs.edit().putString("last_employee_name",account.name).putString("active_shift_employee",account.name).putLong("active_shift_started_at",System.currentTimeMillis()).apply()
                tab="Beranda";render()
            }else Toast.makeText(this,"Nama karyawan atau PIN salah, atau akun nonaktif",Toast.LENGTH_LONG).show()'''
if old in s:s=s.replace(old,new,1)
elif 'val account=employeeAccounts().firstOrNull' not in s: raise SystemExit("Employee login block not found")
s=s.replace('''val sections=listOf("Keamanan & Password","Kelola Produk F&B"''','''val sections=listOf("Keamanan & Password","Kelola Akun Karyawan","Kelola Produk F&B"''',1)
s=s.replace('''"Keamanan & Password"->passwordSettings();"Kelola Produk F&B"->productEditor();''','''"Keamanan & Password"->passwordSettings();"Kelola Akun Karyawan"->employeeAccountsPage();"Kelola Produk F&B"->productEditor();''',1)
start=s.find("    private fun passwordSettings(){")
if start<0: raise SystemExit("passwordSettings function missing")
end=s.find("    private fun rentalSettings(){",start)
if end<0: raise SystemExit("rentalSettings boundary missing")
password=r'''
    private fun passwordSettings(){
        if(role!="Owner")return
        val owner=field("PIN Owner baru (minimal 4 angka)","",true)
        val box=dialogColumn()
        box.addView(label("PIN Owner digunakan untuk masuk sebagai Owner. PIN karyawan diatur terpisah melalui menu Kelola Akun Karyawan.",12f,muted))
        gap(box,8);box.addView(owner)
        AlertDialog.Builder(this).setTitle("Keamanan Owner").setView(box)
            .setPositiveButton("Simpan"){_,_->
                if(owner.text.isNotBlank()){
                    if(owner.text.length<4)Toast.makeText(this,"PIN minimal 4 angka",Toast.LENGTH_LONG).show()
                    else{prefs.edit().putString("owner_pin_hash",hash(owner.text.toString())).apply();Toast.makeText(this,"PIN Owner diperbarui",Toast.LENGTH_SHORT).show()}
                }
            }.setNegativeButton("Batal",null).show()
    }
'''
s=s[:start]+password+s[end:]
if "private fun employeeStockUpdatePage()" not in s:
    anchor="    private fun foodPage(){"
    if anchor not in s: raise SystemExit("foodPage insertion point missing")
    helper=r'''
    private fun employeeStockUpdatePage(){
        if(role!="Owner" && role!="Karyawan"){Toast.makeText(this,"Silakan login dahulu",Toast.LENGTH_LONG).show();return}
        title("Update Stok F&B","Masukkan jumlah stok fisik terbaru. Setiap perubahan dicatat untuk Owner.")
        val current=products()
        if(current.isEmpty()){content.addView(label("Belum ada produk F&B.",13f,muted));return}
        val inputs=current.map{product->product to field("Jumlah fisik \${product.name}",product.stock.toString(),true)}
        inputs.forEach{(product,input)->
            val c=card()
            c.addView(label(product.name,15f,white,true))
            c.addView(label("Stok saat ini: \${product.stock} pcs",12f,muted))
            c.addView(input)
            content.addView(c);gap(content,6)
        }
        val reason=field("Catatan update stok (wajib diisi)")
        content.addView(reason)
        content.addView(btn("SIMPAN UPDATE STOK",green){
            val values=inputs.map{it.second.text.toString().toIntOrNull()}
            if(values.any{it==null||it<0}){Toast.makeText(this,"Isi semua stok dengan angka 0 atau lebih",Toast.LENGTH_LONG).show();return@btn}
            if(reason.text.toString().trim().isBlank()){reason.error="Catatan wajib diisi";return@btn}
            val latest=products()
            val updated=latest.toMutableList()
            val now=System.currentTimeMillis()
            inputs.forEachIndexed{i,pair->
                val product=latest.firstOrNull{it.name==pair.first.name}?:return@forEachIndexed
                val actual=values[i]!!
                if(actual!=product.stock)stockAuditAdd(user,product.name,product.stock,actual,product.cost,reason.text.toString().trim())
                val idx=updated.indexOfFirst{it.name==product.name}
                if(idx>=0)updated[idx]=product.copy(stock=actual)
            }
            saveProducts(updated)
            prefs.edit().putString("last_stock_update_employee",user).putLong("last_stock_update_at",now).apply()
            Toast.makeText(this,"Stok berhasil diperbarui. Riwayat tersimpan.",Toast.LENGTH_LONG).show()
            foodPage()
        })
    }
'''
    s=s.replace(anchor,helper+"\n"+anchor,1)
old='''        if(role=="Owner")content.addView(btn("+ Tambah / Edit Produk",purple){productEditor()})'''
new='''        content.addView(btn("UPDATE STOK F&B",blue){employeeStockUpdatePage()})
        if(role=="Owner"){
            content.addView(btn("RIWAYAT UPDATE STOK",purple){stockAuditPage()})
            content.addView(btn("+ Tambah / Edit Produk",purple){productEditor()})
        }'''
if old in s:s=s.replace(old,new,1)
elif "employeeStockUpdatePage()" not in s[s.find("private fun foodPage()"):s.find("private fun addToFnbCart")]: raise SystemExit("foodPage button anchor missing")
p.write_text(s,encoding="utf-8")
print("Owner-managed individual employee PIN accounts and employee F&B stock update audit installed")
