from pathlib import Path

# OcularManager extends AbsAdbConnectionManager, but the bundled OcularManager
# does not define setApi(), setTimeout(), or setThrowOnUnauthorised(). Calling
# these nonexistent methods raises NoSuchMethodError (an Error, not caught by
# the existing Exception handler) and can terminate the app on Connect.
adb = Path("apktool-decoded/smali_classes4/dev/delta/quest/AdbManager.smali")
s = adb.read_text()

unsupported = [
    "    invoke-virtual {v2, v3}, Ldev/delta/quest/AdbManager$OcularManager;->setApi(I)V\n",
    "    invoke-virtual {v2, v4, v5, v3}, Ldev/delta/quest/AdbManager$OcularManager;->setTimeout(JLjava/util/concurrent/TimeUnit;)V\n",
    "    invoke-virtual {v2, v3}, Ldev/delta/quest/AdbManager$OcularManager;->setThrowOnUnauthorised(Z)V\n",
]
for instruction in unsupported:
    count = s.count(instruction)
    if count != 1:
        raise SystemExit(
            "Expected exactly one unsupported OcularManager call, found "
            + str(count) + ": " + instruction.strip()
        )
    s = s.replace(instruction, "")

required = [
    "->setHostAddress(Ljava/lang/String;)V",
    "->pair(Ljava/lang/String;ILjava/lang/String;)Z",
    "->connect(Ljava/lang/String;I)Z",
    "->openStream(Ljava/lang/String;)Lio/github/muntashirakon/adb/AdbStream;",
]
missing = [signature for signature in required if signature not in s]
if missing:
    raise SystemExit("ADB backend signatures missing: " + ", ".join(missing))

for forbidden in ("->setApi(I)V", "->setTimeout(JLjava/util/concurrent/TimeUnit;)V",
                  "->setThrowOnUnauthorised(Z)V", "->autoConnect(",
                  "->getHostAddress()Ljava/lang/String;"):
    if forbidden in s:
        raise SystemExit("Unsupported ADB call remains: " + forbidden)

adb.write_text(s)
print("Removed three nonexistent OcularManager calls that could crash Connect; retained supported ADB pairing/connect flow.")
