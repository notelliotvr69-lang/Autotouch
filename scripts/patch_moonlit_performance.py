from pathlib import Path
import re

ROOT = Path("apktool-decoded/smali_classes4/dev/delta/quest")

def replace_void_method(path: Path, method_pattern: str, label: str) -> None:
    if not path.exists():
        raise SystemExit(f"Missing {label} smali file: {path}")
    source = path.read_text()
    pattern = re.compile(r"(?ms)^([ \\t]*\\.method[^\\n]*" + method_pattern + r"[^\\n]*\\n)(.*?)(^\\.end method)")
    matches = list(pattern.finditer(source))
    if len(matches) != 1:
        raise SystemExit(f"Expected exactly one {label} method in {path.name}, found {len(matches)}")
    match = matches[0]
    body = match.group(2)
    declaration = re.search(r"(?m)^\\s*\\.(?:locals|registers)\\s+\\d+\\s*$", body)
    if declaration is None:
        raise SystemExit(f"Could not find register declaration for {label}")
    replacement_body = body[:declaration.end()] + "\\n    return-void\\n"
    path.write_text(source[:match.start(2)] + replacement_body + source[match.end(2):])
    print(f"Disabled {label}")

# Remove the continuously invalidating starfield.
replace_void_method(ROOT / "StarfieldView$1.smali", r"run\\(\\)V", "starfield animation timer")
replace_void_method(ROOT / "StarfieldView.smali", r"onDraw\\(Landroid/graphics/Canvas;\\)V", "starfield drawing")

# The picker helper is compiled into classes5.dex by the workflow. Attach it
# to the existing theme colour control and hide obsolete controls.
main = ROOT / "MainActivity.smali"
s = main.read_text()

wire = re.compile(r"(?ms)(^\\.method private wireCustomisation\\(\\)V.*?)(^\\.end method)")
m = wire.search(s)
if not m:
    raise SystemExit("Could not find MainActivity.wireCustomisation()")
method = m.group(1)
if "MoonlitColorPicker;->attach" not in method:
    if not re.search(r"(?m)^\\s*return-void\\s*$", method):
        raise SystemExit("wireCustomisation has no return-void")
    method = re.sub(r"(?m)^\\s*return-void\\s*$",
        "    invoke-static {p0}, Ldev/delta/quest/MoonlitColorPicker;->attach(Landroid/app/Activity;)V\\n    return-void",
        method, count=1)
    s = s[:m.start(1)] + method + s[m.end(1):]

# Replace the old preset/RGB accent logic with a saved custom colour.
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

    const/4 v0, -0x1
    return v0

    :custom
    return v0
.end method"""
pattern = re.compile(r"(?ms)^\\.method private currentAccent\\(\\)I.*?^\\.end method")
s, n = pattern.subn(lambda _: current, s)
if n != 1:
    raise SystemExit(f"Expected one currentAccent method, found {n}")
main.write_text(s)
print("Removed preset/RGB accent logic and connected the HSV custom colour picker.")
