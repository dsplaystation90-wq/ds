#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("project/DS_GAME_RENTAL_SYSTEM_V1")
tvserver = root / "tvserver/src/main/java/id/dsgame/tvserver/TvServerService.kt"
if not tvserver.exists():
    raise SystemExit(f"TV server source not found: {tvserver}")

source = tvserver.read_text(encoding="utf-8")
old = "val shouldShow = black || lossMode || (endAt > 0 && (showRemaining || remaining <= 5 * 60 * 1000L)) || message.isNotBlank()"
new = "val shouldShow = black || message.isNotBlank()"
count = source.count(old)
if count == 0:
    if new in source:
        print("TV timer overlay already disabled for all rental modes")
        raise SystemExit(0)
    raise SystemExit("Expected TV overlay condition not found; refusing unsafe patch")
if count != 1:
    raise SystemExit(f"Expected one TV overlay condition, found {count}; refusing unsafe patch")

source = source.replace(old, new, 1)
tvserver.write_text(source, encoding="utf-8")
print("Disabled all TV rental duration overlays; timer state and expiry black screen remain active")
