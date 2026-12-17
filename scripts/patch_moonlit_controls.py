from pathlib import Path
import re

ROOT = Path("apktool-decoded/smali_classes4/dev/delta/quest")
ANDROID_UTILS = Path("apktool-decoded/smali_classes4/io/github/muntashirakon/adb/android/AndroidUtils.smali")
MAIN = ROOT / "MainActivity.smali"

# Restore the wildcard bind address used by the local ADB/mDNS socket check.
# This is a bind address only; the outbound Quest destination is discovered by mDNS.
s = ANDROID_UTILS.read_text()
method = re.compile(r"(?ms)^\.method public static getHostIpAddress\(Landroid/content/Context;\)Ljava/lang/String;.*?^\.end method")
replacement = """.method public static getHostIpAddress(Landroid/content/Context;)Ljava/lang/String;
    .locals 1
    const-string v0, "0.0.0.0"
    return-object v0
.end method"""
s, n = method.subn(lambda _: replacement, s)
if n != 1:
    raise SystemExit(f"Expected one getHostIpAddress method, found {n}")
ANDROID_UTILS.write_text(s)
print("Restored 0.0.0.0 for local socket binding; outbound Quest host remains discovered separately.")

s = MAIN.read_text()

# The Connect button should open the pairing form immediately, not require a
# failed connection followed by a rapid second click.
click = re.compile(r"(?ms)^\.method public lambda\$wireButtons\$0\(Landroid/view/View;\)V.*?^\.end method")
replacement = """.method public lambda$wireButtons$0(Landroid/view/View;)V
    .locals 1
    invoke-direct {p0}, Ldev/delta/quest/MainActivity;->showCustomConnectionDialog()V
    return-void
.end method"""
s, n = click.subn(lambda _: replacement, s)
if n != 1:
    raise SystemExit(f"Expected one Connect button click handler, found {n}")

# Keep the failure hint consistent with the new single-tap Connect behavior.
receiver = ROOT / "MainActivity$3.smali"
rs = receiver.read_text()
old_hint = r'\nDouble-click Connect for custom settings'
new_hint = r'\nTap Connect to open pairing settings'
if rs.count(old_hint) != 1:
    raise SystemExit("Expected one stale double-click hint")
receiver.write_text(rs.replace(old_hint, new_hint))

# The slider callback existed but was never attached to a SeekBar. Add the
# missing control in the Locomotion page and connect its existing listener.
if "installLongArmsSlider()V" not in s:
    helper = """.method private installLongArmsSlider()V
    .locals 5

    iget-object v0, p0, Ldev/delta/quest/MainActivity;->longArmsSlider:Landroid/widget/SeekBar;
    if-nez v0, :done

    sget v0, Ldev/delta/quest/R$id;->locomotion_page:I
    invoke-virtual {p0, v0}, Ldev/delta/quest/MainActivity;->findViewById(I)Landroid/view/View;
    move-result-object v0
    if-eqz v0, :done
    check-cast v0, Landroid/widget/ScrollView;

    const/4 v3, 0x0
    invoke-virtual {v0, v3}, Landroid/widget/ScrollView;->getChildAt(I)Landroid/view/View;
    move-result-object v1
    if-eqz v1, :done
    check-cast v1, Landroid/widget/LinearLayout;

    new-instance v2, Landroid/widget/TextView;
    invoke-direct {v2, p0}, Landroid/widget/TextView;-><init>(Landroid/content/Context;)V
    const-string v3, "Long Arms length"
    invoke-virtual {v2, v3}, Landroid/widget/TextView;->setText(Ljava/lang/CharSequence;)V
    const/high16 v3, 0x41600000
    invoke-virtual {v2, v3}, Landroid/widget/TextView;->setTextSize(F)V
    const/4 v3, 0x3
    invoke-virtual {v1, v2, v3}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;I)V

    new-instance v2, Landroid/widget/SeekBar;
    invoke-direct {v2, p0}, Landroid/widget/SeekBar;-><init>(Landroid/content/Context;)V
    const/16 v3, 0x190
    invoke-virtual {v2, v3}, Landroid/widget/SeekBar;->setMax(I)V

    iget v3, p0, Ldev/delta/quest/MainActivity;->longArmsOffset:F
    const/high16 v4, 0x42c80000
    mul-float/2addr v3, v4
    const/high16 v4, 0x43480000
    add-float/2addr v3, v4
    float-to-int v3, v3
    invoke-virtual {v2, v3}, Landroid/widget/SeekBar;->setProgress(I)V

    new-instance v3, Ldev/delta/quest/MainActivity$$ExternalSyntheticLambda37;
    invoke-direct {v3, p0}, Ldev/delta/quest/MainActivity$$ExternalSyntheticLambda37;-><init>(Ldev/delta/quest/MainActivity;)V
    invoke-virtual {v2, v3}, Landroid/widget/SeekBar;->setOnSeekBarChangeListener(Landroid/widget/SeekBar$OnSeekBarChangeListener;)V

    iput-object v2, p0, Ldev/delta/quest/MainActivity;->longArmsSlider:Landroid/widget/SeekBar;
    const/4 v3, 0x4
    invoke-virtual {v1, v2, v3}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;I)V

    :done
    return-void
.end method
"""
    s += "\n" + helper

