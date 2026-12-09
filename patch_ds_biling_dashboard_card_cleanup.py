#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1])
p = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text(encoding="utf-8")

# The earlier dashboard patches inserted the same connection and billing
# information twice. Keep one status, one timer, and one set of totals.
duplicate = '''            info.addView(btn("CEK TAGIHAN",green){showTvBillDialog(i)})
            val connection=label(if(ip.isBlank())"● IP belum diisi" else "● Memeriksa koneksi...",12f,yellow,true);info.addView(connection);if(ip.isNotBlank())checkTvConnection(ip,ports().getOrElse(i){"8765"},connection);            val timerLabel=label(timerDisplay(i),16f,white,true)'''
clean = '''            val timerLabel=label(timerDisplay(i),18f,white,true)'''
if duplicate in s:
    s = s.replace(duplicate, clean, 1)
elif 'val timerLabel=label(timerDisplay(i),18f,white,true)' not in s:
    raise SystemExit("Could not locate duplicate TV connection/status block")

duplicate_totals = '''            val tvName=names().getOrElse(i){"TV"};val totals=tvBillTotals(tvName)
            info.addView(label("TOTAL PS: Rp"+rupiah(totals.first),12f,white,true))
            info.addView(label("TOTAL FNB: Rp"+rupiah(totals.second),12f,white,true))
            info.addView(label("TOTAL TAGIHAN: Rp"+rupiah(totals.third),16f,green,true))
'''
if duplicate_totals in s:
    s = s.replace(duplicate_totals, "", 1)
elif 'val tvName=names().getOrElse(i){"TV"};val totals=tvBillTotals(tvName)' in s:
    raise SystemExit("TV card duplicate totals block did not match expected source")

duplicate_stop = '''            actions.addView(btn("■ STOP RENTAL",red){
                updateLocalTimer(i,"/stop")
                val stopHost=ips().getOrElse(i){""};val stopPort=ports().getOrElse(i){"8765"}
                if(stopHost.isNotBlank())thread{try{val stop=(URL("http://$stopHost:$stopPort/stop").openConnection() as HttpURLConnection).apply{connectTimeout=4000;readTimeout=4000};stop.responseCode;stop.disconnect()}catch(_:Exception){}}
                Toast.makeText(this,"Timer dihentikan. TV dikembalikan ke kondisi normal.",Toast.LENGTH_LONG).show()
            })
'''
if duplicate_stop in s:
    s = s.replace(duplicate_stop, "", 1)
elif s.count('actions.addView(btn("■ STOP RENTAL",red)') > 1:
    raise SystemExit("Could not identify duplicate STOP RENTAL action safely")

# Give the room/package selector a clear instruction before the hourly choices.
anchor = '''        box.addView(label("JENIS RUANGAN TV INI",14f,cyan,true))
        box.addView(roomSpinner)

        if(assigned.isEmpty()'''
replacement = '''        box.addView(label("JENIS RUANGAN TV INI",14f,cyan,true))
        box.addView(roomSpinner)
        box.addView(label("PILIH VIP / VVIP DI ATAS UNTUK MENAMPILKAN TARIF PER JAM SESUAI JENIS RUANGAN.",11f,yellow,true))

        if(assigned.isEmpty()'''
if anchor in s:
    s = s.replace(anchor, replacement, 1)
elif 'PILIH VIP / VVIP DI ATAS UNTUK MENAMPILKAN TARIF PER JAM' not in s:
    raise SystemExit("Could not locate room selector in MENU TV")

p.write_text(s, encoding="utf-8")
print("Cleaned TV cards: one connection status, one timer, one billing summary, one STOP RENTAL; clarified VIP/VVIP hourly selection.")
