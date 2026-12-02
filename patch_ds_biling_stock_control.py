#!/usr/bin/env python3
from pathlib import Path
import re,sys
p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")
def once(old,new,required=True):
    global s
    if old not in s:
        if required: raise SystemExit("Stock patch target missing: "+old[:90])
        return False
    s=s.replace(old,new,1); return True
once('row.addView(info);row.addView(btn("Edit",blue){editFnbSale(sale.id)});row.addView(btn("Batal",red){cancelFnbSale(sale.id)})',
'''row.addView(info)
            if(role=="Owner"){
                val actions=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL}
                actions.addView(btn("Edit",blue){editFnbSale(sale.id)})
                actions.addView(btn("Batal",red){cancelFnbSale(sale.id)})
                row.addView(actions)
            }else row.addView(label("Koreksi hanya oleh Owner",10f,muted))''',False)
once('    private fun editFnbSale(id:Long){\n','    private fun editFnbSale(id:Long){\n        if(role!="Owner"){Toast.makeText(this,"Hanya Owner yang boleh mengubah transaksi",Toast.LENGTH_LONG).show();return}\n')
once('    private fun cancelFnbSale(id:Long){\n','    private fun cancelFnbSale(id:Long){\n        if(role!="Owner"){Toast.makeText(this,"Hanya Owner yang boleh membatalkan transaksi",Toast.LENGTH_LONG).show();return}\n')
helpers = r'''
    private fun stockAuditRaw():String = prefs.getString("stock_audit_log","") ?: ""
    private fun stockAuditAdd(employee:String,product:String,expected:Int,actual:Int,cost:Int,reason:String){
        val safe=listOf(employee,product,reason).map{it.replace("|","/").replace("\n"," ")}
        val line=listOf(System.currentTimeMillis().toString(),safe[0],safe[1],expected.toString(),actual.toString(),(actual-expected).toString(),cost.toString(),safe[2]).joinToString("|")
        val old=stockAuditRaw()
        prefs.edit().putString("stock_audit_log",listOf(old,line).filter{it.isNotBlank()}.joinToString("\n")).apply()
    }
    private fun stockAuditPage(){
        if(role!="Owner"){Toast.makeText(this,"Menu ini khusus Owner",Toast.LENGTH_LONG).show();return}
        title("Audit Stok F&B","Riwayat hitung fisik dan selisih barang")
        val rows=stockAuditRaw().lines().filter{it.isNotBlank()}.sortedByDescending{it.substringBefore("|").toLongOrNull()?:0L}
        if(rows.isEmpty())content.addView(label("Belum ada catatan stok.",13f,muted))
        rows.forEach{line->
            val a=line.split("|",limit=8)
            if(a.size==8){
                val time=SimpleDateFormat("dd/MM/yyyy HH:mm",Locale("id","ID")).format(Date(a[0].toLongOrNull()?:0L))
                val diff=a[5].toIntOrNull()?:0
                val amount=kotlin.math.abs(diff)*(a[6].toIntOrNull()?:0)
                val c=card()
                c.addView(label(a[1]+" • "+time,12f,cyan,true))
                c.addView(label("Produk: "+a[2]+" | Sistem: "+a[3]+" | Fisik: "+a[4],13f,white))
                c.addView(label(if(diff<0)"KURANG "+(-diff)+" pcs • Nilai Rp"+rupiah(amount) else if(diff>0)"LEBIH "+diff+" pcs" else "SESUAI",13f,if(diff<0)red else green,true))
                c.addView(label("Catatan: "+a[7],11f,muted))
                content.addView(c);gap(content,6)
            }
        }
        content.addView(btn("Kembali",panel){tab="Tagihan";render()})
    }
    private fun stockCountBeforeShiftClose(){
        if(role!="Karyawan" && role!="Owner"){Toast.makeText(this,"Login terlebih dahulu",Toast.LENGTH_LONG).show();return}
        val ps=products()
        if(ps.isEmpty()){closeShiftFinalize();return}
        val inputs=ps.map{it to field("Stok fisik "+it.name,it.stock.toString(),true)}
        val box=dialogColumn()
        box.addView(label("Hitung jumlah barang yang benar-benar ada.",12f,cyan,true))
        inputs.forEach{pair->
            box.addView(label(pair.first.name+" • Stok sistem "+pair.first.stock+" pcs",13f,white,true))
            box.addView(pair.second);gap(box,7)
        }
        AlertDialog.Builder(this).setTitle("Stok Fisik Saat Tutup Shift")
            .setMessage("Semua produk wajib dihitung sebelum shift ditutup.")
            .setView(ScrollView(this).apply{addView(box)})
            .setPositiveButton("PERIKSA SELISIH"){_,_->
                val actuals=inputs.map{it.second.text.toString().toIntOrNull()}
                if(actuals.any{it==null || it<0}){
                    Toast.makeText(this,"Isi semua stok dengan angka 0 atau lebih",Toast.LENGTH_LONG).show()
                    return@setPositiveButton
                }
                val details=StringBuilder()
                var shortageValue=0
                inputs.forEachIndexed{i,pair->
                    val product=pair.first
                    val actual=actuals[i]!!
                    val diff=actual-product.stock
                    if(diff<0){val value=(-diff)*product.cost;shortageValue+=value;details.append(product.name+": KURANG "+(-diff)+" pcs • Rp"+rupiah(value)+"\n")}
                    else if(diff>0)details.append(product.name+": LEBIH "+diff+" pcs\n")
                }
                if(details.isEmpty())details.append("Semua stok sesuai dengan catatan sistem.")
                val reason=field("Catatan / alasan selisih (wajib jika ada minus)")
                val summary=dialogColumn()
                summary.addView(label(details.toString(),13f,if(shortageValue>0)red else green,true))
                summary.addView(label("TOTAL NILAI KEKURANGAN: Rp"+rupiah(shortageValue),15f,if(shortageValue>0)red else cyan,true))
                summary.addView(reason)
                AlertDialog.Builder(this).setTitle("Konfirmasi Hasil Stok").setView(summary)
                    .setPositiveButton("SIMPAN & TUTUP SHIFT"){_,_->
                        val hasShortage=inputs.indices.any{actuals[it]!!<inputs[it].first.stock}
                        if(hasShortage && reason.text.toString().trim().isBlank()){
                            Toast.makeText(this,"Isi catatan untuk selisih stok minus",Toast.LENGTH_LONG).show()
                            return@setPositiveButton
                        }
                        val updated=ps.toMutableList()
                        inputs.forEachIndexed{i,pair->
                            val product=pair.first
                            val actual=actuals[i]!!
                            stockAuditAdd(user,product.name,product.stock,actual,product.cost,reason.text.toString().trim().ifBlank{"Tidak ada selisih"})
                            updated[i]=product.copy(stock=actual)
                        }
                        val closedAt=System.currentTimeMillis()
                        val shiftStart=prefs.getLong("active_shift_started_at",prefs.getLong("shift_started_at",closedAt))
                        val psRows=psSessions().filter{it.timestamp in shiftStart..closedAt && it.employee.equals(user,true)}
                        val fnbRows=fnbSales().filter{it.id in shiftStart..closedAt && it.employee.equals(user,true)}
                        val psRevenue=psRows.sumOf{it.amount}
                        val fnbRevenue=fnbRows.sumOf{it.qty*it.unitPrice}
                        val totalShort=inputs.indices.sumOf{i->(inputs[i].first.stock-actuals[i]!!).coerceAtLeast(0)*inputs[i].first.cost}
                        val report=buildString{
                            appendLine("DS BILING / DS GAME")
                            appendLine("LAPORAN TUTUP SHIFT & PEMERIKSAAN STOK")
                            appendLine("Karyawan: "+user)
                            appendLine("Mulai shift: "+SimpleDateFormat("dd/MM/yyyy HH:mm",Locale("id","ID")).format(Date(shiftStart)))
                            appendLine("Tutup shift: "+SimpleDateFormat("dd/MM/yyyy HH:mm",Locale("id","ID")).format(Date(closedAt)))
                            appendLine("----------------------------------------")
                            appendLine("RINCIAN STOK F&B")
                            inputs.forEachIndexed{i,pair->
                                val product=pair.first;val actual=actuals[i]!!;val diff=actual-product.stock
                                appendLine(product.name)
                                appendLine("Stok sistem/seharusnya: "+product.stock+" pcs")
                                appendLine("Stok fisik: "+actual+" pcs")
                                appendLine(if(diff<0)"STATUS: KURANG "+(-diff)+" pcs" else if(diff>0)"STATUS: LEBIH "+diff+" pcs" else "STATUS: SESUAI")
                                if(diff<0)appendLine("Harga modal/unit: Rp"+rupiah(product.cost)+" | Nilai kurang: Rp"+rupiah((-diff)*product.cost))
                                appendLine("Catatan karyawan: "+reason.text.toString().trim().ifBlank{"Tidak ada selisih"})
                                appendLine("----------------------------------------")
                            }
                            appendLine("TOTAL NILAI KEKURANGAN STOK: Rp"+rupiah(totalShort))
                            appendLine("PENDAPATAN RENTAL PS: Rp"+rupiah(psRevenue))
                            appendLine("PENDAPATAN F&B: Rp"+rupiah(fnbRevenue))
                            appendLine("TOTAL PENDAPATAN SHIFT: Rp"+rupiah(psRevenue+fnbRevenue))
                            appendLine("Jumlah sesi PS: "+psRows.size+" | Transaksi F&B: "+fnbRows.size)
                            appendLine("----------------------------------------")
                            appendLine("Tanda tangan karyawan: __________________")
                            appendLine("Pemeriksaan Owner: ______________________")
                        }
                        val encoded=Base64.encodeToString(report.toByteArray(Charsets.UTF_8),Base64.NO_WRAP)
                        val archiveLine=listOf(closedAt,"SHIFT-STOK",user.replace("|","/"),psRevenue,fnbRevenue,encoded).joinToString("|")
                        val oldArchive=prefs.getString("rpt_archive","")?:""
                        prefs.edit().putString("rpt_archive",listOf(oldArchive,archiveLine).filter{it.isNotBlank()}.joinToString("\\n"))
                            .putString("last_stock_count_employee",user).putLong("last_stock_count_at",closedAt).putInt("last_stock_shortage_value",totalShort).apply()
                        saveProducts(updated)
                        inputs.forEachIndexed{i,pair->stockAuditAdd(user,pair.first.name,pair.first.stock,actuals[i]!!,pair.first.cost,reason.text.toString().trim().ifBlank{"Tidak ada selisih"})}
                        if(totalShort>0)Toast.makeText(this,"Kekurangan stok tercatat: Rp"+rupiah(totalShort),Toast.LENGTH_LONG).show()
                        Toast.makeText(this,"Laporan shift tersimpan. Pilih 'Save as PDF' pada layar cetak untuk menyimpan dan mengirim ke Owner.",Toast.LENGTH_LONG).show()
                        rptPrintA4(report)
                        closeShiftFinalize()
                    }.setNegativeButton("KEMBALI HITUNG",null).show()
            }.setNegativeButton("BATAL",null).show()
    }
'''
if "private fun stockCountBeforeShiftClose()" not in s:
    marker='    private fun dashboard(){'
    if marker not in s: raise SystemExit("Dashboard insertion marker missing")
    s=s.replace(marker,helpers+"\n"+marker,1)
m=re.search(r'    private fun closeShift\(\)\s*\{',s)
if not m: raise SystemExit("Existing closeShift() function not found")
s=s[:m.start()]+s[m.start():].replace('    private fun closeShift(){','    private fun closeShiftFinalize(){',1)
s=s.replace('    private fun closeShiftFinalize(){','    private fun closeShift(){ stockCountBeforeShiftClose() }\n\n    private fun closeShiftFinalize(){',1)
if 'private fun reportsPage()' in s and 'AUDIT STOK & SELISIH KARYAWAN' not in s:
    s=s.replace('private fun reportsPage(){','private fun reportsPage(){\n        if(role=="Owner")content.addView(btn("AUDIT STOK & SELISIH KARYAWAN",red){stockAuditPage()})',1)
p.write_text(s,encoding="utf-8")
print("DS BILING shift stock count and Owner audit installed")
