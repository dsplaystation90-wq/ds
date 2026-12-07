from pathlib import Path
import re
import sys

root = Path(sys.argv[1])
remote = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = remote.read_text(encoding="utf-8")

# Store only two independent price types: fixed hourly rental and per-minute LOS.
pattern = r'    private data class PsUnit\(.*?\n    private fun tvUnitAssignments\(\):'
replacement = '''    private data class PsUnit(val id:String,val name:String,val hourlyRate:Int,val losRate:Int)
    private fun psUnits():MutableList<PsUnit> = (prefs.getString("ps_units","") ?: "").lines().filter{it.isNotBlank()}.mapNotNull{line->
        val a=line.split("|")
        if(a.size>=3){
            val legacyRate=a[2].toIntOrNull()?:0
            val hourly=if(a.size>=5) a[3].toIntOrNull()?:legacyRate*60 else if(a.size==4) a[2].toIntOrNull()?:legacyRate*60 else legacyRate*60
            val los=if(a.size>=5) a[4].toIntOrNull()?:legacyRate else if(a.size==4) a[3].toIntOrNull()?:legacyRate else legacyRate
            PsUnit(a[0],a[1],hourly,los)
        } else null
    }.toMutableList()
    private fun savePsUnits(rows:List<PsUnit>){
        prefs.edit().putString("ps_units",rows.joinToString("\\n"){listOf(it.id,it.name.replace("|","/"),it.hourlyRate,it.losRate).joinToString("|")}).apply()
    }
    private fun tvUnitAssignments():
'''
s, count = re.subn(pattern, lambda _m: replacement, s, count=1, flags=re.S)
if count != 1:
    raise SystemExit("Could not migrate PS unit prices")

# The settings page has two distinct price columns and no per-minute hourly tariff.
pattern = r'    private fun psUnitSettings\(\)\{.*?\n    \}\n    private fun editPsUnit\(old:PsUnit\?\)\{.*?\n    \}\n'
replacement = '''    private fun psUnitSettings(){
        val box=dialogColumn()
        box.addView(label("EDIT PAKET LOS — tarif per menit",14f,cyan,true))
        box.addView(label("Atur harga LOS untuk PS3, PS4, dan PS5 di sini. Harga yang disimpan langsung dipakai pada pilihan Paket LOS di menu TV.",12f,muted))
        psUnits().forEach{unit->
            val row=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL;gravity=Gravity.CENTER_VERTICAL}
            row.addView(label(unit.name+" • Rp"+rupiah(unit.losRate)+"/menit",13f,white,true),LinearLayout.LayoutParams(0,-2,1f))
            row.addView(btn("Edit LOS",blue){editLosRate(unit)})
            box.addView(row);gap(box,5)
        }
        if(psUnits().isEmpty()) box.addView(label("Belum ada unit PS3/PS4/PS5. Tambahkan unit terlebih dahulu pada Pengaturan Unit PS.",12f,yellow,true))
        AlertDialog.Builder(this).setTitle("Edit Paket LOS").setView(ScrollView(this).apply{addView(box)}).setPositiveButton("Selesai",null).show()
    }
    private fun editLosRate(old:PsUnit){
        val los=field("Harga Paket LOS "+old.name+" per MENIT (Rp)",old.losRate.toString(),true)
        val box=dialogColumn()
        box.addView(label("Harga ini akan langsung tersinkron dengan pilihan Paket LOS pada menu TV.",12f,muted))
        box.addView(los)
        AlertDialog.Builder(this).setTitle("Edit Paket LOS — "+old.name).setView(box).setPositiveButton("Simpan"){_,_->
            val price=los.text.toString().toIntOrNull()?:0
            if(price<=0){Toast.makeText(this,"Harga LOS harus lebih dari nol",Toast.LENGTH_LONG).show();return@setPositiveButton}
            val rows=psUnits()
            val idx=rows.indexOfFirst{it.id==old.id}
            if(idx>=0) rows[idx]=old.copy(losRate=price)
            savePsUnits(rows)
            psUnitSettings()
        }.setNegativeButton("Batal",null).show()
    }
'''
s, count = re.subn(pattern, lambda _m: replacement, s, count=1, flags=re.S)
if count != 1:
    raise SystemExit("Could not replace package settings UI")

