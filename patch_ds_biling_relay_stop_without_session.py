#!/usr/bin/env python3
"""Allow ESP32 relay STOP even when HP has no local billing session."""
from pathlib import Path
import sys

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('.')
p = root / 'remote/src/main/java/id/dsgame/remote/MainActivity.kt'
if not p.exists():
    raise SystemExit(f'SOURCE NOT FOUND: {p}')
s = p.read_text(encoding='utf-8')
start = s.find('    private fun relayStop(id:Int){')
if start < 0:
    raise SystemExit('PATCH FAILED: relayStop(id:Int) not found')
end = s.find('\n    private val relayRefreshHandler', start)
if end < 0:
    raise SystemExit('PATCH FAILED: relayStop end marker not found')
old = s[start:end]
if 'MATIKAN RELAY TANPA TAGIHAN' in old:
    print('Already patched: relayStop supports STOP without local session.')
    raise SystemExit(0)
new = '''    private fun relayStop(id:Int){
        val st=prefs.getLong(relayKey(id,"start"),0L)
        if(st<=0L){
            AlertDialog.Builder(this)
                .setTitle("MATIKAN RELAY • "+relayTvName(id))
                .setMessage("Tidak ada sesi aktif yang tercatat di HP. Perintah STOP tetap akan dikirim ke ESP32 untuk mematikan relay. Tidak ada tagihan atau struk yang dibuat.")
                .setPositiveButton("MATIKAN RELAY TANPA TAGIHAN"){_,_->
                    relayCommand("/api/timer/stop",org.json.JSONObject().put("relay",id)){
                        prefs.edit()
                            .remove(relayKey(id,"start"))
                            .remove(relayKey(id,"mode"))
                            .remove(relayKey(id,"rate"))
                            .remove(relayKey(id,"fixed"))
                            .remove(relayKey(id,"unit_id"))
                            .remove(relayKey(id,"unit_name"))
                            .apply()
                        relayLoadStatus()
                        Toast.makeText(this@MainActivity,"Relay berhasil dimatikan. Tidak ada tagihan dibuat.",Toast.LENGTH_LONG).show()
                    }
                }
                .setNegativeButton("BATAL",null)
                .show()
            return
        }
        val mode=prefs.getString(relayKey(id,"mode"),"LOS")?:"LOS"
        val amount=relayAmount(id)
        val f=relayFnbTotal(id,st)
        AlertDialog.Builder(this).setTitle("STOP • "+relayTvName(id)).setMessage("Total TV: Rp"+rupiah(amount)+"\\nTotal FNB: Rp"+rupiah(f)+"\\nTotal semua: Rp"+rupiah(amount+f)+"\\n\\nMatikan relay?").setPositiveButton("STOP & MATIKAN"){_,_->
            relayCommand("/api/timer/stop",org.json.JSONObject().put("relay",id)){
                val end=System.currentTimeMillis()
                saveRelaySale(id,mode,st,end,amount)
                val sale=relaySales().lastOrNull{it.relay==id&&it.end==end}
                relayLoadStatus()
                if(sale!=null)showReceiptEditor(relayReceipt(sale))
            }
        }.setNegativeButton("BATAL",null).show()
    }
'''
s = s[:start] + new + s[end:]
p.write_text(s, encoding='utf-8')
print('PATCH OK: STOP always reaches ESP32 when local session record is missing; no sale is created in that branch.')
