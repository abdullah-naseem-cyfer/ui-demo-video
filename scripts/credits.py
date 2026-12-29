"""End credits: an optional animated "Developed by <company>" card added after the last scene (or the outro).

Storyboard:
  "credits": {"preset": "piecyfer"}                                    # PieCyfer kit, flat logo animation
  "credits": {"preset": "piecyfer", "style": "3d", "line": "Built by"} # 3D logo (rendered once with Blender, cached)
  "credits": {"name": "Acme Studio", "logo": "media/logo.svg", "url": "acme.studio",
              "tagline": "Product design", "line": "Designed by", "colors": {"bg": "#0b0f17", "accent": "#3469b3"}}

Keys: preset, style ("minimal" | "3d" | "wordmark"), line, name, url, tagline, logo, seconds (default 4.5),
      theme ("dark" | "light"), colors {bg, bg2, ink, soft, accent}.
"""
import base64, html as _html, importlib.util, json, os, re, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
KITS = os.path.join(HERE, "..", "assets", "credits")
BLENDER_CANDIDATES = [os.environ.get("BLENDER_EXE", ""), r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe",
                      r"C:\Program Files\Blender Foundation\Blender 4.4\blender.exe", "/Applications/Blender.app/Contents/MacOS/Blender",
                      shutil.which("blender") or ""]

PRESETS = {
    "piecyfer": {"name": "PieCyfer", "url": "piecyfer.com", "tagline": "Custom software and AI development",
                 "line": "Developed by", "kit": "piecyfer",
                 "colors": {"bg": "#0a0d14", "bg2": "#121a2b", "ink": "#ffffff", "soft": "#a9b4c8", "accent": "#3469b3"},
                 "font": "Poppins"},
}


HEX = re.compile(r"^#[0-9a-fA-F]{3,8}$")


def resolve(cfg):
    c = dict(cfg.get("credits") or {})
    base = PRESETS.get(c.get("preset"), {})
    out = {**base, **{k: v for k, v in c.items() if k not in ("colors", "kit")}}   # kits come from presets only
    if c.get("colors") and not all(isinstance(v, str) and HEX.match(v) for v in c["colors"].values()):
        raise SystemExit("credits.colors must be hex colours like #3469b3")
    if not re.fullmatch(r"[A-Za-z0-9 ]{2,40}", str(out.get("font", "Poppins"))):
        raise SystemExit("credits.font must be a plain font family name")
    out["colors"] = {**base.get("colors", {"bg": "#0b0f17", "bg2": "#141b2d", "ink": "#ffffff", "soft": "#aab3c5", "accent": "#4f46e5"}), **c.get("colors", {})}
    if out.get("theme") == "light":
        out["colors"].update({"bg": "#f6f7f9", "bg2": "#e9edf3", "ink": "#0b0f17", "soft": "#4a5568"})
    out.setdefault("style", "minimal"); out.setdefault("seconds", 4.5); out.setdefault("line", "Developed by")
    return out


def _data_uri(path, mime):
    return f"data:{mime};base64," + base64.b64encode(open(path, "rb").read()).decode()


def _kit_dir(c):
    """The preset's kit folder, only if it is one of ours and stays inside assets/credits."""
    name = c.get("kit")
    if name not in {p.get("kit") for p in PRESETS.values()}:
        return None
    base = os.path.realpath(KITS); d = os.path.realpath(os.path.join(base, name))
    return d if os.path.commonpath([base, d]) == base and os.path.isdir(d) else None


def _kit_mark(kit):
    spec = importlib.util.spec_from_file_location("credits_mark_" + os.path.basename(kit), os.path.join(kit, "mark.py"))
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


def _logo_markup(c, cfg):
    """SVG markup (inline, animatable) for the mark, or an <img> for a raster logo."""
    kit = _kit_dir(c)
    if kit:
        mark = _kit_mark(kit)
        return mark.svg() if c.get("theme") != "mono" else mark.svg("#ffffff")
    if c.get("logo"):
        from safepath import asset_path
        p = asset_path(cfg, c["logo"], must_exist=True)
        mime = "image/svg+xml" if p.lower().endswith(".svg") else "image/png" if p.lower().endswith(".png") else "image/jpeg"  # as an image: no scripts run
        return f'<img src="{_data_uri(p, mime)}" alt="">'
    return ""


