#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1])
p = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text(encoding="utf-8")

helpers = r'''
    private fun dashboardSummaryCard():LinearLayout {
        val now=System.currentTimeMillis()
        val start=java.util.Calendar.getInstance().apply{
            set(java.util.Calendar.HOUR_OF_DAY,0);set(java.util.Calendar.MINUTE,0)
            set(java.util.Calendar.SECOND,0);set(java.util.Calendar.MILLISECOND,0)
        }.timeInMillis
        val psToday=psSessions().filter{it.timestamp in start..now}
        val fnbToday=fnbSales().filter{it.orderId in start..now}
        val psTotal=psToday.sumOf{it.amount}
        val fnbTotal=fnbToday.sumOf{it.qty*it.unitPrice}
        val expenses=cashRows().filter{it.at in start..now && (it.type=="KELUAR"||it.type=="BELANJA")}.sumOf{it.amount}
        val active=names().indices.count{timerState(it)=="RUNNING"||timerState(it)=="PAUSED"||timerState(it)=="LOS"}
        val runningDue=names().indices.fold(0){sum,i->
            if(timerState(i)=="RUNNING"||timerState(i)=="PAUSED"||timerState(i)=="LOS"){
                val bill=liveBillForTv(i)
                sum+(if(bill==null)0 else payDue(bill))
            }else sum
        }
        val shift=prefs.getString("active_shift_employee","")?:""
        val low=products().filter{it.stock<=5}
        val c=card()
        c.addView(label("RINGKASAN HARI INI",15f,cyan,true))
        val row1=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
        row1.addView(label("PENDAPATAN PS\nRp"+rupiah(psTotal),13f,white,true),LinearLayout.LayoutParams(0,-2,1f))
        row1.addView(label("PENDAPATAN FNB\nRp"+rupiah(fnbTotal),13f,white,true),LinearLayout.LayoutParams(0,-2,1f))
        c.addView(row1);gap(c,7)
        val row2=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL}
        row2.addView(label("PENGELUARAN\nRp"+rupiah(expenses),13f,red,true),LinearLayout.LayoutParams(0,-2,1f))
        row2.addView(label("PENDAPATAN BERSIH\nRp"+rupiah(psTotal+fnbTotal-expenses),13f,green,true),LinearLayout.LayoutParams(0,-2,1f))
        c.addView(row2);gap(c,7)
        c.addView(label("TV AKTIF: "+active+" / "+names().size+"    •    TAGIHAN BERJALAN: Rp"+rupiah(runningDue),12f,yellow,true))
        c.addView(label("KARYAWAN BERTUGAS: "+shift.ifBlank{"Belum ada karyawan aktif"},12f,white,true))
        if(low.isNotEmpty())c.addView(label("⚠ STOK MENIPIS: "+low.joinToString(", "){it.name+" ("+it.stock+")"},12f,red,true))
        c.addView(btn("BUKA LAPORAN HARI INI",panel){tab="Laporan PS";render()})
        return c
    }

    private fun backupPayload():org.json.JSONObject {
        val values=org.json.JSONObject()
        prefs.all.forEach{(key,value)->
            val row=org.json.JSONObject()
            when(value){
                is String -> row.put("type","string").put("value",value)
                is Boolean -> row.put("type","boolean").put("value",value)
                is Int -> row.put("type","int").put("value",value)
                is Long -> row.put("type","long").put("value",value)
                is Float -> row.put("type","float").put("value",value.toDouble())
                is Set<*> -> {
                    val array=org.json.JSONArray()
                    value.filterIsInstance<String>().forEach{array.put(it)}
                    row.put("type","set").put("value",array)
                }
            }
            if(row.has("type"))values.put(key,row)
        }
        return org.json.JSONObject().put("app","DS_BILING").put("schema",1)
            .put("createdAt",System.currentTimeMillis()).put("values",values)
    }

    private fun writeAutoBackup(){
        try{
            val file=java.io.File(filesDir,"ds_biling_auto_backup.json")
            java.io.FileOutputStream(file).use{it.write(backupPayload().toString().toByteArray(Charsets.UTF_8))}
        }catch(e:Exception){
            android.util.Log.e("DSBILING_BACKUP","Backup otomatis gagal",e)
        }
    }

    private fun restoreBackupJson(json:String){
        val root=org.json.JSONObject(json)
        if(root.optString("app")!="DS_BILING")throw IllegalArgumentException("File bukan backup DS BILING")
        val values=root.getJSONObject("values")
        val edit=prefs.edit().clear()
        val keys=values.keys()
        while(keys.hasNext()){
            val key=keys.next()
            val row=values.getJSONObject(key)
            when(row.optString("type")){
                "string"->edit.putString(key,row.optString("value",""))
                "boolean"->edit.putBoolean(key,row.optBoolean("value",false))
                "int"->edit.putInt(key,row.optInt("value",0))
                "long"->edit.putLong(key,row.optLong("value",0L))
                "float"->edit.putFloat(key,row.optDouble("value",0.0).toFloat())
                "set"->{
                    val array=row.optJSONArray("value")?:org.json.JSONArray()
                    val set=mutableSetOf<String>()
                    for(i in 0 until array.length())set.add(array.optString(i))
                    edit.putStringSet(key,set)
                }
            }
        }
        edit.apply()
    }
'''
if "private fun dashboardSummaryCard()" not in s:
    marker = "    private fun dashboard(){"
    if marker not in s: raise SystemExit("Dashboard function insertion point missing")
    s = s.replace(marker, helpers + "\n" + marker, 1)

