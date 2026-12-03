from pathlib import Path
import re
import sys

root = Path(sys.argv[1])
p = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text(encoding="utf-8")

# Extend each PS unit with independent Reguler and VIP tariffs. Older saved
# records are migrated by copying their existing tariff into both room types.
s = s.replace(
    'private data class PsUnit(val id:String,val name:String,val hourlyRate:Int,val losRate:Int)',
    'private data class PsUnit(val id:String,val name:String,val hourlyRegular:Int,val losRegular:Int,val hourlyVip:Int,val losVip:Int,val hourlyVvip:Int,val losVvip:Int){ val hourlyRate:Int get()=hourlyRegular; val losRate:Int get()=losRegular }',
    1
)
pat = r'    private fun psUnits\(\):MutableList<PsUnit> = .*?\n    private fun tvUnitAssignments\(\):'
rep = '''    private fun psUnits():MutableList<PsUnit> = (prefs.getString("ps_units","") ?: "").lines().filter{it.isNotBlank()}.mapNotNull{line->
        val a=line.split("|")
        if(a.size>=3){
            val legacy=a[2].toIntOrNull()?:0
            val hr:Int; val lr:Int; val hv:Int; val lv:Int; val hh:Int; val lh:Int
            if(a.size>=8){hr=a[2].toIntOrNull()?:0;lr=a[3].toIntOrNull()?:0;hv=a[4].toIntOrNull()?:hr;lv=a[5].toIntOrNull()?:lr;hh=a[6].toIntOrNull()?:hr;lh=a[7].toIntOrNull()?:lr}
            else if(a.size>=6){hr=a[2].toIntOrNull()?:0;lr=a[3].toIntOrNull()?:0;hv=a[4].toIntOrNull()?:hr;lv=a[5].toIntOrNull()?:lr;hh=hv;lh=lv}
            else if(a.size>=5){hr=a[3].toIntOrNull()?:legacy*60;lr=a[4].toIntOrNull()?:legacy;hv=hr;lv=lr;hh=hv;lh=lv}
            else if(a.size==4){hr=a[2].toIntOrNull()?:legacy*60;lr=a[3].toIntOrNull()?:legacy;hv=hr;lv=lr;hh=hv;lh=lv}
            else {hr=legacy*60;lr=legacy;hv=hr;lv=lr;hh=hr;lh=lr}
            PsUnit(a[0],a[1],hr,lr,hv,lv,hh,lh)
        } else null
    }.toMutableList()
    private fun savePsUnits(rows:List<PsUnit>){
        prefs.edit().putString("ps_units",rows.joinToString("\\n"){listOf(it.id,it.name.replace("|","/"),it.hourlyRegular,it.losRegular,it.hourlyVip,it.losVip,it.hourlyVvip,it.losVvip).joinToString("|")}).apply()
    }
    private fun tvUnitAssignments():
'''
s,n=re.subn(pat,lambda _:rep,s,count=1,flags=re.S)
if n!=1: raise SystemExit("Room pricing migration target not found")

