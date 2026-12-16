from pathlib import Path
import re

root = Path("apktool-decoded")

# 1) Accept mDNS results for remote devices. The original implementation only
# accepted addresses assigned to this phone and tested whether the remote port
# could be bound locally, which rejects normal Quest ADB services.
mdns = root / "smali_classes4/io/github/muntashirakon/adb/android/AdbMdns.smali"
s = mdns.read_text()
pat = re.compile(r"(?ms)^\.method private onServiceResolved\(Landroid/net/nsd/NsdServiceInfo;\)V.*?^\.end method")
replacement = """.method private onServiceResolved(Landroid/net/nsd/NsdServiceInfo;)V
    .locals 3

    iget-boolean v0, p0, Lio/github/muntashirakon/adb/android/AdbMdns;->mRunning:Z
    if-eqz v0, :done

    invoke-virtual {p1}, Landroid/net/nsd/NsdServiceInfo;->getHost()Ljava/net/InetAddress;
    move-result-object v0
    if-eqz v0, :done

    invoke-virtual {p1}, Landroid/net/nsd/NsdServiceInfo;->getPort()I
    move-result v1
    if-lez v1, :done
    const v2, 0xffff
    if-gt v1, v2, :done

    invoke-virtual {p1}, Landroid/net/nsd/NsdServiceInfo;->getServiceName()Ljava/lang/String;
    move-result-object v2
    iput-object v2, p0, Lio/github/muntashirakon/adb/android/AdbMdns;->mServiceName:Ljava/lang/String;

    iget-object v2, p0, Lio/github/muntashirakon/adb/android/AdbMdns;->mAdbDaemonDiscoveredListener:Lio/github/muntashirakon/adb/android/AdbMdns$OnAdbDaemonDiscoveredListener;
    if-eqz v2, :done
    invoke-interface {v2, v0, v1}, Lio/github/muntashirakon/adb/android/AdbMdns$OnAdbDaemonDiscoveredListener;->onPortChanged(Ljava/net/InetAddress;I)V

    :done
    return-void
.end method"""
s, n = pat.subn(replacement, s)
if n != 1:
    raise SystemExit(f"Expected one AdbMdns.onServiceResolved method, found {n}")
mdns.write_text(s)
print("Patched mDNS: remote Quest addresses are accepted.")

# 2) Correct the reversed null check that discarded a real six-digit pairing code.
adb = root / "smali_classes4/dev/delta/quest/AdbManager.smali"
s = adb.read_text()
pat = re.compile(r"(?ms)(^\.method public synchronized connect\(Ldev/delta/quest/AdbManager\\$ConnectionCallback;Ljava/lang/String;II Ljava/lang/String;\)V.*?^\.end method)")
# Match the actual descriptor without whitespace (spaces are not legal in descriptors).
lines = s.splitlines(keepends=True)
line_offsets = []
offset = 0
for line in lines:
    line_offsets.append(offset)
    offset += len(line)
method_line = next((i for i, line in enumerate(lines)
                    if line.startswith(".method")
                    and "connect(" in line
                    and "ConnectionCallback;" in line
                    and "Ljava/lang/String;II" in line), None)
if method_line is None:
    headers = [line.strip() for line in lines if line.startswith(".method") and "connect(" in line]
    raise SystemExit("Could not locate custom ADB connect overload. Found: " + repr(headers[:20]))
start = line_offsets[method_line]
end = s.find(".end method", start)
if end < 0:
    raise SystemExit("Could not find end of custom ADB connect overload")
end += len(".end method")
method = s[start:end]
count = method.count("if-eqz p5")
if count != 1:
    print("CONNECT OVERLOAD FOR DIAGNOSIS:\\n" + method)
    raise SystemExit(f"Expected one pairing-code null check, found {count}; refusing unsafe patch")
method = method.replace("if-eqz p5", "if-nez p5")
s = s[:start] + method + s[end:]
adb.write_text(s)
print("Patched pairing-code null check.")