# Add the complete daily financial overview without replacing the existing dashboard.
if "content.addView(dashboardSummaryCard())" not in s:
    anchor = 'content.addView(label(activeShiftSummary(),13f,cyan,true))'
    if anchor in s:
        s = s.replace(anchor, anchor + '\n        content.addView(dashboardSummaryCard());gap(content,8)', 1)
    else:
        anchor = 'title("Dashboard TV","Status perangkat dan kontrol rental")'
        if anchor not in s: raise SystemExit("Dashboard title anchor missing")
        s = s.replace(anchor, anchor + '\n        content.addView(dashboardSummaryCard());gap(content,8)', 1)

# Show live PS, FNB and grand totals on the front of each TV card.
bill_anchor = 'info.addView(btn("CEK TAGIHAN",green){showTvBillDialog(i)})'
bill_front = '''val currentBill=liveBillForTv(i)
            info.addView(label("TOTAL PS: Rp"+rupiah(currentBill?.ps?:0),12f,white,true))
            info.addView(label("TOTAL FNB: Rp"+rupiah(currentBill?.fnb?:0),12f,white,true))
            info.addView(label("TOTAL TAGIHAN: Rp"+rupiah(if(currentBill==null)0 else payTotal(currentBill)),15f,green,true))
            info.addView(btn("CEK TAGIHAN",green){showTvBillDialog(i)})'''
if bill_anchor in s and "info.addView(label(\"TOTAL PS: Rp\"+rupiah(currentBill?.ps?:0)" not in s:
    s = s.replace(bill_anchor, bill_front, 1)

# Put room type selection on the TV card. It changes the next rental's room tariff;
# completed session amounts remain stored in the transaction records.
room_anchor = 'info.addView(btn("CEK TAGIHAN",green){showTvBillDialog(i)})'
room_front = '''info.addView(btn("CEK TAGIHAN",green){showTvBillDialog(i)})
            info.addView(label("JENIS RUANGAN (UNTUK RENTAL BERIKUTNYA)",10f,muted,true))
            val roomSelector=android.widget.Spinner(this)
            val roomOptions=listOf("Reguler","VIP","VVIP AC","VVIP Non-AC")
            roomSelector.adapter=android.widget.ArrayAdapter(this,android.R.layout.simple_spinner_item,roomOptions).also{it.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item)}
            roomSelector.setSelection(when(prefs.getString("room_type_"+i,"Reguler")){"VIP"->1;"VVIP"->2;"VVIP AC"->2;"VVIP Non-AC"->3;else->0})
            roomSelector.onItemSelectedListener=object:android.widget.AdapterView.OnItemSelectedListener{
                override fun onNothingSelected(parent:android.widget.AdapterView<*>?){}
                override fun onItemSelected(parent:android.widget.AdapterView<*>?,view:android.view.View?,position:Int,id:Long){
                    val selected=when(position){1->"VIP";2->"VVIP AC";3->"VVIP Non-AC";else->"Reguler"}
                    if(prefs.getString("room_type_"+i,"Reguler")!=selected)prefs.edit().putString("room_type_"+i,selected).apply()
                }
            }
            info.addView(roomSelector)
            val assigned=assignedUnits(i)
            info.addView(label("UNIT PS: "+if(assigned.isEmpty())"Belum ditentukan" else assigned.joinToString(", "){it.name},11f,cyan,true))'''
