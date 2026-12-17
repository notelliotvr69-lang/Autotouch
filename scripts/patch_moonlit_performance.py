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

    const v0, -0x748301
    return v0

    :custom
    return v0
.end method"""
pattern = re.compile(r"(?ms)^\.method private currentAccent\(\)I.*?^\.end method")
s, n = pattern.subn(lambda _: current, s)
if n != 1:
    raise SystemExit(f"Expected one currentAccent method, found {n}")

# Remove the perpetual logo pulse and animated title loop. These are purely
# decorative and continuously schedule UI work while the menu is open.
main = ROOT / "MainActivity.smali"
s = main.read_text()
pulse = """    iget-object v0, p0, Ldev/delta/quest/MainActivity;->titleHandler:Landroid/os/Handler;

    iget-object v1, p0, Ldev/delta/quest/MainActivity;->logoPulse:Ljava/lang/Runnable;

    const-wide/16 v3, 0x226

    invoke-virtual {v0, v1, v3, v4}, Landroid/os/Handler;->postDelayed(Ljava/lang/Runnable;J)Z"""
if pulse in s:
    s = s.replace(pulse, "", 1)
else:
    print("Logo pulse scheduling was already absent.")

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
print("Disabled continuous logo/title animations to reduce menu rendering work.")

main.write_text(s)
print("Removed animated starfield and old RGB/preset theme logic; custom picker hook installed.")
