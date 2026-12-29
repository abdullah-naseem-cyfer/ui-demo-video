"""WCAG 2.x contrast check for demo-video palettes.

    python -I check_contrast.py            # check every *.json here, exit 1 on a failure
    python -I check_contrast.py --write    # also refresh each file's "_contrast" field
    python -I check_contrast.py brand.json # check one file (e.g. a client-brand palette)

Thresholds follow the stage's actual use of each token (see references/design-system.md):
text that is body-sized needs 4.5:1, display-sized numerals and marks need 3:1.
"""
import json, sys, pathlib

# (fg, bg, minimum, what it is on screen)
CHECKS = [
    ("card-ink", "card", 4.5, "card title/body text"),
    ("card-soft", "card", 4.5, "card subtitle, stat labels (24-30px)"),
    ("card-hi", "card", 3.0, "stat numerals, step numbers (84px light)"),
    ("accent", "card", 3.0, "accent marks on cards: rules, focal node stroke"),
    ("alert", "card", 3.0, "big alert figure (110px)"),
    ("annot-ink", "annot", 4.5, "text inside a highlight/callout box"),
    ("#ffffff", "accent", 3.0, "chip label (600 20px, white, on accent)"),
    ("annot", "#ffffff", 3.0, "highlight box / arrow stroke over a light app UI"),
]


def lum(hex_):
    h = hex_.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    f = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def check(p):
    out, fails = {}, []
    for fg, bg, need, _ in CHECKS:
        a, b = p.get(fg, fg), p.get(bg, bg)
        r = round(ratio(a, b), 2)
        out[f"{fg} on {bg}"] = r
        if r < need:
            fails.append(f"{fg} on {bg} = {r} (< {need})")
    return out, fails


if __name__ == "__main__":
    assert round(ratio("#ffffff", "#000000"), 1) == 21.0 and round(ratio("#777777", "#ffffff"), 2) == 4.48
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    here = pathlib.Path(__file__).parent
    files = [pathlib.Path(a) for a in args] or sorted(here.glob("*.json"))
    bad = 0
    for f in files:
        p = json.loads(f.read_text(encoding="utf-8"))
        out, fails = check(p)
        print(f"{f.stem:10} " + ("OK  " if not fails else "FAIL") + "  " + "  ".join(f"{k.split(' on ')[0]}={v}" for k, v in out.items()))
        for x in fails:
            print("    ", x)
        bad += bool(fails)
        if "--write" in sys.argv:
            p["_contrast"] = out
            f.write_text(json.dumps(p, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    sys.exit(1 if bad else 0)
