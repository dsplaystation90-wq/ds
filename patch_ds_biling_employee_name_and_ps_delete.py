#!/usr/bin/env python3
from pathlib import Path
import sys

p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

# Employee login: require the employee to enter their own display name before PIN.
old='''        val pin=field("Masukkan PIN", "",true);pin.inputType=InputType.TYPE_CLASS_NUMBER or InputType.TYPE_NUMBER_VARIATION_PASSWORD
        box.addView(label("LOGIN OWNER / KARYAWAN",16f,white,true));gap(box);box.addView(pin)'''
new='''        val employeeName=field("Nama Karyawan (wajib diisi)")
        val pin=field("Masukkan PIN", "",true);pin.inputType=InputType.TYPE_CLASS_NUMBER or InputType.TYPE_NUMBER_VARIATION_PASSWORD
        box.addView(label("LOGIN OWNER / KARYAWAN",16f,white,true));gap(box)
        box.addView(label("Khusus Karyawan: isi nama sebelum memasukkan PIN.",12f,muted));box.addView(employeeName);gap(box);box.addView(pin)'''
if new not in s:
    if old not in s: raise SystemExit("Login form anchor not found; source unchanged")
    s=s.replace(old,new,1)

old_staff='''if(hash(pin.text.toString())==prefs.getString("staff_pin_hash","")){role="Karyawan";user=prefs.getString("staff_name","Karyawan")!!;tab="Beranda";render()}else Toast.makeText(this,"PIN Karyawan salah",Toast.LENGTH_SHORT).show()'''
new_staff='''val enteredName=employeeName.text.toString().trim()
            if(enteredName.isBlank()){employeeName.error="Nama karyawan wajib diisi";return@btn}
            if(hash(pin.text.toString())==prefs.getString("staff_pin_hash","")){
                role="Karyawan";user=enteredName
                prefs.edit().putString("last_employee_name",enteredName).putString("active_shift_employee",enteredName).putLong("active_shift_started_at",System.currentTimeMillis()).apply()
                tab="Beranda";render()
            }else Toast.makeText(this,"PIN Karyawan salah",Toast.LENGTH_SHORT).show()'''
if new_staff not in s:
    marker='if(hash(pin.text.toString())==prefs.getString("staff_pin_hash",""))'
    pos=s.find(marker)
    if pos < 0: raise SystemExit("Employee login marker not found; source unchanged")
    line_start=s.rfind("\n",0,pos)+1
    line_end=s.find("\n",pos)
    indent=s[line_start:pos]
    replacement='''val enteredName=employeeName.text.toString().trim()
            if(enteredName.isBlank()){employeeName.error="Nama karyawan wajib diisi";return@btn}
            if(hash(pin.text.toString())==prefs.getString("staff_pin_hash","")){
                role="Karyawan";user=enteredName
                prefs.edit().putString("last_employee_name",enteredName).putString("active_shift_employee",enteredName).putLong("active_shift_started_at",System.currentTimeMillis()).apply()
                tab="Beranda";render()
            }else Toast.makeText(this,"PIN Karyawan salah",Toast.LENGTH_SHORT).show()'''
    s=s[:line_start]+replacement+s[line_end:]

# Add an Owner-only, per-record PS correction screen. Delete exactly one stored line,
# identified by its complete raw record; leave all F&B and other PS records untouched.
helper=r'''
    private fun psTransactionDetailsPage(){
        if(role!="Owner"){Toast.makeText(this,"Menu ini khusus Owner",Toast.LENGTH_LONG).show();return}
        title("Rincian Transaksi PS","Hapus hanya transaksi PS yang salah. Data F&B tidak disentuh.")
        val raw=(prefs.getString("ps_sessions","")?: "").lines().filter{it.isNotBlank()}
        val rows=psSessions().sortedByDescending{it.timestamp}
        if(rows.isEmpty())content.addView(label("Belum ada transaksi PS.",13f,muted))
        rows.forEach{sale->
            val line=raw.firstOrNull{it.substringBefore("|").toLongOrNull()==sale.timestamp}
            val c=card()
            c.addView(label(sale.tv,15f,white,true))
            c.addView(label(sale.date+" • "+sale.time,12f,muted))
            c.addView(label("Unit PS tidak tercatat • "+sale.minutes+" menit",13f,cyan,true))
            c.addView(label("Karyawan: "+sale.employee,12f,muted))
            c.addView(label("Nominal: Rp"+rupiah(sale.amount),16f,green,true))
            c.addView(btn("HAPUS TRANSAKSI INI",red){
                if(line==null){Toast.makeText(this,"Data transaksi tidak ditemukan; tidak ada yang dihapus",Toast.LENGTH_LONG).show();return@btn}
                AlertDialog.Builder(this)
                    .setTitle("Konfirmasi hapus transaksi PS")
                    .setMessage("TV: "+sale.tv+"\nUnit: "+sale.psUnit+"\nTanggal: "+sale.date+" "+sale.time+"\nDurasi: "+sale.minutes+" menit\nNominal: Rp"+rupiah(sale.amount)+"\n\nHanya catatan PS ini yang akan dihapus. Data F&B tidak berubah.")
                    .setNegativeButton("Batal",null)
                    .setPositiveButton("Ya, hapus"){_,_->
                        if(role!="Owner"){Toast.makeText(this,"Hanya Owner yang boleh menghapus",Toast.LENGTH_LONG).show();return@setPositiveButton}
                        val current=(prefs.getString("ps_sessions","")?: "").lines()
                        val index=current.indexOf(line)
                        if(index<0){Toast.makeText(this,"Transaksi sudah berubah; muat ulang laporan",Toast.LENGTH_LONG).show();return@setPositiveButton}
                        val updated=current.toMutableList().also{it.removeAt(index)}.filter{it.isNotBlank()}
                        prefs.edit().putString("ps_sessions",updated.joinToString("\n")).apply()
                        Toast.makeText(this,"Satu transaksi PS dihapus. Total laporan dihitung ulang.",Toast.LENGTH_LONG).show()
                        // Bersihkan kartu lama lalu bangun ulang daftar dari data terbaru.
                        content.removeAllViews()
                        psTransactionDetailsPage()
                    }.show()
            })
            content.addView(c)
        }
        content.addView(btn("Kembali ke Laporan",panel){reportsPage()})
    }
'''
if "private fun psTransactionDetailsPage()" not in s:
    marker="    private fun reportsPage(){"
    if marker not in s: raise SystemExit("reportsPage insertion point missing; source unchanged")
    s=s.replace(marker,helper+"\n"+marker,1)

needle='''        content.addView(label("Transaksi PS: "+ps.size+" sesi • Transaksi F&B: "+food.size,12f,muted))'''
replacement=needle+'''
        if(role=="Owner")content.addView(btn("RINCIAN & HAPUS TRANSAKSI PS",red){psTransactionDetailsPage()})'''
if replacement not in s:
    if needle not in s: raise SystemExit("PS report summary anchor missing; source unchanged")
    s=s.replace(needle,replacement,1)

p.write_text(s,encoding="utf-8")
print("Employee name login and Owner-only PS transaction correction installed")