# Replace the old single-room LOS editor with four tariffs per PS unit.
pat = r'    private fun psUnitSettings\(\)\{.*?\n    \}\n    private fun editLosRate\(old:PsUnit\)\{.*?\n    \}\n'
rep = '''    private fun psUnitSettings(){
        val box=dialogColumn()
        box.addView(label("HARGA REGULER, VIP & VVIP ROOM",14f,cyan,true))
        box.addView(label("Atur harga Paket Per Jam dan Paket LOS secara terpisah untuk setiap unit PS. Tarif Reguler, VIP, dan VVIP tidak saling mengubah.",12f,muted))
        psUnits().forEach{unit->
            val row=LinearLayout(this).apply{orientation=LinearLayout.HORIZONTAL;gravity=Gravity.CENTER_VERTICAL}
            row.addView(label(unit.name+"\\nReguler: Rp"+rupiah(unit.hourlyRegular)+"/jam • LOS Rp"+rupiah(unit.losRegular)+"/menit\\nVIP: Rp"+rupiah(unit.hourlyVip)+"/jam • LOS Rp"+rupiah(unit.losVip)+"/menit\\nVVIP: Rp"+rupiah(unit.hourlyVvip)+"/jam • LOS Rp"+rupiah(unit.losVvip)+"/menit",12f,white,true),LinearLayout.LayoutParams(0,-2,1f))
            row.addView(btn("Edit Harga",blue){editRoomRates(unit)})
            box.addView(row);gap(box,7)
        }
        if(psUnits().isEmpty()) box.addView(label("Belum ada unit PS3/PS4/PS5. Tambahkan unit terlebih dahulu pada Pengaturan Unit PS.",12f,yellow,true))
        AlertDialog.Builder(this).setTitle("Harga Reguler, VIP & VVIP").setView(ScrollView(this).apply{addView(box)}).setPositiveButton("Selesai",null).show()
    }
    private fun editRoomRates(old:PsUnit){
        val rh=field("Reguler Room - Paket Per Jam (Rp)",old.hourlyRegular.toString(),true)
        val rl=field("Reguler Room - Paket LOS per MENIT (Rp)",old.losRegular.toString(),true)
        val vh=field("VIP Room - Paket Per Jam (Rp)",old.hourlyVip.toString(),true)
        val vl=field("VIP Room - Paket LOS per MENIT (Rp)",old.losVip.toString(),true)
        val hh=field("VVIP Room - Paket Per Jam (Rp)",old.hourlyVvip.toString(),true)
        val hl=field("VVIP Room - Paket LOS per MENIT (Rp)",old.losVvip.toString(),true)
        val box=dialogColumn()
        listOf(rh,rl,vh,vl,hh,hl).forEach{box.addView(it);gap(box,6)}
        AlertDialog.Builder(this).setTitle("Edit Harga - "+old.name).setView(ScrollView(this).apply{addView(box)}).setPositiveButton("Simpan"){_,_->
            val a=rh.text.toString().toIntOrNull()?:0;val b=rl.text.toString().toIntOrNull()?:0
            val c=vh.text.toString().toIntOrNull()?:0;val d=vl.text.toString().toIntOrNull()?:0
            val e=hh.text.toString().toIntOrNull()?:0;val f=hl.text.toString().toIntOrNull()?:0
            if(a<=0||b<=0||c<=0||d<=0||e<=0||f<=0){Toast.makeText(this,"Semua harga harus lebih dari nol",Toast.LENGTH_LONG).show();return@setPositiveButton}
            val rows=psUnits();val idx=rows.indexOfFirst{it.id==old.id}
            if(idx>=0)rows[idx]=old.copy(hourlyRegular=a,losRegular=b,hourlyVip=c,losVip=d,hourlyVvip=e,losVvip=f)
            savePsUnits(rows);psUnitSettings()
        }.setNegativeButton("Batal",null).show()
    }
'''
s,n=re.subn(pat,lambda _:rep,s,count=1,flags=re.S)
if n!=1: raise SystemExit("Room price settings editor target not found")

# Make the TV's room type persistent and use it to populate both package menus.
s=s.replace('val hourlySpinner=Spinner(this)\n        val losSpinner=Spinner(this)',
'''val roomSpinner=Spinner(this)
        val hourlySpinner=Spinner(this)
        val losSpinner=Spinner(this)
        roomSpinner.adapter=ArrayAdapter(this,android.R.layout.simple_spinner_item,listOf("Reguler Room","VIP Room","VVIP Room")).also{it.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item)}
        roomSpinner.setSelection(if(prefs.getString("room_type_"+i,"Reguler")=="VIP")1 else if(prefs.getString("room_type_"+i,"Reguler")=="VVIP")2 else 0)''',1)
