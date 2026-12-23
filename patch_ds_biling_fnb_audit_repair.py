#!/usr/bin/env python3
from pathlib import Path
import re,sys

root=Path(sys.argv[1])
p=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

# Shift close must reconcile the shared sachet ingredient inventory, never the
# obsolete per-product stock counters. Employee-facing screens and printouts
# must not disclose ingredient or product cost.
new_stock = r'''    private fun stockCountBeforeShiftClose(){
        if(role!="Karyawan" && role!="Owner"){Toast.makeText(this,"Login terlebih dahulu",Toast.LENGTH_LONG).show();return}
        val ingredients=fnbIngredients()
        if(ingredients.isEmpty()){
            AlertDialog.Builder(this).setTitle("DATA STOK BAHAN BELUM ADA")
                .setMessage("Belum ada bahan F&B yang dapat dihitung. Minta Owner melengkapi DATA BAHAN dan resep sebelum tutup shift.")
                .setPositiveButton("MENGERTI",null).show()
            return
        }
        val inputs=ingredients.map{it to field("Stok fisik (sachet)",it.stock.toString(),true)}
        val box=dialogColumn()
        box.addView(label("Hitung stok fisik seluruh bahan dalam satuan sachet.",12f,cyan,true))
        inputs.forEach{pair->
            box.addView(label(pair.first.name+" • Sistem "+pair.first.stock+" sachet",13f,white,true))
            box.addView(pair.second);gap(box,7)
        }
        AlertDialog.Builder(this).setTitle("STOK FISIK SAAT TUTUP SHIFT")
            .setMessage("Semua bahan wajib dihitung. Harga modal tidak ditampilkan kepada Karyawan.")
            .setView(ScrollView(this).apply{addView(box)})
            .setPositiveButton("PERIKSA SELISIH"){_,_->
                val actuals=inputs.map{it.second.text.toString().toIntOrNull()}
                if(actuals.any{it==null||it<0}){
                    Toast.makeText(this,"Isi semua stok dengan angka 0 atau lebih",Toast.LENGTH_LONG).show()
                    return@setPositiveButton
                }
                val details=StringBuilder()
                var shortageValue=0
                inputs.forEachIndexed{i,pair->
                    val diff=actuals[i]!!-pair.first.stock
                    if(diff<0){
                        details.append(pair.first.name+": KURANG "+(-diff)+" sachet\n")
                        shortageValue+=(-diff)*pair.first.cost
                    }else if(diff>0)details.append(pair.first.name+": LEBIH "+diff+" sachet\n")
                }
                if(details.isEmpty())details.append("Semua stok sesuai dengan catatan sistem.")
                val reason=field("Catatan / alasan selisih (wajib jika ada kekurangan)")
                val summary=dialogColumn()
                summary.addView(label(details.toString(),13f,if(shortageValue>0)red else green,true))
                if(role=="Owner" && shortageValue>0)
                    summary.addView(label("TOTAL NILAI MODAL KEKURANGAN: Rp"+rupiah(shortageValue),14f,red,true))
                summary.addView(reason)
                AlertDialog.Builder(this).setTitle("KONFIRMASI HASIL STOK")
                    .setView(summary).setPositiveButton("SIMPAN & TUTUP SHIFT"){_,_->
                        val hasShortage=inputs.indices.any{actuals[it]!!<inputs[it].first.stock}
                        if(hasShortage&&reason.text.toString().trim().isBlank()){
                            Toast.makeText(this,"Isi catatan untuk stok yang kurang",Toast.LENGTH_LONG).show()
                            return@setPositiveButton
                        }
                        val updated=ingredients.toMutableList()
                        inputs.forEachIndexed{i,pair->
                            val old=pair.first
                            val actual=actuals[i]!!
                            if(actual!=old.stock){
                                stockAuditAdd(user,old.name,old.stock,actual,old.cost,reason.text.toString().trim().ifBlank{"Tidak ada selisih"})
                                updated[i]=old.copy(stock=actual)
                            }
                        }
                        saveFnbIngredients(updated)
                        val closedAt=System.currentTimeMillis()
                        val shiftStart=prefs.getLong("active_shift_started_at",prefs.getLong("shift_started_at",closedAt))
                        val psRows=psSessions().filter{it.timestamp in shiftStart..closedAt && it.employee.equals(user,true)}
                        val fnbRows=fnbSales().filter{it.orderId in shiftStart..closedAt && it.employee.equals(user,true)}
                        val psRevenue=psRows.sumOf{it.amount}
                        val fnbRevenue=fnbRows.sumOf{it.qty*it.unitPrice}
                        val report=buildString{
                            appendLine("DS BILING / DS GAME")
                            appendLine("LAPORAN TUTUP SHIFT & STOK BAHAN F&B")
                            appendLine("Karyawan: "+user)
                            appendLine("Mulai shift: "+SimpleDateFormat("dd/MM/yyyy HH:mm",Locale("id","ID")).format(Date(shiftStart)))
                            appendLine("Tutup shift: "+SimpleDateFormat("dd/MM/yyyy HH:mm",Locale("id","ID")).format(Date(closedAt)))
                            appendLine("----------------------------------------")
                            appendLine("RINCIAN STOK BAHAN (SACHET)")
                            inputs.forEachIndexed{i,pair->
                                val actual=actuals[i]!!
                                val diff=actual-pair.first.stock
                                appendLine(pair.first.name)
                                appendLine("Stok sistem: "+pair.first.stock+" sachet")
                                appendLine("Stok fisik: "+actual+" sachet")
                                appendLine(if(diff<0)"STATUS: KURANG "+(-diff)+" sachet" else if(diff>0)"STATUS: LEBIH "+diff+" sachet" else "STATUS: SESUAI")
                                appendLine("Catatan: "+reason.text.toString().trim().ifBlank{"Tidak ada selisih"})
                                appendLine("----------------------------------------")
                            }
                            appendLine("PENDAPATAN RENTAL PS: Rp"+rupiah(psRevenue))
                            appendLine("PENDAPATAN F&B: Rp"+rupiah(fnbRevenue))
                            appendLine("TOTAL PENDAPATAN SHIFT: Rp"+rupiah(psRevenue+fnbRevenue))
                            appendLine("Jumlah sesi PS: "+psRows.size+" | Transaksi F&B: "+fnbRows.map{it.orderId}.distinct().size)
                            appendLine("----------------------------------------")
                            appendLine("Tanda tangan karyawan: __________________")
                            appendLine("Pemeriksaan Owner: ______________________")
                        }
                        val encoded=Base64.encodeToString(report.toByteArray(Charsets.UTF_8),Base64.NO_WRAP)
                        val archiveLine=listOf(closedAt,"SHIFT-STOK",user.replace("|","/"),psRevenue,fnbRevenue,encoded).joinToString("|")
                        val oldArchive=prefs.getString("rpt_archive","")?:""
                        prefs.edit().putString("rpt_archive",listOf(oldArchive,archiveLine).filter{it.isNotBlank()}.joinToString("\n"))
                            .putString("last_stock_count_employee",user).putLong("last_stock_count_at",closedAt)
                            .putInt("last_stock_shortage_value",if(role=="Owner")shortageValue else 0).apply()
                        if(shortageValue>0 && role=="Owner")
                            Toast.makeText(this,"Nilai modal kekurangan: Rp"+rupiah(shortageValue),Toast.LENGTH_LONG).show()
                        Toast.makeText(this,"Laporan shift tersimpan. Simpan sebagai PDF dari layar cetak untuk Owner.",Toast.LENGTH_LONG).show()
                        rptPrintA4(report)
                        closeShiftFinalize()
                    }.setNegativeButton("KEMBALI HITUNG",null).show()
            }.setNegativeButton("BATAL",null).show()
    }
'''
pat=r'    private fun stockCountBeforeShiftClose\(\)\s*\{.*?(?=\n    private fun )'
s,n=re.subn(pat,lambda _:new_stock.rstrip(),s,count=1,flags=re.S)
if n!=1: raise SystemExit("Tidak menemukan stockCountBeforeShiftClose() untuk diganti")