# 3) Discover the Quest automatically via mDNS, then use the discovered host
# for the existing pairing-port/code and ADB-port flow. No host/IP field is added.
replacement = """.method private connectBlocking()V
    .locals 6

    const-string v0, "DeltaAdb"

    :try_start_init
    new-instance v1, Ldev/delta/quest/AdbManager$OcularManager;
    iget-object v2, p0, Ldev/delta/quest/AdbManager;->context:Landroid/content/Context;
    invoke-direct {v1, v2}, Ldev/delta/quest/AdbManager$OcularManager;-><init>(Landroid/content/Context;)V
    iput-object v1, p0, Ldev/delta/quest/AdbManager;->backend:Ldev/delta/quest/AdbManager$OcularManager;

    sget v2, Landroid/os/Build$VERSION;->SDK_INT:I
    invoke-virtual {v1, v2}, Ldev/delta/quest/AdbManager$OcularManager;->setApi(I)V

    const-wide/16 v2, 0x8
    sget-object v4, Ljava/util/concurrent/TimeUnit;->SECONDS:Ljava/util/concurrent/TimeUnit;
    invoke-virtual {v1, v2, v3, v4}, Ldev/delta/quest/AdbManager$OcularManager;->setTimeout(JLjava/util/concurrent/TimeUnit;)V

    const/4 v2, 0x1
    invoke-virtual {v1, v2}, Ldev/delta/quest/AdbManager$OcularManager;->setThrowOnUnauthorised(Z)V

    iget-object v1, p0, Ldev/delta/quest/AdbManager;->backend:Ldev/delta/quest/AdbManager$OcularManager;
    iget-object v2, p0, Ldev/delta/quest/AdbManager;->context:Landroid/content/Context;
    const-wide/16 v3, 0x1f40
    invoke-virtual {v1, v2, v3, v4}, Ldev/delta/quest/AdbManager$OcularManager;->autoConnect(Landroid/content/Context;J)Z
    move-result v5
    :try_end_init
    .catch Ljava/lang/Exception; {:try_start_init .. :try_end_init} :catch_discovery

    if-nez v5, :connected_ready
    goto :fallback_pair

    :catch_discovery
    move-exception v5

    :fallback_pair
    :try_start_pair
    iget-object v1, p0, Ldev/delta/quest/AdbManager;->backend:Ldev/delta/quest/AdbManager$OcularManager;
    invoke-virtual {v1}, Ldev/delta/quest/AdbManager$OcularManager;->getHostAddress()Ljava/lang/String;
    move-result-object v2

    iget v3, p0, Ldev/delta/quest/AdbManager;->pairingPort:I
    if-lez v3, :skip_pair
    iget-object v4, p0, Ldev/delta/quest/AdbManager;->pairingCode:Ljava/lang/String;
    const-string v5, "\\d{6}"
    invoke-virtual {v4, v5}, Ljava/lang/String;->matches(Ljava/lang/String;)Z
    move-result v5
    if-eqz v5, :skip_pair
    invoke-virtual {v1, v2, v3, v4}, Ldev/delta/quest/AdbManager$OcularManager;->pair(Ljava/lang/String;ILjava/lang/String;)Z
    move-result v5

    :skip_pair
    iget v3, p0, Ldev/delta/quest/AdbManager;->requestedPort:I
    invoke-virtual {v1, v2, v3}, Ldev/delta/quest/AdbManager$OcularManager;->connect(Ljava/lang/String;I)Z
    move-result v5
    :try_end_pair
    .catch Ljava/lang/Exception; {:try_start_pair .. :try_end_pair} :catch_0

    :connected_ready
    :try_start_shell
    iget-object v1, p0, Ldev/delta/quest/AdbManager;->backend:Ldev/delta/quest/AdbManager$OcularManager;
    const-string v2, "shell:"
    invoke-virtual {v1, v2}, Ldev/delta/quest/AdbManager$OcularManager;->openStream(Ljava/lang/String;)Lio/github/muntashirakon/adb/AdbStream;
    move-result-object v1
    iput-object v1, p0, Ldev/delta/quest/AdbManager;->interactiveShell:Lio/github/muntashirakon/adb/AdbStream;

    const/4 v1, 0x1
    iput-boolean v1, p0, Ldev/delta/quest/AdbManager;->connected:Z
    const/4 v1, 0x0
    iput-boolean v1, p0, Ldev/delta/quest/AdbManager;->connecting:Z

    iget-object v1, p0, Ldev/delta/quest/AdbManager;->callback:Ldev/delta/quest/AdbManager$ConnectionCallback;
    if-eqz v1, :return
    invoke-interface {v1}, Ldev/delta/quest/AdbManager$ConnectionCallback;->onConnected()V
    :try_end_shell
    .catch Ljava/lang/Exception; {:try_start_shell .. :try_end_shell} :catch_0

    :return
    return-void

    :catch_0
    move-exception v1
    const-string v2, "Ocular-compatible ADB pairing/connection failed"
    invoke-static {v0, v2, v1}, Landroid/util/Log;->e(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    const/4 v2, 0x0
    iput-boolean v2, p0, Ldev/delta/quest/AdbManager;->connected:Z
    iput-boolean v2, p0, Ldev/delta/quest/AdbManager;->connecting:Z

    iget-object v2, p0, Ldev/delta/quest/AdbManager;->callback:Ldev/delta/quest/AdbManager$ConnectionCallback;
    if-eqz v2, :return
    invoke-static {v1}, Ldev/delta/quest/AdbManager;->readableError(Ljava/lang/Exception;)Ljava/lang/String;
    move-result-object v3
    invoke-interface {v2, v3}, Ldev/delta/quest/AdbManager$ConnectionCallback;->onDisconnected(Ljava/lang/String;)V
    return-void
.end method"""
pat = re.compile(r"(?ms)^\.method private connectBlocking\(\)V.*?^\.end method")
s, n = pat.subn(lambda m: replacement, s)
if n != 1:
    raise SystemExit(f"Expected one connectBlocking method, found {n}")
adb.write_text(s)
print("Patched ADB connection: mDNS host discovery -> pairing -> ADB connect.")