# Use the LOS price only as the legacy fallback; hourly sessions always pass a fixed package price.
s = s.replace('val rate=unit?.rate ?: prefs.getInt("rental_minute",500)',
              'val rate=unit?.losRate ?: prefs.getInt("rental_minute",500)',1)
s = s.replace('text=unit.name+" • Rp"+rupiah(unit.rate)+"/menit"',
              'text=unit.name+" • Rp"+rupiah(unit.hourlyRate)+"/jam • LOS Rp"+rupiah(unit.losRate)+"/menit"',1)
# Convert remaining legacy per-minute PsUnit references to LOS pricing.
s = s.replace("unit.rate", "unit.losRate").replace("it.rate", "it.losRate")
# The assignment editor presents both independent price types explicitly.
s = s.replace('text=unit.name+" • Rp"+rupiah(unit.losRate)+"/menit"',
              'text=unit.name+" • Rp"+rupiah(unit.hourlyRate)+"/jam • LOS Rp"+rupiah(unit.losRate)+"/menit"')
# Replace remaining receipt aggregation sumOf expressions with explicit integer folds.
s = s.replace('receiptPsRowsForTv(tv).sumOf{it[5].toIntOrNull()?:0}',
              'receiptPsRowsForTv(tv).fold(0){total,row->total+(row.getOrNull(5)?.toIntOrNull()?:0)}')
s = s.replace('receiptFnbRows(tv).sumOf{it.qty*it.unitPrice}',
              'receiptFnbRows(tv).fold(0){total,row->total+row.qty*row.unitPrice}')
s = s.replace('assignedUnits(idx).sumOf{unit->',
              'assignedUnits(idx).fold(0){total,unit->')
s = s.replace('if(began>0L) (((System.currentTimeMillis()-began)/60000L).toInt().coerceAtLeast(1))*unit.losRate else 0',
              'total + if(began>0L) (((System.currentTimeMillis()-began)/60000L).toInt().coerceAtLeast(1))*unit.losRate else 0')
# Avoid overloaded sumOf inference in employee report totals.
s = s.replace('it.value.sumOf{row->row.amount}', 'it.value.fold(0){total,row->total+row.amount}')
s = s.replace('it.value.sumOf{row->row.qty*row.unitPrice}', 'it.value.fold(0){total,row->total+row.qty*row.unitPrice}')
# Store the package type in receipt rows so hourly receipts never display a per-minute rate.
s = s.replace('receiptRows.add(listOf(now.toString(),tv.replace("|","/"),(unit?.name?:"PS umum").replace("|","/"),minutes.toString(),rate.toString(),amount.toString()).joinToString("|"))',
              'receiptRows.add(listOf(now.toString(),tv.replace("|","/"),((unit?.name?:"PS umum")+if(packageLabel.isBlank()) "" else " - "+packageLabel).replace("|","/"),minutes.toString(),rate.toString(),amount.toString()).joinToString("|"))')
s = s.replace('psRows.forEach{r->appendLine(r[2]+" • "+r[3]+" menit");appendLine(r[3]+" x Rp"+rupiah(r[4].toIntOrNull()?:0)+" = Rp"+rupiah(r[5].toIntOrNull()?:0))}',
'''psRows.forEach{r->
                val minutes=r[3].toIntOrNull()?:0
                val price=r[4].toIntOrNull()?:0
                val amount=r[5].toIntOrNull()?:0
                if(r[2].contains("Paket Per Jam")){
                    appendLine(r[2]);appendLine("Durasi: "+((minutes+59)/60)+" jam")
                    appendLine("Harga paket per jam: Rp"+rupiah(price));appendLine("Subtotal: Rp"+rupiah(amount))
                }else{
                    appendLine(r[2]+" • "+minutes+" menit")
                    appendLine(minutes.toString()+" menit x Rp"+rupiah(price)+"/menit = Rp"+rupiah(amount))
                }
            }''')
