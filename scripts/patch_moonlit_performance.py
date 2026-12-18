from pathlib import Path
import re

# Build fix: disable decorative animation while preserving app functionality.

ROOT = Path("apktool-decoded/smali_classes4/dev/delta/quest")

def replace_void_method(path: Path, method_pattern: str, label: str) -> None:
    if not path.exists():
        raise SystemExit(f"Missing {label} smali file: {path}")
    source = path.read_text()
    pattern = re.compile(r"(?ms)^([ \t]*\.method[^\n]*" + method_pattern + r"[^\n]*\n)(.*?)(^\.end method)")
    matches = list(pattern.finditer(source))
    if len(matches) != 1:
        raise SystemExit(f"Expected exactly one {label} method in {path.name}, found {len(matches)}")
    match = matches[0]
    body = match.group(2)
    declaration = re.search(r"(?m)^\s*\.(?:locals|registers)\s+\d+\s*$", body)
    if declaration is None:
        raise SystemExit(f"Could not find register declaration for {label}")
    replacement_body = body[:declaration.end()] + "\n    return-void\n"
    path.write_text(source[:match.start(2)] + replacement_body + source[match.end(2):])
    print(f"Disabled {label}")

replace_void_method(ROOT / "StarfieldView$1.smali", r"run\(\)V", "starfield animation timer")
replace_void_method(ROOT / "StarfieldView.smali", r"onDraw\(Landroid/graphics/Canvas;\)V", "starfield drawing")

main = ROOT / "MainActivity.smali"
s = main.read_text()
wire = re.compile(r"(?ms)(^\.method private wireCustomisation\(\)V.*?)(^\.end method)")
m = wire.search(s)
if not m:
    raise SystemExit("Could not find MainActivity.wireCustomisation()")
method = m.group(1)
if "MoonlitColorPicker;->attach" not in method:
    if not re.search(r"(?m)^\s*return-void\s*$", method):
        raise SystemExit("wireCustomisation has no return-void")
    method = re.sub(r"(?m)^\s*return-void\s*$",
        "    invoke-static {p0}, Ldev/delta/quest/MoonlitColorPicker;->attach(Landroid/app/Activity;)V\n    return-void\n",
        method, count=1)
    s = s[:m.start(1)] + method + s[m.end(1):]

current = """.method private currentAccent()I
    .locals 3

    const-string v0, "delta"
    const/4 v1, 0x0
    invoke-virtual {p0, v0, v1}, Landroid/app/Activity;->getSharedPreferences(Ljava/lang/String;I)Landroid/content/SharedPreferences;
    move-result-object v0
    const-string v1, "custom_accent"
    const/high16 v2, -0x80000000
    invoke-interface {v0, v1, v2}, Landroid/content/SharedPreferences;->getInt(Ljava/lang/String;I)I
    move-result v0
    const/high16 v1, -0x80000000
    if-ne v0, v1, :custom

    const v0, -0x9600
    return v0

    :custom
    return v0
.end method"""
pattern = re.compile(r"(?ms)^\.method private currentAccent\(\)I.*?^\.end method")
s, n = pattern.subn(lambda _: current, s)
if n != 1:
    raise SystemExit(f"Expected one currentAccent method, found {n}")
main.write_text(s)

# Remove the perpetual logo pulse and animated title loop. These are purely
# decorative and continuously schedule UI work while the menu is open.
main = ROOT / "MainActivity.smali"
s = main.read_text()
pulse = re.compile(r"(?ms)^[ \t]*iget-object v0, p0, Ldev/delta/quest/MainActivity;->titleHandler:Landroid/os/Handler;\s*iget-object v1, p0, Ldev/delta/quest/MainActivity;->logoPulse:Ljava/lang/Runnable;\s*const-wide/16 v3, 0x226\s*invoke-virtual \{v0, v1, v3, v4\}, Landroid/os/Handler;->postDelayed\(Ljava/lang/Runnable;J\)Z")

s, pulse_count = pulse.subn("", s, count=1)
if pulse_count != 1:
    raise SystemExit(f"Expected one logo pulse scheduler, found {pulse_count}")

restart = """.method private restartTitleAnimation()V
    .locals 2

    iget-object v0, p0, Ldev/delta/quest/MainActivity;->titleHandler:Landroid/os/Handler;
    iget-object v1, p0, Ldev/delta/quest/MainActivity;->titleAnimator:Ljava/lang/Runnable;
    invoke-virtual {v0, v1}, Landroid/os/Handler;->removeCallbacks(Ljava/lang/Runnable;)V

    const/4 v0, 0x0
    iput-boolean v0, p0, Ldev/delta/quest/MainActivity;->animatedTitleEnabled:Z
    iput-boolean v0, p0, Ldev/delta/quest/MainActivity;->titleAnimationRunning:Z

    iget-object v0, p0, Ldev/delta/quest/MainActivity;->titleText:Landroid/widget/TextView;
    if-eqz v0, :done
    sget v1, Ldev/delta/quest/R$string;->app_name:I
    invoke-virtual {v0, v1}, Landroid/widget/TextView;->setText(I)V
    :done
    return-void
.end method"""
pat = re.compile(r"(?ms)^\.method private restartTitleAnimation\(\)V.*?^\.end method")
s, n = pat.subn(lambda _: restart, s)
if n != 1:
    raise SystemExit(f"Expected one restartTitleAnimation method, found {n}")
main.write_text(s)


# Disable the old 80ms RGB hue loop. The custom colour picker is the supported
# colour control, so the continuous animation and its button are unnecessary.
main = ROOT / "MainActivity.smali"
s = main.read_text()
rgb_assignment = "    iput-boolean v2, p0, Ldev/delta/quest/MainActivity;->rgbCyclerEnabled:Z"
if s.count(rgb_assignment) != 1:
    raise SystemExit("Expected one RGB preference assignment")
