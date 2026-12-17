from pathlib import Path
import re

# Moonlit's Long Arms toggle previously ignored longArmsOffset and always
# sent the same fixed -62 translation. This patch makes the existing slider
# feed a bounded, incremental translation while retaining the existing
# enable/disable and controller-reset commands.

path = Path("apktool-decoded/smali_classes4/dev/delta/quest/DeltaService.smali")
source = path.read_text()
pattern = re.compile(r"(?ms)^\.method private applyLongArms\(\)V.*?^\.end method")
replacement = r""".method private applyLongArms()V
    .locals 5

    invoke-virtual {p0}, Ldev/delta/quest/DeltaService;->isConnected()Z
    move-result v0
    if-eqz v0, :done

    iget-boolean v0, p0, Ldev/delta/quest/DeltaService;->longArmsEnabled:Z
    if-eqz v0, :disable

    # Preserve the existing base translation (-62) and apply the slider
    # as a small adjustment: 1.0 slider unit = 10 translation units.
    new-instance v1, Ljava/lang/StringBuilder;
    const-string v2, "setprop debug.oculus.headlock 0; setprop debug.oculus.headlock.translation.x 0; setprop debug.oculus.headlock.translation.y 0; setprop debug.oculus.headlock.translation.z "
    invoke-direct {v1, v2}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    iget v2, p0, Ldev/delta/quest/DeltaService;->longArmsOffset:F
    const/high16 v3, 0x41200000    # 10.0f
    mul-float/2addr v2, v3
    const/high16 v3, 0xc2780000    # -62.0f
    sub-float/2addr v3, v2
    invoke-static {v3}, Ljava/lang/Float;->toString(F)Ljava/lang/String;
    move-result-object v2
    invoke-virtual {v1, v2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    move-result-object v1

    const-string v2, "; setprop debug.oculus.headlock 3"
    invoke-virtual {v1, v2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    move-result-object v1
    invoke-virtual {v1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;
    move-result-object v1
    goto :execute

    :disable
    const-string v1, "setprop debug.oculus.headlock.translation.x 0; setprop debug.oculus.headlock.translation.y 0; setprop debug.oculus.headlock.translation.z 0; setprop debug.oculus.headlock.rotation.x \"\\\"\\\"; setprop debug.oculus.headlock.rotation.y \"\\\"\\\"; setprop debug.oculus.headlock.rotation.z \"\\\"\\\"; setprop debug.oculus.headlock 0; dumpsys DumpsysProxy VrRuntime cmd input controllers override none"

    :execute
    iget-object v0, p0, Ldev/delta/quest/DeltaService;->adb:Ldev/delta/quest/AdbManager;
    invoke-virtual {v0, v1}, Ldev/delta/quest/AdbManager;->execute(Ljava/lang/String;)V

    const/4 v0, 0x0
    invoke-virtual {p0, v0}, Ldev/delta/quest/DeltaService;->broadcastStatus(Ljava/lang/String;)V

    :done
    return-void
.end method"""
matches = list(pattern.finditer(source))
if len(matches) != 1:
    raise SystemExit(f"Expected exactly one applyLongArms() method, found {len(matches)}")
path.write_text(source[:matches[0].start()] + replacement + source[matches[0].end():])
print("Patched applyLongArms(): slider offset now changes the applied translation.")