# Hourly receipts record the hourly package price, while LOS receipts record per-minute price.
s = s.replace('val rate=unit?.losRate ?: prefs.getInt("rental_minute",500)',
              'val rate=if(packageLabel=="Paket Per Jam") unit?.hourlyRate ?: 0 else unit?.losRate ?: prefs.getInt("rental_minute",500)')

# Replace the complete TV control dialog so both package selectors are above the message field.
start = s.find('    private fun tvControl(i:Int){')
end = s.find('    private fun foodPage(){', start)
if start < 0 or end < 0:
    raise SystemExit("Could not locate TV control dialog")
tv_function = '''    private fun tvControl(i:Int){
        val host=ips().getOrElse(i){""}
        val port=ports().getOrElse(i){"8765"}
        val box=dialogColumn()
        val assigned=assignedUnits(i)
        val availableUnits=if(assigned.isNotEmpty()) assigned else psUnits()
        val hourlySpinner=Spinner(this)
        val losSpinner=Spinner(this)
        fun fillPackageSpinner(spinner:Spinner, rows:List<PsUnit>, isLos:Boolean){
            val labels=if(isLos)rows.map{it.name+" • Rp"+rupiah(it.losRate)+"/menit"}
                else rows.map{it.name+" • Rp"+rupiah(it.hourlyRate)+"/jam"}
            spinner.adapter=object: ArrayAdapter<String>(this,android.R.layout.simple_spinner_item,labels){
                override fun getView(position:Int,convertView:android.view.View?,parent:android.view.ViewGroup):android.view.View{
                    val item=super.getView(position,convertView,parent) as TextView
                    item.setTextColor(0xFFFFFFFF.toInt())
                    item.textSize=15f
                    item.setPadding(dp(12),dp(10),dp(12),dp(10))
                    item.setBackgroundColor(0xFF252B52.toInt())
                    return item
                }
                override fun getDropDownView(position:Int,convertView:android.view.View?,parent:android.view.ViewGroup?):android.view.View{
                    val item=super.getDropDownView(position,convertView,parent) as TextView
                    item.setTextColor(0xFFFFFFFF.toInt())
                    item.textSize=15f
                    item.setPadding(dp(14),dp(13),dp(14),dp(13))
                    item.setBackgroundColor(0xFF252B52.toInt())
                    return item
                }
            }
            spinner.setBackgroundTintList(android.content.res.ColorStateList.valueOf(0xFFB8C7FF.toInt()))
            spinner.isEnabled=rows.isNotEmpty()
        }
        fillPackageSpinner(hourlySpinner,availableUnits,false)
        fillPackageSpinner(losSpinner,availableUnits,true)

        if(assigned.isEmpty() && availableUnits.isNotEmpty()) box.addView(label("Belum ada unit yang ditetapkan khusus untuk TV ini. Daftar berikut menampilkan semua paket PS yang sudah dibuat.",11f,yellow,true))
        box.addView(label("PILIH PAKET PER JAM",14f,cyan,true))
        box.addView(hourlySpinner)
        box.addView(label("Durasi paket per jam",12f,muted))
        val hours=field("Jumlah JAM","1",true)
        val minutePart=field("Tambahan MENIT","0",true)
        val presets=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL}
        listOf(listOf(1,2,3),listOf(4,5)).forEach{group->
            val presetRow=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
            group.forEach{hour->
                presetRow.addView(btn("$hour Jam",if(hour==1)blue else purple){hours.setText(hour.toString());minutePart.setText("0")},
                    LinearLayout.LayoutParams(0,-2,1f).apply{setMargins(dp(3),dp(3),dp(3),dp(3))})
            }
            presets.addView(presetRow,LinearLayout.LayoutParams(-1,-2))
        }
        box.addView(presets);box.addView(hours);box.addView(minutePart)
        box.addView(label("Durasi lebih dari satu jam dibulatkan ke atas untuk harga paket per jam.",11f,muted))
        box.addView(label("PILIH PAKET LOS (HITUNG PER MENIT)",14f,cyan,true))
        box.addView(losSpinner)
        box.addView(label("Paket LOS tidak memerlukan pengisian jam/menit. Tekan Mulai LOS, lalu Akhiri LOS saat pelanggan selesai.",11f,muted))
        val msg=field("Ketik pesan yang ingin ditampilkan di TV")
        box.addView(label("PESAN UNTUK TV INI",14f,cyan,true))
        box.addView(msg)
        fun send(path:String){
            if(host.isBlank()){Toast.makeText(this,"Isi IP TV dahulu",Toast.LENGTH_SHORT).show();return}
            thread{
                var error:String?=null
                try{
                    val c=(URL("http://$host:$port$path").openConnection() as HttpURLConnection).apply{connectTimeout=4000;readTimeout=4000}
                    val code=c.responseCode
                    if(code !in 200..299)error="TV membalas HTTP $code"
                    c.disconnect()
                }catch(e:Exception){error=e.localizedMessage?:"Periksa IP dan koneksi TV"}
                if(error!=null)runOnUiThread{Toast.makeText(this,"Gagal mengirim ke TV: $error",Toast.LENGTH_LONG).show()}
            }
        }
        box.addView(btn("▶ MULAI PAKET PER JAM",green){
            val unit=availableUnits.getOrNull(hourlySpinner.selectedItemPosition)
            val duration=(hours.text.toString().toIntOrNull()?:0)*60+(minutePart.text.toString().toIntOrNull()?:0)
            if(unit==null||duration<=0)Toast.makeText(this,"Pilih paket per jam dan isi durasi yang benar",Toast.LENGTH_LONG).show()
            else{
                val billedHours=((duration+59)/60).coerceAtLeast(1)
                val price=unit.hourlyRate*billedHours
                val tvName=names().getOrElse(i){"TV"}
                prefs.edit().putLong("bill_started_"+tvName,System.currentTimeMillis()).apply()
                recordPsSession(tvName,duration,unit,price,"Paket Per Jam")
                send("/start?minutes=$duration&ps="+URLEncoder.encode(unit.name,"UTF-8"))
                render()
            }
        })
        box.addView(btn("▶ MULAI PAKET LOS",purple){
            val unit=availableUnits.getOrNull(losSpinner.selectedItemPosition)
            if(unit==null)Toast.makeText(this,"Pilih paket LOS dahulu",Toast.LENGTH_SHORT).show()
            else{
                val key="los_started_"+i+"_"+unit.id
                if(prefs.getLong(key,0L)>0L)Toast.makeText(this,"Paket LOS unit ini sudah berjalan",Toast.LENGTH_SHORT).show()
                else{
                    val tvName=names().getOrElse(i){"TV"}
                    if(prefs.getLong("bill_started_"+tvName,0L)<=0L) prefs.edit().putLong("bill_started_"+tvName,System.currentTimeMillis()).apply()
                    prefs.edit().putLong(key,System.currentTimeMillis()).apply()
                    send("/loss?ps="+URLEncoder.encode(unit.name,"UTF-8"))
                    Toast.makeText(this,"LOS dimulai: "+unit.name,Toast.LENGTH_SHORT).show()
                }
            }
        })
        box.addView(btn("■ AKHIRI PAKET LOS",red){
            val unit=availableUnits.getOrNull(losSpinner.selectedItemPosition)
            if(unit==null)Toast.makeText(this,"Pilih paket LOS dahulu",Toast.LENGTH_SHORT).show()
            else{
                val key="los_started_"+i+"_"+unit.id
                val began=prefs.getLong(key,0L)
                if(began<=0L)Toast.makeText(this,"Paket LOS belum dimulai",Toast.LENGTH_SHORT).show()
                else{
                    val elapsed=((System.currentTimeMillis()-began)/60000L).toInt().coerceAtLeast(1)
                    val tvName=names().getOrElse(i){"TV"}
                    val price=elapsed*unit.losRate
                    recordPsSession(tvName,elapsed,unit,price,"Paket LOS")
                    prefs.edit().remove(key).apply();send("/stop")
                    Toast.makeText(this,"LOS "+elapsed+" menit • Rp"+rupiah(price),Toast.LENGTH_LONG).show()
                }
            }
        })
        box.addView(btn("✎ Edit / Koreksi Timer",blue){
            val duration=(hours.text.toString().toIntOrNull()?:0)*60+(minutePart.text.toString().toIntOrNull()?:0)
            val unit=availableUnits.getOrNull(hourlySpinner.selectedItemPosition)
            if(duration<=0||unit==null)Toast.makeText(this,"Pilih unit PS dan masukkan durasi yang benar",Toast.LENGTH_SHORT).show()
            else if(payCorrectLatestPsSession(names().getOrElse(i){"TV"},duration,unit)){
                send("/edit?minutes=$duration")
                Toast.makeText(this,"Timer dan nilai tagihan PS berhasil dikoreksi.",Toast.LENGTH_LONG).show()
                render()
            }else Toast.makeText(this,"Tidak ditemukan transaksi rental aktif yang bisa dikoreksi. Mulai sesi baru jika belum ada transaksi.",Toast.LENGTH_LONG).show()
        })
        box.addView(btn("Pause",blue){send("/pause")})
        box.addView(btn("Lanjutkan",blue){send("/resume")})
        box.addView(btn("Tambah 30 menit",blue){send("/add?minutes=30")})
        box.addView(btn("Stop sesi",red){
            send("/stop")
            val tvName=names().getOrElse(i){"TV"}
            prefs.edit().remove("bill_started_"+tvName).remove("pay_active_bill_"+tvName).apply()
        })
        box.addView(btn("Tampilkan sisa waktu",panel){send("/showtime")})
        box.addView(btn("Sembunyikan sisa waktu",panel){send("/hidetime")})
        box.addView(btn("Kunci TV",red){send("/lock")})
        box.addView(btn("Buka kunci",green){send("/unlock")})
        box.addView(btn("Hapus pesan TV",panel){send("/clear")})
        box.addView(btn("Sleep / Layar Hitam",panel){send("/sleep")})
        box.addView(btn("Bangunkan TV",green){send("/wake")})
        box.addView(btn("Hapus gambar TV",panel){send("/clearimage")})
        box.addView(btn("Kirim gambar ke TV",purple){
            pendingImageTvIndex=i
            val pick=Intent(Intent.ACTION_OPEN_DOCUMENT).apply{addCategory(Intent.CATEGORY_OPENABLE);type="image/*";addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)}
            startActivityForResult(pick,581)
        })
        if(role=="Owner"){
            box.addView(btn("Pengaturan TV / Unit PS",purple){tvSettings(i)})
            box.addView(btn("Hapus TV",red){
                val a=names();val b=ips();val c=ports();val d=mins()
                a.removeAt(i);if(i<b.size)b.removeAt(i);if(i<c.size)c.removeAt(i);if(i<d.size)d.removeAt(i)
                saveTvs(a,b,c,d);render()
            })
        }
        if(availableUnits.isEmpty()){
            box.addView(label("BELUM ADA PAKET PS. Tambahkan paket dan tarif terlebih dahulu agar pilihan Per Jam dan LOS muncul.",12f,yellow,true))
            if(role=="Owner")box.addView(btn("+ TAMBAH PAKET PS SEKARANG",green){psUnitSettings()})
        }
        AlertDialog.Builder(this).setTitle(names().getOrElse(i){"TV"}).setView(ScrollView(this).apply{addView(box)}).setNegativeButton("Tutup",null).show()
    }

'''
s = s[:start] + tv_function + s[end:]

# Rename the Settings entry to make package configuration easy to find.
s = s.replace("Edit Paket LOS","Paket Per Jam & Paket LOS")
remote.write_text(s,encoding="utf-8")
print("DS BILING separate hourly and LOS package menus applied")
