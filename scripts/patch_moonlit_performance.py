from pathlib import Path
import re

ROOT = Path("apktool-decoded/smali_classes4/dev/delta/quest")

def disable_void_method(path: Path, method_pattern: str, label: str) -> None:
    if not path.exists():
        raise SystemExit(f"Missing {label} smali file: {path}")
    source = path.read_text()
    pattern = re.compile(r"(?ms)^([ \\t]*\\.method[^\\n]*" + method_pattern + r"[^\\n]*\\n)(.*?)(^\\.end method)")
    matches = list(pattern.finditer(source))
    if len(matches) != 1:
        raise SystemExit(f"Expected exactly one {label} method in {path.name}, found {len(matches)}")
    match = matches[0]
    body = match.group(2)
    # Preserve the method's register declaration, annotations/debug directives,
    # and replace executable instructions with an immediate return.
    declaration = re.search(r"(?m)^\\s*\\.(?:locals|registers)\\s+\\d+\\s*$", body)
    if declaration is None:
        raise SystemExit(f"Could not find register declaration for {label}")
    replacement_body = body[:declaration.end()] + "\\n    return-void\\n"
    source = source[:match.start(2)] + replacement_body + source[match.end(2):]
    path.write_text(source)
    print(f"Disabled {label}")

# Stop both the recurring starfield timer and its drawing routine. This removes
# the animated background rather than merely reducing its frame rate.
disable_void_method(ROOT / "StarfieldView$1.smali", r"run\\(\\)V", "starfield timer")
disable_void_method(ROOT / "StarfieldView.smali", r"onDraw\\(Landroid/graphics/Canvas;\\)V", "starfield drawing")

# Stop RGB cycling and make its settings button inert. Normal static theme
# selection and applyMoonlitTheme() remain untouched.
disable_void_method(ROOT / "MainActivity$44.smali", r"run\\(\\)V", "RGB cycling timer")
disable_void_method(
    ROOT / "MainActivity.smali",
    r"m77lambda\\$wireCustomisation\\$12\\$devdeltaquestMainActivity\\(Landroid/view/View;\\)V",
    "RGB cycling button action",
)

print("Removed animated starfield and RGB cycling; static theme selection is preserved.")