# Owner-only audit now explicitly identifies the unit as sachet; modal value
# remains available only in this Owner-only page.
s=s.replace('title("Audit Stok F&B","Riwayat hitung fisik dan selisih barang")',
            'title("Audit Stok F&B","Riwayat hitung fisik bahan dalam sachet dan selisihnya")',1)
s=s.replace('"Produk: "+a[2]+" | Sistem: "+a[3]+" | Fisik: "+a[4]',
            '"Bahan: "+a[2]+" | Sistem: "+a[3]+" sachet | Fisik: "+a[4]+" sachet"',1)
s=s.replace('"KURANG "+(-diff)+" pcs • Nilai Rp"+rupiah(amount)',
            '"KURANG "+(-diff)+" sachet • Nilai modal Rp"+rupiah(amount)',1)
s=s.replace('"LEBIH "+diff+" pcs"',
            '"LEBIH "+diff+" sachet"',1)

# Keep historical recipe aliases after product rename or deletion. Old sales
# snapshots store product names, so their recipe must remain resolvable when
# an Owner later corrects/cancels an old transaction.
s=s.replace('if(recipe.isNotEmpty()){saveFnbRecipe(newName,recipe);saveFnbRecipe(old.name,emptyMap())}',
            'if(recipe.isNotEmpty()){saveFnbRecipe(newName,recipe)}',1)
s=s.replace('                saveFnbRecipe(old.name,emptyMap())\n','',1)

# Guard against a future patch silently reverting to product-based stock count.
if 'val ingredients=fnbIngredients()' not in s[s.find('private fun stockCountBeforeShiftClose'):s.find('private fun stockCountBeforeShiftClose')+1000]:
    raise SystemExit("Verifikasi stok shift berbasis bahan gagal")
if 'TOTAL NILAI KEKURANGAN STOK' in s[s.find('private fun stockCountBeforeShiftClose'):s.find('private fun stockCountBeforeShiftClose')+9000]:
    raise SystemExit("Teks nominal kekurangan lama masih ada pada laporan shift")
p.write_text(s,encoding="utf-8")
print("F&B shift close now counts sachet ingredients; employee-facing shift report hides cost; Owner audit shows modal value; historical recipe aliases retained.")