if room_anchor in s and "JENIS RUANGAN (UNTUK RENTAL BERIKUTNYA)" not in s:
    s = s.replace(room_anchor, room_front, 1)

# Keep the existing menu and all existing actions; add quick entry points on the card front.
quick_anchor = 'actions.addView(btn("Cetak Tagihan",blue){showReceiptEditor(buildCombinedReceipt(tvName))})'
quick_front = '''actions.addView(btn("PER JAM",blue){tvControl(i)})
            actions.addView(btn("LOS",purple){tvControl(i)})
            actions.addView(btn("FNB",green){foodTvContext=tvName;tab="F&B";render()})
            actions.addView(btn("TAMPILAN TIMER",panel){tvControl(i)})
            actions.addView(btn("MENU TV",panel){tvControl(i)})
            actions.addView(btn("Cetak Tagihan",blue){showReceiptEditor(buildCombinedReceipt(tvName))})'''
if quick_anchor in s and 'actions.addView(btn("PER JAM",blue){tvControl(i)})' not in s:
    s = s.replace(quick_anchor, quick_front, 1)

# Replace the informational backup stub with automatic local backup plus manual export/restore.
old_backup = 'private fun backupInfo(){AlertDialog.Builder(this).setTitle("Backup Data").setMessage("Data aplikasi saat ini tersimpan di penyimpanan lokal HP ini. Fitur ekspor dan pemulihan backup perlu ditambahkan dan diuji pada tahap berikutnya.").setPositiveButton("Mengerti",null).show()}'
new_backup = '''private fun backupInfo(){
        if(role!="Owner"){Toast.makeText(this,"Backup dan pemulihan hanya untuk Owner",Toast.LENGTH_LONG).show();return}
        writeAutoBackup()
        val file=java.io.File(filesDir,"ds_biling_auto_backup.json")
        val box=dialogColumn()
        box.addView(label("BACKUP OTOMATIS KE PENYIMPANAN INTERNAL HP",14f,green,true))
        box.addView(label("File: "+file.name,12f,muted))
        box.addView(label("Terakhir dibuat: "+SimpleDateFormat("dd/MM/yyyy HH:mm:ss",Locale("id","ID")).format(Date(file.lastModified())),12f,muted))
        box.addView(btn("BUAT BACKUP MANUAL",blue){
            val intent=Intent(Intent.ACTION_CREATE_DOCUMENT).apply{
                addCategory(Intent.CATEGORY_OPENABLE);type="application/json"
                putExtra(Intent.EXTRA_TITLE,"DS_BILING_BACKUP_"+SimpleDateFormat("yyyyMMdd_HHmmss",Locale.US).format(Date())+".json")
            }
            startActivityForResult(intent,590)
        })
        box.addView(btn("PULIHKAN BACKUP",purple){
            val intent=Intent(Intent.ACTION_OPEN_DOCUMENT).apply{
                addCategory(Intent.CATEGORY_OPENABLE);type="application/json"
                addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            }
            startActivityForResult(intent,591)
        })
        box.addView(label("Backup otomatis diperbarui saat aplikasi ditinggalkan. Simpan juga salinan manual di tempat aman agar dapat dipindahkan ke HP lain.",11f,muted))
        AlertDialog.Builder(this).setTitle("Backup & Pemulihan Data").setView(box)
            .setPositiveButton("SELESAI",null).show()
    }'''
