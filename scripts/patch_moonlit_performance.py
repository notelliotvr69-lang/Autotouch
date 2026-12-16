from pathlib import Path
import re

root = Path("apktool-decoded/smali_classes4/dev/delta/quest")

# Starfield currently invalidates a software-rendered view every 24 ms.
# Cap it at 20 updates/sec to reduce continuous UI-thread drawing pressure.
star = root / "StarfieldView.smali"
s = star.read_text()
pat = re.compile(r"(?ms)(\.method[^\n]*\brun\(\)V.*?)(?=^\.end method)")
m = pat.search(s)
if not m:
    raise SystemExit("Could not locate StarfieldView tick runnable")
body = m.group(1)
body2, n = re.subn(r"(postDelayed\(Ljava/lang/Runnable;J\)Z?\n(?:\s*move-result[^\n]*\n)?)(?!)", r"\1", body, count=0)
# Patch the 24 ms constant used by this runnable (0x18 -> 0x32).
body2, n = re.subn(r"(const-wide/16\s+v\d+,\s*)0x18", r"\g<1>0x32", body, count=1)
if n != 1:
    raise SystemExit(f"Expected one 24 ms starfield tick, found {n}")
s = s[:m.start(1)] + body2 + s[m.end(1):]
star.write_text(s)

# RGB cycling previously reapplied the complete recursive theme every 80 ms.
# That rebuilds backgrounds and walks the entire view tree on the main thread.
# Keep the effect, but throttle the full theme update to twice per second.
rgb = root / "MainActivity$44.smali"
s = rgb.read_text()
m = re.search(r"(?ms)(\.method[^\n]*\brun\(\)V.*?)(?=^\.end method)", s)
if not m:
    raise SystemExit("Could not locate RGB cycler runnable")
body = m.group(1)
body2, n = re.subn(r"(const-wide/16\s+v\d+,\s*)0x50", r"\g<1>0x1f4", body, count=1)
if n != 1:
    raise SystemExit(f"Expected one 80 ms RGB interval, found {n}")
s = s[:m.start(1)] + body2 + s[m.end(1):]
rgb.write_text(s)
print("Performance patch applied: starfield 24→50 ms; RGB full-theme rebuild 80→500 ms.")
