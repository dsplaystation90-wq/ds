#!/usr/bin/env python3
from pathlib import Path
import sys
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path("project/DS_GAME_RENTAL_SYSTEM_V1")
p=root/"tvserver/src/main/java/id/dsgame/tvserver/TvServerService.kt"
s=p.read_text(encoding="utf-8")
variants=[
"val shouldShow = black || lossMode || (endAt > 0 && (showRemaining || remaining <= 5 * 60 * 1000L)) || message.isNotBlank()",
"val shouldShow = sleepMode || imageBytes != null || black || lossMode || endAt > 0 || pausedRemaining > 0L || message.isNotBlank()",
"val shouldShow = sleepMode || imageBytes != null || black || endAt > 0 || pausedRemaining > 0L || message.isNotBlank()",
"val shouldShow = black || message.isNotBlank()"
]
new="val shouldShow = sleepMode || imageBytes != null || black || message.isNotBlank()"
if new in s:
 print("TV duration overlay already hidden"); raise SystemExit(0)
for old in variants:
 if old in s:
  s=s.replace(old,new,1);p.write_text(s,encoding="utf-8")
  print("Hidden timer overlays for hourly and LOS; expiry lock retained"); raise SystemExit(0)
raise SystemExit("TV overlay condition unknown; refusing unsafe change")