s=s.replace('fun fillPackageSpinner(spinner:Spinner, rows:List<PsUnit>, isLos:Boolean){\n            val labels=if(isLos)rows.map{it.name+" • Rp"+rupiah(it.losRate)+"/menit"}\n                else rows.map{it.name+" • Rp"+rupiah(it.hourlyRate)+"/jam"}',
'''fun fillPackageSpinner(spinner:Spinner, rows:List<PsUnit>, isLos:Boolean, room:Int){
            val labels=if(isLos)rows.map{it.name+" • Rp"+rupiah(when(room){1->it.losVip;2->it.losVvip;else->it.losRegular})+"/menit"}
                else rows.map{it.name+" • Rp"+rupiah(when(room){1->it.hourlyVip;2->it.hourlyVvip;else->it.hourlyRegular})+"/jam"}''',1)
s=s.replace('fillPackageSpinner(hourlySpinner,availableUnits,false)\n        fillPackageSpinner(losSpinner,availableUnits,true)',
'''fillPackageSpinner(hourlySpinner,availableUnits,false,roomSpinner.selectedItemPosition)
        fillPackageSpinner(losSpinner,availableUnits,true,roomSpinner.selectedItemPosition)
        roomSpinner.onItemSelectedListener=object:android.widget.AdapterView.OnItemSelectedListener{
            override fun onNothingSelected(parent:android.widget.AdapterView<*>?){}
            override fun onItemSelected(parent:android.widget.AdapterView<*>?,view:android.view.View?,position:Int,id:Long){
                val room=when(position){1->"VIP";2->"VVIP";else->"Reguler"}
                prefs.edit().putString("room_type_"+i,room).apply()
                fillPackageSpinner(hourlySpinner,availableUnits,false,position)
                fillPackageSpinner(losSpinner,availableUnits,true,position)
            }
        }
        box.addView(label("JENIS RUANGAN TV INI",14f,cyan,true))
        box.addView(roomSpinner)''',1)
s=s.replace('val price=unit.hourlyRate*billedHours',
            'val room=roomSpinner.selectedItemPosition\n                val roomName=when(room){1->"VIP Room";2->"VVIP Room";else->"Reguler Room"}\n                val hourly=when(room){1->unit.hourlyVip;2->unit.hourlyVvip;else->unit.hourlyRegular}\n                val price=hourly*billedHours',1)
s=s.replace('recordPsSession(tvName,duration,unit,price,"Paket Per Jam")',
            'recordPsSession(tvName,duration,unit,price,when(roomSpinner.selectedItemPosition){1->"VIP Room";2->"VVIP Room";else->"Reguler Room"}+" - Paket Per Jam")',1)
s=s.replace('val price=elapsed*unit.losRate\n                    recordPsSession(tvName,elapsed,unit,price,"Paket LOS")',
            'val room=roomSpinner.selectedItemPosition\n                    val roomName=when(room){1->"VIP Room";2->"VVIP Room";else->"Reguler Room"}\n                    val los=when(room){1->unit.losVip;2->unit.losVvip;else->unit.losRegular}\n                    val price=elapsed*los\n                    recordPsSession(tvName,elapsed,unit,price,when(roomSpinner.selectedItemPosition){1->"VIP Room";2->"VVIP Room";else->"Reguler Room"}+" - Paket LOS")',1)

# Rename the settings entry to the room tariff editor.
s=s.replace('Paket Per Jam & Paket LOS','Harga Reguler, VIP & VVIP')
s=s.replace('Edit Paket LOS','Harga Reguler, VIP & VVIP')

