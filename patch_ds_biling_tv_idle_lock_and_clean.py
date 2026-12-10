#!/usr/bin/env python3
from pathlib import Path
import re,sys

root=Path(sys.argv[1])
remote=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
tv=root/"tvserver/src/main/java/id/dsgame/tvserver/TvServerService.kt"
r=remote.read_text(encoding="utf-8")
t=tv.read_text(encoding="utf-8")

# Owner-only master switch. Default is ON; all TVs receive the selected state.
if 'panel("Kunci TV Otomatis"' not in r:
    anchor='''        panel("Kontrol Tampilan TV","Atur pesan saat rental dimulai, layar Sleep, serta pengiriman pesan atau gambar ke TV.",listOf'''
    if anchor not in r: raise SystemExit("Owner TV settings panel anchor missing")
    r=r.replace(anchor,'''        panel("Kunci TV Otomatis","Jika TV tidak memiliki rental aktif selama 10 menit, layar menjadi hitam dan menampilkan BAYAR DULU DI KASIR. Hanya Owner yang dapat mengaktifkan atau menonaktifkan fitur ini.",listOf("ATUR KUNCI TV OTOMATIS" to {tvIdleLockSettings()}))
'''+anchor,1)

method=r'''
    private fun tvIdleLockSettings(){
        if(role!="Owner")return
        val enabled=prefs.getBoolean("tv_idle_lock_enabled",true)
        AlertDialog.Builder(this).setTitle("KUNCI TV OTOMATIS")
            .setMessage("Status saat ini: "+(if(enabled)"AKTIF" else "NONAKTIF")+"\n\nJika tidak ada timer rental aktif selama 10 menit, TV akan blank hitam dengan tulisan BAYAR DULU DI KASIR. Tombol BERSIHKAN memberi waktu persiapan 10 menit tanpa memulai rental.")
            .setPositiveButton(if(enabled)"MATIKAN" else "AKTIFKAN"){_,_->
                val next=!enabled
                prefs.edit().putBoolean("tv_idle_lock_enabled",next).apply()
                names().indices.forEach{i->sendSessionCommand(i,"/idlelock?enabled="+if(next)"1" else "0")}
                Toast.makeText(this,if(next)"Kunci TV otomatis diaktifkan untuk semua TV" else "Kunci TV otomatis dimatikan untuk semua TV",Toast.LENGTH_LONG).show()
            }
            .setNeutralButton("TUTUP",null).show()
    }
'''
if "private fun tvIdleLockSettings()" not in r:
    marker="    private fun tvControl(i:Int){"
    if marker not in r: raise SystemExit("TV control insertion point missing")
    r=r.replace(marker,method+"\n"+marker,1)

# BERSIHKAN is available to Owner and employees inside each TV's control menu.
if 'btn("BERSIHKAN • 10 MENIT"' not in r:
    anchor='''        box.addView(btn("HAPUS GAMBAR TV",panel){send("/clearimage")})'''
    if anchor not in r: raise SystemExit("TV control clear-image button anchor missing")
    r=r.replace(anchor,anchor+'''
        box.addView(btn("BERSIHKAN • 10 MENIT",green){
            AlertDialog.Builder(this).setTitle("BERSIHKAN • "+tvName)
                .setMessage("TV akan tampil normal selama 10 menit agar karyawan dapat menyalakan dan mengatur PS. Tidak memulai timer rental dan tidak mengubah tagihan. Setelah 10 menit, TV kembali terkunci jika Kunci TV Otomatis aktif.")
                .setNegativeButton("BATAL",null)
                .setPositiveButton("BERSIHKAN SEKARANG"){_,_->send("/setup10"){
                    Toast.makeText(this,tvName+" normal selama 10 menit",Toast.LENGTH_LONG).show()
                }}.show()
        })''',1)

# TV server persists the owner setting and idle/setup deadlines locally.
if "private var idleLockEnabled" not in t:
    lines=t.splitlines()
    anchor_index=next((i for i,line in enumerate(lines) if "setupUntil" in line),None)
    if anchor_index is None:
        anchor_index=next((i for i,line in enumerate(lines) if "showRemaining" in line),None)
    if anchor_index is None:
        anchor_index=next((i for i,line in enumerate(lines) if "timerPrefs" in line),None)
    if anchor_index is None: raise SystemExit("TV idle state insertion point missing")
    extra=[]
    for declaration in [
        '    @Volatile private var setupUntil: Long = 0L',
        '    @Volatile private var sessionEnded: Boolean = false',
        '    @Volatile private var idleLockEnabled: Boolean = true',
        '    @Volatile private var idleSince: Long = 0L',
        '    @Volatile private var autoLocked: Boolean = false'
    ]:
        name=declaration.split("var ",1)[1].split(":",1)[0]
        if "var "+name not in t: extra.append(declaration)
    if extra:
        lines[anchor_index+1:anchor_index+1]=extra
        t="\n".join(lines)+"\n"

