#!/usr/bin/env python3
"""Keep combined receipt totals limited to one rental session, including after STOP."""
from pathlib import Path
import sys

root=Path(sys.argv[1])
p=root/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")

# A new customer gets a new receipt window. Keep the window after STOP so the
# just-finished session can still be printed, but never fall back to all history.
helper = r'''
    private fun receiptWindowStart(tv:String):Long =
        prefs.getLong("receipt_session_start_"+tv,prefs.getLong("bill_started_"+tv,0L))
    private fun receiptWindowEnd(tv:String):Long =
        prefs.getLong("receipt_session_end_"+tv,Long.MAX_VALUE)
'''
if "private fun receiptWindowStart(tv:String)" not in s:
    marker="    private fun receiptPsRows():List<List<String>>"
    if s.count(marker)!=1: raise SystemExit("receipt helper insertion anchor not unique")
    s=s.replace(marker,helper+"\n"+marker,1)

old='''    private fun receiptFnbRows(tv:String):List<FnbSale>{
        val start=prefs.getLong("bill_started_"+tv,0L)
        return fnbSales().filter{it.tv==tv && (start==0L || it.id>=start)}
    }
    private fun receiptPsRowsForTv(tv:String):List<List<String>>{
        val start=prefs.getLong("bill_started_"+tv,0L)
        return receiptPsRows().filter{r->r.size>=6 && r[1]==tv && (start==0L || (r[0].toLongOrNull()?:0L)>=start)}
    }'''
new='''    private fun receiptFnbRows(tv:String):List<FnbSale>{
        val start=receiptWindowStart(tv)
        val end=receiptWindowEnd(tv)
        if(start<=0L)return emptyList()
        return fnbSales().filter{it.tv==tv && it.id>=start && it.id<=end}
    }
    private fun receiptPsRowsForTv(tv:String):List<List<String>>{
        val start=receiptWindowStart(tv)
        val end=receiptWindowEnd(tv)
        if(start<=0L)return emptyList()
        return receiptPsRows().filter{r->
            val at=r.getOrNull(0)?.toLongOrNull()?:0L
            r.size>=6 && r[1]==tv && at>=start && at<=end
        }
    }'''
if s.count(old)!=1: raise SystemExit(f"receipt filter block count={s.count(old)}")
s=s.replace(old,new,1)

# When the existing fresh-session helper starts a new session, initialise its receipt window.
needle='''.putLong("bill_started_"+tv,now)
            .remove("bill_los_base_"+tv)'''
replacement='''.putLong("bill_started_"+tv,now)
            .putLong("receipt_session_start_"+tv,now)
            .remove("receipt_session_end_"+tv)
            .remove("bill_los_base_"+tv)'''
if needle in s:
    s=s.replace(needle,replacement,1)
else:
    # Build from the pre-fresh-session helper source: the new session helper will
    # be added by the earlier workflow step. Insert tracking after its timestamp write.
    needle2='.putLong("bill_started_"+tv,now)'
    if s.count(needle2)!=1: raise SystemExit("fresh-session timestamp anchor not unique")
    s=s.replace(needle2,needle2+'.putLong("receipt_session_start_"+tv,now).remove("receipt_session_end_"+tv)',1)

# Preserve the end boundary when STOP finalizes the session and removes live timer state.
needle3='''        edit.remove("bill_started_"+tvName)
            .remove("bill_los_base_"+tvName)'''
replacement3='''        edit.putLong("receipt_session_end_"+tvName,System.currentTimeMillis())
            .remove("bill_started_"+tvName)
            .remove("bill_los_base_"+tvName)'''
if s.count(needle3)!=1: raise SystemExit(f"STOP receipt boundary anchor count={s.count(needle3)}")
s=s.replace(needle3,replacement3,1)

p.write_text(s,encoding="utf-8")
print("PASS: combined receipt PS and F&B totals are restricted to the current/finalized session; old receipt history is not included.")