# Add dedicated VIP and VVIP LOS package selectors directly below the standard LOS start button.
tv_marker='        box.addView(btn("■ AKHIRI PAKET LOS",red){'
tv_insert='''        val vipLosSpinner=Spinner(this)
        val vvipLosSpinner=Spinner(this)
        fun fillRoomLos(spinner:Spinner, rows:List<PsUnit>, vip:Boolean){
            val labels=rows.map{it.name+" • Rp"+rupiah(if(vip)it.losVip else it.losVvip)+"/menit"}
            spinner.adapter=object: ArrayAdapter<String>(this,android.R.layout.simple_spinner_item,labels){
                override fun getView(position:Int,convertView:android.view.View?,parent:android.view.ViewGroup):android.view.View{
                    val item=super.getView(position,convertView,parent) as TextView
                    item.setTextColor(0xFFFFFFFF.toInt());item.textSize=15f
                    item.setPadding(dp(12),dp(10),dp(12),dp(10));item.setBackgroundColor(0xFF252B52.toInt());return item
                }
                override fun getDropDownView(position:Int,convertView:android.view.View?,parent:android.view.ViewGroup?):android.view.View{
                    val item=super.getDropDownView(position,convertView,parent) as TextView
                    item.setTextColor(0xFFFFFFFF.toInt());item.textSize=15f
                    item.setPadding(dp(14),dp(13),dp(14),dp(13));item.setBackgroundColor(0xFF252B52.toInt());return item
                }
            }
            spinner.setBackgroundTintList(android.content.res.ColorStateList.valueOf(0xFFB8C7FF.toInt()))
            spinner.isEnabled=rows.isNotEmpty()
        }
        fillRoomLos(vipLosSpinner,availableUnits,true)
        fillRoomLos(vvipLosSpinner,availableUnits,false)
        val vipHeader=label("♛  PILIH PAKET LOS VIP ROOM",15f,0xFFFFC247.toInt(),true)
        vipHeader.setPadding(dp(10),dp(9),dp(10),dp(9));vipHeader.setBackgroundColor(0xFF332000.toInt())
        box.addView(vipHeader)
        box.addView(vipLosSpinner)
        box.addView(btn("▶ MULAI PAKET LOS VIP",0xFFFFA000.toInt()){
            val unit=availableUnits.getOrNull(vipLosSpinner.selectedItemPosition)
            if(unit==null)Toast.makeText(this,"Pilih paket LOS VIP dahulu",Toast.LENGTH_SHORT).show()
            else{
                val key="los_started_"+i+"_"+unit.id
                if(prefs.getLong(key,0L)>0L)Toast.makeText(this,"Paket LOS unit ini sudah berjalan",Toast.LENGTH_SHORT).show()
                else{
                    roomSpinner.setSelection(1)
                    prefs.edit().putLong(key,System.currentTimeMillis()).putString("los_room_"+i+"_"+unit.id,"VIP").apply()
                    send("/loss?ps="+URLEncoder.encode(unit.name,"UTF-8"))
                    Toast.makeText(this,"LOS VIP dimulai: "+unit.name,Toast.LENGTH_SHORT).show()
                }
            }
        })
        val vvipHeader=label("◇  PILIH PAKET LOS VVIP ROOM",15f,0xFFE2B8FF.toInt(),true)
        vvipHeader.setPadding(dp(10),dp(9),dp(10),dp(9));vvipHeader.setBackgroundColor(0xFF281044.toInt())
        box.addView(vvipHeader)
        box.addView(vvipLosSpinner)
        box.addView(btn("▶ MULAI PAKET LOS VVIP",0xFF8E24AA.toInt()){
            val unit=availableUnits.getOrNull(vvipLosSpinner.selectedItemPosition)
            if(unit==null)Toast.makeText(this,"Pilih paket LOS VVIP dahulu",Toast.LENGTH_SHORT).show()
            else{
                val key="los_started_"+i+"_"+unit.id
                if(prefs.getLong(key,0L)>0L)Toast.makeText(this,"Paket LOS unit ini sudah berjalan",Toast.LENGTH_SHORT).show()
                else{
                    roomSpinner.setSelection(2)
                    prefs.edit().putLong(key,System.currentTimeMillis()).putString("los_room_"+i+"_"+unit.id,"VVIP").apply()
                    send("/loss?ps="+URLEncoder.encode(unit.name,"UTF-8"))
                    Toast.makeText(this,"LOS VVIP dimulai: "+unit.name,Toast.LENGTH_SHORT).show()
                }
            }
        })
'''
if tv_marker not in s:
    raise SystemExit("TV LOS button insertion point not found in MainActivity")
if 'PILIH PAKET LOS VIP ROOM' not in s:
    s=s.replace(tv_marker,tv_insert+tv_marker,1)