if 'timerPrefs.getBoolean("idleLockEnabled"' not in t:
    anchor='''        endAt = timerPrefs.getLong("endAt", 0L)'''
    if anchor not in t: raise SystemExit("TV timer preference restore anchor missing")
    t=t.replace(anchor,anchor+'''
        idleLockEnabled = timerPrefs.getBoolean("idleLockEnabled", true)
        idleSince = timerPrefs.getLong("idleSince", System.currentTimeMillis())
        setupUntil = timerPrefs.getLong("setupUntil", 0L)
        autoLocked = timerPrefs.getBoolean("autoLocked", false)''',1)

# Save idle lock and temporary setup state with the existing timer state.
old='''try { timerPrefs.edit().putLong("endAt", endAt).putLong("pausedRemaining", pausedRemaining).putBoolean("black", black).apply() } catch (_: Exception) {}'''
new='''try { timerPrefs.edit().putLong("endAt", endAt).putLong("pausedRemaining", pausedRemaining)
            .putBoolean("black", black).putBoolean("idleLockEnabled", idleLockEnabled)
            .putLong("idleSince", idleSince).putLong("setupUntil", setupUntil)
            .putBoolean("autoLocked", autoLocked).apply() } catch (_: Exception) {}'''
if old in t:t=t.replace(old,new,1)
elif "putBoolean(\"idleLockEnabled\", idleLockEnabled)" not in t: raise SystemExit("TV timer state persistence anchor missing")

# A LOS rental has no fixed deadline, so mirror its active state explicitly.
if 'path == "/losactive"' not in t:
    matches=list(re.finditer(r'(?m)^(\s*)path\s*==\s*"/(?:endsession|stop)"\s*->',t))
    if not matches: matches=list(re.finditer(r'(?m)^(\s*)path\.startsWith\("/start\?"\)\s*->',t))
    if not matches: raise SystemExit("TV LOS-active route insertion point missing")
    m=matches[0]; indent=m.group(1)
    route=indent+'''path == "/losactive" -> {
'''+indent+'''    lossMode = true; endAt = 0L; pausedRemaining = 0L; lossStart = System.currentTimeMillis()
'''+indent+'''    setupUntil = 0L; idleSince = 0L; autoLocked = false; sessionEnded = false
'''+indent+'''    black = false; message = ""
'''+indent+''' }
'''
    t=t[:m.start()]+route+t[m.start():]

# Owner command updates the TV's local persistent setting. Insert before a stable
# existing command branch because some server versions already contain /endsession.
if 'path.startsWith("/idlelock?")' not in t:
    matches=list(re.finditer(r'(?m)^(\s*)path\s*==\s*"/(?:endsession|stop)"\s*->',t))
    if not matches:
        matches=list(re.finditer(r'(?m)^(\s*)path\.startsWith\("/start\?"\)\s*->',t))
    if not matches: raise SystemExit("TV HTTP command insertion point missing")
    m=matches[0]; indent=m.group(1)
    route=indent+'''path.startsWith("/idlelock?") -> {
'''+indent+'''    idleLockEnabled = path.substringAfter("enabled=", "1").substringBefore("&") != "0"
'''+indent+'''    if (!idleLockEnabled && autoLocked) { autoLocked = false; black = false; message = "" }
'''+indent+'''    if (idleLockEnabled) idleSince = System.currentTimeMillis()
'''+indent+''' }
'''
    t=t[:m.start()]+route+t[m.start():]

# Add or update BERSIHKAN route independently of whether /endsession pre-existed.
setup_new='''path == "/setup10" -> {
                                            if (endAt <= System.currentTimeMillis() && !lossMode && pausedRemaining <= 0L) {
                                                val now = System.currentTimeMillis()
                                                setupUntil = now + 10L * 60L * 1000L
                                                idleSince = now; autoLocked = false
                                                black = false; message = ""; endAt = 0L; sessionEnded = false
                                            }
                                        }'''
if 'path == "/setup10"' not in t:
    matches=list(re.finditer(r'(?m)^(\s*)path\s*==\s*"/(?:endsession|stop)"\s*->',t))
    if not matches:
        matches=list(re.finditer(r'(?m)^(\s*)path\.startsWith\("/start\?"\)\s*->',t))
    if not matches: raise SystemExit("TV BERSIHKAN route insertion point missing")
    m=matches[0]; indent=m.group(1)
    t=t[:m.start()]+indent+setup_new.replace("\n","\n"+indent)+ "\n"+t[m.start():]
