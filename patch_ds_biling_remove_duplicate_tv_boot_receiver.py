#!/usr/bin/env python3
"""Remove the obsolete duplicate boot receiver; keep the persistent TvBootReceiver."""
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("project/DS_GAME_RENTAL_SYSTEM_V1")
manifest = root / "tvserver/src/main/AndroidManifest.xml"
if not manifest.exists():
    raise SystemExit("FAIL: TV AndroidManifest.xml not found")

text = manifest.read_text(encoding="utf-8")
pattern = re.compile(
    r'^[ \t]*<receiver\\b(?=[^>]*android:name="(?:id\\.dsgame\\.tvserver\\.)?BootReceiver")[^>]*>.*?^[ \t]*</receiver>[ \t]*\\n?',
    re.MULTILINE | re.DOTALL,
)
text, removed = pattern.subn("", text)
if removed > 1:
    raise SystemExit(f"FAIL: found {removed} obsolete BootReceiver registrations; inspect manifest manually")
if removed == 0 and re.search(r'<receiver\\b[^>]*android:name="(?:id\\.dsgame\\.tvserver\\.)?BootReceiver"', text):
    raise SystemExit("FAIL: obsolete BootReceiver registration detected but could not safely remove")

# The newer receiver is the only receiver that restores the saved TV name and starts the service.
if text.count('android:name=".TvBootReceiver"') != 1:
    raise SystemExit("FAIL: expected exactly one .TvBootReceiver registration")
start = text.find('android:name=".TvBootReceiver"')
end = text.find("</receiver>", start)
if end < 0:
    raise SystemExit("FAIL: TvBootReceiver block is not closed")
block = text[start:end]
for action in (
    "android.intent.action.BOOT_COMPLETED",
    "android.intent.action.MY_PACKAGE_REPLACED",
    "android.intent.action.QUICKBOOT_POWERON",
):
    if action not in block:
        raise SystemExit("FAIL: TvBootReceiver missing " + action)

ET.fromstring(text)
manifest.write_text(text, encoding="utf-8")
print(f"PASS: removed {removed} duplicate BootReceiver registration(s); one TvBootReceiver remains; manifest XML is valid.")
