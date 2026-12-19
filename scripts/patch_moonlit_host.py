from pathlib import Path

# Start from the original Moonlit APK and change only the requested host
# literal. No UI, ADB-flow, performance, or controller patches are applied.
root = Path("apktool-decoded")
old = "127.0.0.1"
new = "0.0.0.0"
changed = []
total = 0

for path in root.glob("smali*/**/*.smali"):
    source = path.read_text()
    count = source.count(old)
    if count:
        path.write_text(source.replace(old, new))
        changed.append(str(path))
        total += count

if total == 0:
    raise SystemExit("No 127.0.0.1 literals found; refusing to build.")

remaining = [str(p) for p in root.glob("smali*/**/*.smali") if old in p.read_text()]
if remaining:
    raise SystemExit("Unchanged 127.0.0.1 literals remain: " + ", ".join(remaining))

print(f"Changed {total} literal occurrences to {new} across {len(changed)} files.")
for path in changed:
    print(path)
