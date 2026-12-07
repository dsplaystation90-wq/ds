from pathlib import Path
import re,sys
p=Path(sys.argv[1])/"remote/src/main/java/id/dsgame/remote/MainActivity.kt"
s=p.read_text(encoding="utf-8")
patterns=[
 r"private data class PsSale.*",
 r"private data class FnbSale.*",
 r"private fun recordPsSession\(.*?(?=\n    private fun |\Z)",
 r"private fun checkoutFnbCart\(\).*?(?=\n    private fun |\Z)",
 r"private fun cashExpected\(\).*?(?=\n    private fun |\Z)",
 r"private fun cashCloseReview\(\).*?(?=\n    private fun |\Z)",
 r"private fun tvControl\(.*?(?=\n    private fun |\Z)",
 r"private fun settings.*?(?=\n    private fun |\Z)",
 r"private fun reportsPage\(\).*?(?=\n    private fun |\Z)",
]
for pat in patterns:
 print("\\n===== "+pat+" =====")
 found=list(re.finditer(pat,s,re.S|re.I))
 if found:
  for m in found[:2]: print(m.group(0)[:9000])
 else: print("NOT FOUND")
print("\\n===== UI MENU DISPATCH / PAYMENT-RELATED REFERENCES =====")
for term in ["recordPsSession(","checkoutFnbCart()","setItems(","cashExpected()","cashCloseReview()","closeShiftFinalize()","fnbCartTv","receiptRows"]:
 print("\\n-- "+term)
 for m in list(re.finditer(re.escape(term),s))[:10]:
  print(s[max(0,m.start()-350):min(len(s),m.start()+900)])
