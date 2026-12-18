from pathlib import Path

# Preserve the APK's bundled ADB backend. An earlier experimental rewrite of
# connectBlocking() called APIs that do not exist on OcularManager
# (autoConnect/getHostAddress/setApi/setTimeout), which can terminate the app
# as soon as the user submits the pairing dialog. The stock implementation
# already performs setHostAddress(), optional pair(), connect(), and shell
# startup using the bundled AbsAdbConnectionManager API.
adb = Path("apktool-decoded/smali_classes4/dev/delta/quest/AdbManager.smali")
s = adb.read_text()

required = [
    "->setHostAddress(Ljava/lang/String;)V",
    "->pair(Ljava/lang/String;ILjava/lang/String;)Z",
    "->connect(Ljava/lang/String;I)Z",
    "->openStream(Ljava/lang/String;)Lio/github/muntashirakon/adb/AdbStream;",
]
missing = [signature for signature in required if signature not in s]
if missing:
    raise SystemExit(
        "Bundled ADB backend does not match the verified stock implementation; "
        "refusing to apply an unverified connection rewrite: " + ", ".join(missing)
    )

for forbidden in ("->autoConnect(", "->getHostAddress()Ljava/lang/String;"):
    if forbidden in s:
        raise SystemExit("Unexpected experimental ADB call remains: " + forbidden)

print("Preserved verified stock ADB connection implementation; no unsupported backend calls added.")