wire = re.compile(r"(?ms)(^\.method private wireButtons\(\)V.*?)(^\.end method)")
m = wire.search(s)
if not m:
    raise SystemExit("MainActivity.wireButtons() not found")
method_body = m.group(1)
if "installLongArmsSlider" not in method_body:
    method_body = method_body.replace(
        "    return-void\n",
        "    invoke-direct {p0}, Ldev/delta/quest/MainActivity;->installLongArmsSlider()V\n    return-void\n",
        1
    )
    s = s[:m.start(1)] + method_body + s[m.end(1):]

# Keep the slider in sync with the persisted service value when the service
# reconnects to the Activity.
sync = re.compile(r"(?ms)(^\.method public syncSettingsFromService\(Ldev/delta/quest/DeltaService;\)V.*?^\.end method)")
m = sync.search(s)
if not m:
    raise SystemExit("syncSettingsFromService() not found")
body = m.group(1)
body = body.replace("    .locals 2", "    .locals 3", 1)
needle = "    iput v0, p0, Ldev/delta/quest/MainActivity;->longArmsOffset:F"
if body.count(needle) != 1:
    raise SystemExit("Expected one longArmsOffset assignment in service sync")
if "longArmsSlider;->setProgress" not in body:
    body = body.replace(needle, needle + """
    iget-object v1, p0, Ldev/delta/quest/MainActivity;->longArmsSlider:Landroid/widget/SeekBar;
    if-eqz v1, :slider_synced
    const/high16 v0, 0x42c80000
    iget v2, p0, Ldev/delta/quest/MainActivity;->longArmsOffset:F
    mul-float/2addr v2, v0
    const/high16 v0, 0x43480000
    add-float/2addr v2, v0
    float-to-int v2, v2
    invoke-virtual {v1, v2}, Landroid/widget/SeekBar;->setProgress(I)V
    :slider_synced""")
    s = s[:m.start(1)] + body + s[m.end(1):]

s = s.replace('const-string v4, ". Connecting to 127.0.0.1:"',
              'const-string v4, ". ADB connection port: "')


# Manual pairing retries must preserve the pairing port and six-digit code.
# The old retries resent only the ADB port, overwriting the pairing request.
custom = re.compile(r"(?ms)(^\.method private connectCustom\(IILjava/lang/String;\)V.*?)(^\.end method)")
m = custom.search(s)
if not m:
    raise SystemExit("connectCustom() not found")
body = m.group(1)
retry = "    invoke-direct {p0, p1}, Ldev/delta/quest/MainActivity;->scheduleConnectionRetries(I)V"
if body.count(retry) != 1:
    raise SystemExit("Expected one retry call in connectCustom(); refusing to patch")
body = body.replace(retry, "    # Manual pairing runs once with the complete code and both ports.")
s = s[:m.start(1)] + body + s[m.end(1):]

# Avoid rebuilding every menu control while the user drags the slider.
slider_callback = re.compile(r"(?ms)^\.method public lambda\$longArmsSliderChange\(Landroid/widget/SeekBar;IZ\)V.*?^\.end method")
slider_replacement = """.method public lambda$longArmsSliderChange(Landroid/widget/SeekBar;IZ)V
    .locals 2
    if-eqz p3, :done
    int-to-float v0, p2
    const/high16 v1, 0x43480000
    sub-float/2addr v0, v1
    const/high16 v1, 0x42c80000
    div-float/2addr v0, v1
    iput v0, p0, Ldev/delta/quest/MainActivity;->longArmsOffset:F
    sget-object v0, Ldev/delta/quest/DeltaService;->instance:Ldev/delta/quest/DeltaService;
    if-eqz v0, :done
    sget-object v0, Ldev/delta/quest/DeltaService;->instance:Ldev/delta/quest/DeltaService;
    iget v1, p0, Ldev/delta/quest/MainActivity;->longArmsOffset:F
    invoke-virtual {v0, v1}, Ldev/delta/quest/DeltaService;->setLongArmsOffset(F)V
    :done
    return-void
.end method"""
s, n = slider_callback.subn(lambda _: slider_replacement, s)
if n != 1:
    raise SystemExit(f"Expected one Long Arms slider callback, found {n}")
# Keep the dynamically-added label readable on Moonlit's dark background.
s = s.replace('    invoke-virtual {v2, v3}, Landroid/widget/TextView;->setTextSize(F)V\n    const/4 v3, 0x3',
              '    invoke-virtual {v2, v3}, Landroid/widget/TextView;->setTextSize(F)V\n    const v3, -0x1\n    invoke-virtual {v2, v3}, Landroid/widget/TextView;->setTextColor(I)V\n    const/4 v3, 0x3')

MAIN.write_text(s)
print("Patched Connect dialog entry, installed the missing Long Arms slider/listener, and synced saved slider value.")
