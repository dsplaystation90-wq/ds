from pathlib import Path
import re,sys
p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")
terms=["data class PsSession","data class FnbSale","private fun dashboard()","private fun tvCard","private fun psSessions()","private fun fnbSales()","private fun start","private fun stop","private fun checkoutFnbCart","private fun productPage","private fun render()","private fun reportsPage()","private fun closeShift"]
for term in terms:
    print("\\n===== "+term+" =====")
    m=re.search(re.escape(term),s)
    if m: print(s[max(0,m.start()-250):min(len(s),m.start()+1800)])
    else: print("NOT FOUND")
print("\\n===== TV CARD / SESSION REFERENCES =====")
for pat in ["psSessions\\(","PSSESSION","PsSession\\(","amount","tvName","tvId"]:
    print("--",pat)
    for m in list(re.finditer(pat,s,re.I))[:8]: print(s[max(0,m.start()-120):m.start()+260].replace("\\n"," ")[:380])
