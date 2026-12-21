#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1])
p = root / "remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s = p.read_text(encoding="utf-8")

def replace_once(old, new, label):
    global s
    n = s.count(old)
    if n != 1:
        raise SystemExit(f"{label}: expected 1 exact match, found {n}; no APK should be built from a partial patch")
    s = s.replace(old, new, 1)

# Resolve the user-facing TV name from the saved TV-to-relay mapping.
anchor = '    private fun relaySettings(){if(role!="Owner")return'
helper = '    private fun relayTvName(id:Int)=relayUnitFor(id)?.name?.takeIf{it.isNotBlank()} ?: ("TV REGULER "+id)\n    private fun relaySourceLabel(value:String):String { val prefix="BILING TV REGULER #"; if(!value.startsWith(prefix))return value; val id=value.removePrefix(prefix).toIntOrNull()?:return value; return "BILING "+relayTvName(id) }\n'
replace_once(anchor, helper + anchor, "insert TV name helper")

# Sort rendered cards by configured TV unit order, not ESP32 channel order.
old_loop = '        for(i in 0 until relays.length()){val r=relays.optJSONObject(i)?:continue;val id=r.optInt("id");if(id !in 1..8)continue;'
new_loop = '        val tvOrder=relayUnits().mapIndexed{index,unit->unit.relay to index}.toMap()\n        val relayRows=(0 until relays.length()).mapNotNull{relays.optJSONObject(it)}.sortedBy{tvOrder[it.optInt("id")]?:Int.MAX_VALUE}\n        for(r in relayRows){val id=r.optInt("id");if(id !in 1..8)continue;'
replace_once(old_loop, new_loop, "sort TV cards")

# Keep the numeric relay ID in API commands and storage, but show the TV name to staff.
replace_once('setTitle("MULAI TV "+id)', 'setTitle("MULAI "+relayTvName(id))', "start dialog title")
replace_once('setTitle("ATUR WAKTU • TV "+id)', 'setTitle("ATUR WAKTU • "+relayTvName(id))', "add-time dialog title")
replace_once('setTitle("FNB • TV "+id)', 'setTitle("FNB • "+relayTvName(id))', "FNB dialog title")
replace_once('label("TV "+id+" • "+mode,15f,cyan,true)', 'label(relayTvName(id)+" • "+mode,15f,cyan,true)', "bill dialog label")
replace_once('setTitle("STOP • TV "+id)', 'setTitle("STOP • "+relayTvName(id))', "stop dialog title")


# Convert the internal relay reference into the configured TV name in F&B history and receipts.
replace_once('appendLine("TV / Tagihan: "+b.tv)', 'appendLine("TV / Tagihan: "+relaySourceLabel(b.tv))', "payment receipt TV label")
replace_once('"PENJUALAN F&B • "+first.tv', '"PENJUALAN F&B • "+relaySourceLabel(first.tv)', "transaction history F&B TV label")
replace_once('label("PESANAN • "+first.tv,14f,white,true)', 'label("PESANAN • "+relaySourceLabel(first.tv),14f,white,true)', "F&B history TV label")
replace_once('appendLine("TV: ${first.tv}")', 'appendLine("TV: "+relaySourceLabel(first.tv))', "F&B receipt TV label")

# Receipts and PS reports display the configured TV name; old records remain readable.
replace_once('appendLine("TV "+s.relay+" • "+s.unit.ifBlank{"Belum dipilih"}+" • "+s.mode)', 'appendLine(s.unit.ifBlank{"TV REGULER "+s.relay}+" • "+s.mode)', "receipt TV label")
replace_once('appendLine("TV REGULER "+it.relay+" • "+it.unit+" • "+it.mode+" • "+it.minutes+" menit • Rp"+rupiah(it.amount)+" • "+it.employee)', 'appendLine(it.unit.ifBlank{"TV REGULER "+it.relay}+" • "+it.mode+" • "+it.minutes+" menit • Rp"+rupiah(it.amount)+" • "+it.employee)', "PS report TV label")

p.write_text(s, encoding="utf-8")
print("PASS: cards sorted by TV unit; dialogs, receipts and PS report use TV names; relay IDs/GPIO untouched.")