s = s.replace(rgb_assignment, "    const/4 v2, 0x0\n" + rgb_assignment)

cycler = re.compile(r"(?ms)^\.method synthetic lambda\$wireCustomisation\$12\$dev-delta-quest-MainActivity\(Landroid/view/View;\)V.*?^\.end method")
cycler_replacement = """.method synthetic lambda$wireCustomisation$12$dev-delta-quest-MainActivity(Landroid/view/View;)V
    .locals 1
    const/4 v0, 0x0
    iput-boolean v0, p0, Ldev/delta/quest/MainActivity;->rgbCyclerEnabled:Z
    invoke-direct {p0}, Ldev/delta/quest/MainActivity;->renderCustomisationLabels()V
    return-void
.end method"""
s, n = cycler.subn(lambda _: cycler_replacement, s)
if n != 1:
    raise SystemExit(f"Expected one RGB cycle click handler, found {n}")

labels = re.compile(r"(?ms)^\.method private renderCustomisationLabels\(\)V.*?^\.end method")
m = labels.search(s)
if not m:
    raise SystemExit("renderCustomisationLabels() not found")
body = m.group(0)
if "setVisibility(I)V" not in body:
    body = body.replace("    .line 1308\n    return-void", """    iget-object v0, p0, Ldev/delta/quest/MainActivity;->rgbCyclerButton:Landroid/widget/Button;
    if-eqz v0, :rgb_hidden
    const/16 v1, 0x8
    invoke-virtual {v0, v1}, Landroid/view/View;->setVisibility(I)V
    :rgb_hidden
    return-void""")
    s = s[:m.start()] + body + s[m.end():]
main.write_text(s)
print("Disabled and hid the old RGB cycle; the custom picker remains active.")

# The FPS label was driven by a Choreographer callback on every rendered frame.
# It is diagnostic-only, so stop scheduling it while keeping the menu functional.
frame = re.compile(r"(?ms)^\.method public doFrame\(J\)V.*?^\.end method")
frame_replacement = """.method public doFrame(J)V
    .locals 0
    return-void
.end method"""
s, n = frame.subn(lambda _: frame_replacement, s)
if n != 1:
    raise SystemExit(f"Expected one FPS frame callback, found {n}")
frame_start = """    const/4 v0, 0x1

    iput-boolean v0, p0, Ldev/delta/quest/MainActivity;->frameCounterRunning:Z

    .line 1166
    const/4 v0, 0x0

    iput v0, p0, Ldev/delta/quest/MainActivity;->framesSinceSample:I

    .line 1167
    const-wide/16 v0, 0x0

    iput-wide v0, p0, Ldev/delta/quest/MainActivity;->sampleStartNanos:J

    .line 1168
    invoke-static {}, Landroid/view/Choreographer;->getInstance()Landroid/view/Choreographer;

    move-result-object v0

    invoke-virtual {v0, p0}, Landroid/view/Choreographer;->postFrameCallback(Landroid/view/Choreographer$FrameCallback;)V"""
if frame_start in s:
    s = s.replace(frame_start, "", 1)
else:
    print("FPS callback startup was already absent.")
main.write_text(s)
print("Disabled the per-frame FPS callback to remove constant menu-thread work.")

main.write_text(s)
print("Disabled continuous logo/title animations to reduce menu rendering work.")

main.write_text(s)
print("Removed animated starfield and old RGB/preset theme logic; custom picker hook installed.")

# DeltaService's movement executor ticks every 20 ms. Avoid reading camera
# orientation during idle ticks; the existing active-movement guard decides
# whether the pose is needed.
service = ROOT / "DeltaService.smali"
ss = service.read_text()
movement = re.compile(r"(?ms)^\.method public movementTick\(\)V.*?^\.end method")
mm = movement.search(ss)
if not mm:
    raise SystemExit("DeltaService.movementTick() not found")
mb = mm.group(0)
camera_read = """    invoke-direct {p0}, Ldev/delta/quest/DeltaService;->readCameraForward()[F
    move-result-object v0
    const/4 v1, 0x0
    aget v5, v0, v1
    iput v5, p0, Ldev/delta/quest/DeltaService;->cameraX:F
    const/4 v1, 0x1
    aget v5, v0, v1
    iput v5, p0, Ldev/delta/quest/DeltaService;->cameraY:F
    const/4 v1, 0x2
    aget v5, v0, v1
    iput v5, p0, Ldev/delta/quest/DeltaService;->cameraZ:F
"""
if mb.count("->readCameraForward()[F") != 1:
    raise SystemExit("Expected exactly one camera read in movementTick")
start = mb.index("    invoke-direct {p0}, Ldev/delta/quest/DeltaService;->readCameraForward()[F")
end_marker = "    invoke-static {}, Ljava/lang/System;->nanoTime()J"
end = mb.index(end_marker, start)
prefix, suffix = mb[:start], mb[end:]
guard = "    if-eqz v4, :cond_9\n"
if guard not in suffix:
    raise SystemExit("Could not locate inactive-movement guard")
# movementTick has separate early exits for flying, movement intent, and
# connection state; insert after the final connected-state guard.
guard_pos = suffix.rfind(guard)
suffix = suffix[:guard_pos] + guard + camera_read + suffix[guard_pos + len(guard):]
mb2 = prefix + suffix
ss = ss[:mm.start()] + mb2 + ss[mm.end():]
service.write_text(ss)
print("Moved camera orientation reads behind the active movement guard.")