def render_3d_clip(c, work, FF):
    """Render (once) the kit's Blender logo animation to a WebM with alpha; cached per kit."""
    kit = _kit_dir(c)
    if not kit:
        return None
    script = os.path.join(kit, "blender_logo.py")
    cached = os.path.join(kit, "logo3d.webm")
    if os.path.exists(cached):
        return cached
    if not os.path.exists(script):
        return None
    exe = next((p for p in BLENDER_CANDIDATES if p and os.path.exists(p)), None)
    if not exe:
        print("credits: Blender not found (set BLENDER_EXE); using the flat logo animation")
        return None
    frames = os.path.join(work, "credits3d"); shutil.rmtree(frames, ignore_errors=True)
    subprocess.run([exe, "-b", "-P", script, "--", frames, "96", "900"], check=True, capture_output=True)
    subprocess.run([FF, "-y", "-loglevel", "error", "-framerate", "30", "-i", os.path.join(frames, "f_%04d.png"),
                    "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "24", "-auto-alt-ref", "0", cached], check=True)
    shutil.rmtree(frames, ignore_errors=True)
    return cached


def html(c, cfg, clip3d=None):
    col = c["colors"]; font = c.get("font", "Poppins")
    esc = lambda k: _html.escape(str(c.get(k, "")))
    logo = "" if clip3d else _logo_markup(c, cfg)
    media = (f'<video id="m3d" src="{_data_uri(clip3d, "video/webm")}" muted playsinline></video>' if clip3d
             else f'<div id="mark">{logo}</div>')
    word = "" if c.get("style") == "wordmark" else media
    return f"""<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family={font.replace(' ', '+')}:wght@300;400;600&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box}} html,body{{margin:0;width:1920px;height:1080px;overflow:hidden}}
body{{background:radial-gradient(90% 80% at 50% 40%,{col['bg2']} 0%,{col['bg']} 70%);font-family:'{font}',system-ui,sans-serif;color:{col['ink']};
  display:flex;align-items:center;justify-content:center}}
.wrap{{display:flex;align-items:center;gap:56px}}
#mark{{width:300px;height:300px}} #mark svg{{width:100%;height:100%;overflow:visible}}
#m3d{{width:420px;height:420px;margin:-60px -40px}}
#pc-a,#pc-b{{transform-origin:300px 300px;transform-box:view-box;opacity:0}}
#pc-a{{animation:swingA 1.1s cubic-bezier(.16,1,.3,1) .25s forwards}}
#pc-b{{animation:swingB 1.1s cubic-bezier(.16,1,.3,1) .4s forwards}}
#pc-dot{{transform-origin:300px 300px;transform-box:view-box;transform:scale(0);animation:pop .6s cubic-bezier(.34,1.56,.64,1) 1.05s forwards}}
@keyframes swingA{{from{{opacity:0;transform:rotate(-110deg) scale(.7)}}to{{opacity:1;transform:none}}}}
@keyframes swingB{{from{{opacity:0;transform:rotate(110deg) scale(.7)}}to{{opacity:1;transform:none}}}}
@keyframes pop{{to{{transform:scale(1)}}}}
.txt{{display:flex;flex-direction:column;gap:10px}}
.line{{font-size:24px;letter-spacing:.22em;text-transform:uppercase;color:{col['soft']};font-weight:400;opacity:0;animation:rise .7s cubic-bezier(.16,1,.3,1) 1.25s forwards}}
.name{{font-size:112px;font-weight:600;letter-spacing:-.02em;line-height:1;opacity:0;animation:rise .8s cubic-bezier(.16,1,.3,1) 1.4s forwards}}
.tag{{font-size:28px;color:{col['soft']};font-weight:300;opacity:0;animation:rise .7s cubic-bezier(.16,1,.3,1) 1.75s forwards}}
.url{{margin-top:14px;font-size:26px;font-weight:600;color:{col['ink']};opacity:0;animation:rise .7s cubic-bezier(.16,1,.3,1) 1.95s forwards;display:flex;align-items:center;gap:14px}}
.url i{{display:inline-block;width:36px;height:3px;background:{col['accent']};border-radius:2px}}
@keyframes rise{{from{{opacity:0;transform:translateY(14px)}}to{{opacity:1;transform:none}}}}
body:not(.go) *{{animation-play-state:paused!important}}
</style></head><body><div class="wrap">{word}<div class="txt">
<div class="line">{esc('line')}</div><div class="name">{esc('name')}</div>
{f'<div class="tag">{esc("tagline")}</div>' if c.get('tagline') else ''}
{f'<div class="url"><i></i>{esc("url")}</div>' if c.get('url') else ''}
</div></div>
<script>window.READY=false;const v=document.getElementById('m3d');
if(v){{v.addEventListener('canplaythrough',()=>{{window.READY=true}},{{once:true}});v.load()}}else{{document.fonts.ready.then(()=>window.READY=true)}}
window.GO=()=>{{document.body.classList.add('go');if(v)v.play()}};</script></body></html>"""


def render(cfg, FF, out_path):
    """Record the credits card to an MP4 (1920x1080, 30 fps, silent stereo track)."""
    from playwright.sync_api import sync_playwright
    c = resolve(cfg)
    work = os.path.join(cfg["_work"], "credits"); os.makedirs(work, exist_ok=True)
    clip = render_3d_clip(c, cfg["_work"], FF) if c["style"] == "3d" else None
    page_html = html(c, cfg, clip)
    secs = float(c["seconds"])
    frames = []
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1920, "height": 1080})
        pg.set_content(page_html); pg.wait_for_function("window.READY === true", timeout=60000); pg.wait_for_timeout(300)
        cdp = pg.context.new_cdp_session(pg)
        cdp.on("Page.screencastFrame", lambda e: (frames.append((e["metadata"]["timestamp"], e["data"])), cdp.send("Page.screencastFrameAck", {"sessionId": e["sessionId"]})))
        cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92, "maxWidth": 1920, "maxHeight": 1080, "everyNthFrame": 1})
        pg.wait_for_timeout(200); t0 = time.time(); pg.evaluate("window.GO()")
        while time.time() - t0 < secs:
            pg.wait_for_timeout(20)
        cdp.send("Page.stopScreencast"); b.close()
    fr = [(ts - t0, d) for ts, d in frames if ts - t0 >= -0.05]
    fdir = os.path.join(work, "frames"); shutil.rmtree(fdir, ignore_errors=True); os.makedirs(fdir)
    with open(os.path.join(fdir, "list.txt"), "w") as L:
        for n, (ts, d) in enumerate(fr):
            open(os.path.join(fdir, f"f{n:05d}.jpg"), "wb").write(base64.b64decode(d))
            nxt = fr[n + 1][0] if n + 1 < len(fr) else secs
            L.write(f"file 'f{n:05d}.jpg'\nduration {max(nxt - ts, 0.001):.4f}\n")
        L.write(f"file 'f{len(fr) - 1:05d}.jpg'\n")
    subprocess.run([FF, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(fdir, "list.txt"),
                    "-f", "lavfi", "-t", f"{secs:.3f}", "-i", "anullsrc=r=48000:cl=stereo",
                    "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-c:a", "aac", "-b:a", "192k",
                    "-t", f"{secs:.3f}", out_path], check=True)
    shutil.rmtree(fdir, ignore_errors=True)
    return out_path


if __name__ == "__main__":  # python credits.py <storyboard.json>  -> preview clip in .demo-work/<name>/segs/_credits.mp4
    sys.path.insert(0, HERE)
    import demo
    cfg = demo.load(sys.argv[1])
    os.makedirs(os.path.join(cfg["_work"], "segs"), exist_ok=True)
    print(render(cfg, demo.FF, os.path.join(cfg["_work"], "segs", "_credits.mp4")))