if old_backup in s:
    s = s.replace(old_backup, new_backup, 1)
elif "private fun backupInfo(){\n        if(role!=\"Owner\")" not in s:
    raise SystemExit("Backup information stub not found")

# Handle Android's document picker results using the app's existing activity-result callback.
if "requestCode==590" not in s:
    anchor = "if(requestCode==580 && resultCode==RESULT_OK){"
    if anchor not in s: raise SystemExit("Existing image-picker activity-result anchor missing")
    handlers = '''if(requestCode==590 && resultCode==RESULT_OK){
            val uri=data?.data ?: return
            try{
                contentResolver.openOutputStream(uri)?.use{it.write(backupPayload().toString(2).toByteArray(Charsets.UTF_8))}
                Toast.makeText(this,"Backup manual DS BILING berhasil disimpan",Toast.LENGTH_LONG).show()
            }catch(e:Exception){Toast.makeText(this,"Gagal membuat backup: "+(e.message?:""),Toast.LENGTH_LONG).show()}
            return
        }
        if(requestCode==591 && resultCode==RESULT_OK){
            val uri=data?.data ?: return
            AlertDialog.Builder(this).setTitle("Pulihkan Data DS BILING?")
                .setMessage("Data dan pengaturan yang sedang tersimpan akan diganti dengan isi file backup. Pastikan file backup benar.")
                .setNegativeButton("BATAL",null)
                .setPositiveButton("PULIHKAN"){_,_->
                    try{
                        val json=contentResolver.openInputStream(uri)?.bufferedReader(Charsets.UTF_8)?.use{it.readText()}
                            ?:throw IllegalArgumentException("File tidak dapat dibaca")
                        restoreBackupJson(json)
                        writeAutoBackup()
                        Toast.makeText(this,"Data berhasil dipulihkan. Periksa kembali daftar TV dan koneksi.",Toast.LENGTH_LONG).show()
                        render()
                    }catch(e:Exception){Toast.makeText(this,"Pemulihan gagal: "+(e.message?:"File tidak valid"),Toast.LENGTH_LONG).show()}
                }.show()
            return
        }
        '''
    s = s.replace(anchor, handlers + anchor, 1)

# Create an automatic private backup when the app moves to the background.
if "override fun onPause()" not in s:
    marker = "    private fun showLogin(){"
    if marker not in s: raise SystemExit("showLogin insertion point missing for automatic backup")
    s = s.replace(marker, '''    override fun onPause(){
        try{writeAutoBackup()}catch(_:Exception){}
        super.onPause()
    }

''' + marker, 1)

# Convert the crowded horizontal action strip into a responsive two-column grid.
# This runs after all card actions have been inserted, so every existing control remains visible.
old_actions = """actions.layoutParams=LinearLayout.LayoutParams(-1,-2)
            c.addView(actions)"""
new_actions = """val actionGrid=android.widget.GridLayout(this).apply{
                columnCount=2
                useDefaultMargins=true
            }
            while(actions.childCount>0){
                val child=actions.getChildAt(0)
                actions.removeViewAt(0)
                val lp=android.widget.GridLayout.LayoutParams().apply{
                    width=0
                    height=-2
                    columnSpec=android.widget.GridLayout.spec(android.widget.GridLayout.UNDEFINED,1f)
                    setMargins(4,4,4,4)
                }
                actionGrid.addView(child,lp)
            }
            c.addView(actionGrid)"""
if old_actions in s:
    s=s.replace(old_actions,new_actions,1)
elif "val actionGrid=android.widget.GridLayout(this)" not in s:
    raise SystemExit("TV card action container anchor missing; refusing to leave crowded horizontal buttons.")

p.write_text(s, encoding="utf-8")
print("DS BILING final dashboard summary, per-TV totals and room selector, quick card controls, and automatic/manual backup + restore installed.")