else:
    t=t.replace('if (sessionEnded) {','if (endAt <= System.currentTimeMillis() && !lossMode && pausedRemaining <= 0L) {',1)
    if 'setupUntil = now + 10L * 60L * 1000L' not in t:
        t=t.replace('setupUntil = System.currentTimeMillis() + 10L * 60L * 1000L','setupUntil = now + 10L * 60L * 1000L\n                                                idleSince = now; autoLocked = false',1)

# STOP RENTAL begins the no-rental idle period. BERSIHKAN can be used whenever
# no rental timer is running (not only after an explicit STOP RENTAL).
old='''                                        setupUntil = 0L; sessionEnded = true; black = true
                                        message = "RENTAL SELESAI\\nSILAKAN BERSIHKAN AREA\\nMATIKAN PS SECARA MANUAL"'''
new='''                                        setupUntil = 0L; sessionEnded = true; black = true
                                        idleSince = System.currentTimeMillis(); autoLocked = false
                                        message = "RENTAL SELESAI\\nSILAKAN BERSIHKAN AREA\\nMATIKAN PS SECARA MANUAL"'''
if old in t:
    t=t.replace(old,new,1)
elif 'idleSince = System.currentTimeMillis(); autoLocked = false' not in t:
    m=re.search(r'(?m)^(\s*)path\s*==\s*"/endsession"\s*->\s*\{',t)
    if m:
        t=t[:m.end()]+"\n"+m.group(1)+"    idleSince = System.currentTimeMillis(); autoLocked = false"+t[m.end():]
    elif 'sessionEnded = true' in t:
        t=t.replace('sessionEnded = true','sessionEnded = true; idleSince = System.currentTimeMillis(); autoLocked = false',1)

old='''                                    path == "/setup10" -> {
                                        if (sessionEnded) {
                                            setupUntil = System.currentTimeMillis() + 10L * 60L * 1000L
                                            black = false; message = ""; endAt = 0L
                                        }
                                    }'''
new='''                                    path == "/setup10" -> {
                                        if (endAt <= System.currentTimeMillis() && !lossMode && pausedRemaining <= 0L) {
                                            val now = System.currentTimeMillis()
                                            setupUntil = now + 10L * 60L * 1000L
                                            idleSince = now; autoLocked = false
                                            black = false; message = ""; endAt = 0L; sessionEnded = false
                                        }
                                    }'''
if old in t:t=t.replace(old,new,1)
elif 'setupUntil = now + 10L * 60L * 1000L' not in t: raise SystemExit("TV BERSIHKAN route anchor missing")

# A newly started hourly or LOS rental cancels any old setup/idle lock state.
for route in ['path.startsWith("/start?") -> {','path.startsWith("/loss") -> {']:
    if route in t:
        pos=t.find(route)+len(route)
        tail=t[pos:pos+250]
        if 'idleSince = 0L' not in tail:
            t=t[:pos]+'''
                                        setupUntil = 0L; idleSince = 0L; autoLocked = false; sessionEnded = false
'''+t[pos:]

# The idle period starts on boot if no session/setup is active. It is separate
# from rental billing and from the temporary 10-minute preparation window.
if 'idleLockEnabled && idleSince > 0L' not in t:
    anchor='''        val remaining = endAt - System.currentTimeMillis()'''
    if anchor not in t: raise SystemExit("TV overlay remaining-time anchor missing")
    idle=r'''        val nowForIdle = System.currentTimeMillis()
        val hasActiveRental = endAt > nowForIdle || lossMode || pausedRemaining > 0L
        if (hasActiveRental) {
            idleSince = 0L
        } else {
            if (idleSince <= 0L) idleSince = nowForIdle
            if (setupUntil > 0L && nowForIdle >= setupUntil) {
                setupUntil = 0L
                if (idleLockEnabled) {
                    black = true; message = "BAYAR DULU DI KASIR"; autoLocked = true
                }
            }
            if (idleLockEnabled && setupUntil <= 0L && nowForIdle - idleSince >= 10L * 60L * 1000L &&
                (!black || autoLocked || sessionEnded || message.isBlank() || message.contains("WAKTU HABIS"))) {
                black = true; message = "BAYAR DULU DI KASIR"; autoLocked = true
            }
        }
        saveTimerState()
'''
    t=t.replace(anchor,idle+anchor,1)

# Keep BERSIHKAN's deadline and automatic lock robust across service restarts.
t=t.replace('''setupUntil = 0L; sessionEnded = true; black = true''','''setupUntil = 0L; sessionEnded = true; black = true''',1)
tv.write_text(t,encoding="utf-8")
remote.write_text(r,encoding="utf-8")
print("Added Owner-only 10-minute idle lock setting and per-TV BERSIHKAN 10-minute preparation window.")