# Owner setting: message/sambutan duration on TV, default 15 seconds.
if 'private fun welcomeSettings()' in s:
    s=s.replace(
        'val message=field("Pesan sambutan di TV",prefs.getString("tv_welcome_message","SELAMAT BERMAIN DI DS GAME")?:"")',
        'val message=field("Pesan sambutan di TV",prefs.getString("tv_welcome_message","SELAMAT BERMAIN DI DS GAME")?:"")\n        val duration=field("Durasi tampil di TV (detik)",prefs.getInt("tv_message_duration_seconds",15).toString(),true)',
        1
    )
    s=s.replace(
        'val box=dialogColumn();box.addView(enabled);gap(box,8);box.addView(message)',
        'val box=dialogColumn();box.addView(enabled);gap(box,8);box.addView(message);gap(box,8);box.addView(label("Durasi standar 15 detik. Pesan akan hilang otomatis setelah durasi ini.",11f,muted));box.addView(duration)',
        1
    )
    s=s.replace(
        'putString("tv_welcome_message",message.text.toString()).apply()',
        'putString("tv_welcome_message",message.text.toString()).putInt("tv_message_duration_seconds",(duration.text.toString().toIntOrNull()?:15).coerceIn(1,600)).apply()',
        1
    )
# Append configured duration to welcome message sends and manual message send actions.
s=s.replace('send("/text?text="+URLEncoder.encode(welcome,"UTF-8"))',
            'send("/text?text="+URLEncoder.encode(welcome,"UTF-8")+"&seconds="+prefs.getInt("tv_message_duration_seconds",15))')
s=s.replace('send("/text?text="+URLEncoder.encode(msg.text.toString(),"UTF-8"))',
            'send("/text?text="+URLEncoder.encode(msg.text.toString(),"UTF-8")+"&seconds="+prefs.getInt("tv_message_duration_seconds",15))')
# Apply the same setting to broadcast messages.
s=s.replace('"/text?text="+URLEncoder.encode(value,"UTF-8"))',
            '"/text?text="+URLEncoder.encode(value,"UTF-8")+"&seconds="+prefs.getInt("tv_message_duration_seconds",15))')

# TV-side expiry: message expires independently of rental timer.
# The source TV server is patched by the earlier UI/F&B script, so add TTL support
# at the exact route/overlay replacement points used by that script.
tv = root / "tvserver/src/main/java/id/dsgame/tvserver/TvServerService.kt"
t = tv.read_text(encoding="utf-8")
if '@Volatile private var messageExpiresAt' not in t:
    t=t.replace('@Volatile private var message = ""',
                '@Volatile private var message = ""\n    @Volatile private var messageExpiresAt = 0L',1)
# Add a /text route before the /start route. This is the server's actual dispatch structure.
t=t.replace('''                                when {
                                    path.startsWith("/start?") -> {''',
'''                                when {
                                    path.startsWith("/text?") -> {
                                        message = java.net.URLDecoder.decode(path.substringAfter("text=").substringBefore("&"), "UTF-8")
                                        val seconds = path.substringAfter("seconds=", "15").substringBefore("&").toLongOrNull() ?: 15L
                                        messageExpiresAt = System.currentTimeMillis() + seconds.coerceIn(1L, 600L) * 1000L
                                    }
                                    path == "/clear" -> { message = ""; messageExpiresAt = 0L }
                                    path.startsWith("/start?") -> {''',1)
# Add expiry check where the overlay decides whether it should be displayed.
t=t.replace('''        val shouldShow = black || lossMode || (endAt > 0 && (showRemaining || remaining <= 5 * 60 * 1000L)) || message.isNotBlank()''',
'''        if (messageExpiresAt > 0L && System.currentTimeMillis() >= messageExpiresAt) {
            message = ""
            messageExpiresAt = 0L
        }
        val shouldShow = black || lossMode || (endAt > 0 && (showRemaining || remaining <= 5 * 60 * 1000L)) || message.isNotBlank()''',1)
tv.write_text(t,encoding="utf-8")

p.write_text(s,encoding="utf-8")
print("DS BILING Reguler/VIP room pricing patch applied")
