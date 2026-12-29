"""Title, section and diagram cards shown full-frame on the stage. Returns HTML; styles live in stage.html and stage/*.css."""
import os


def media(src):
    import re, urllib.parse
    return src if re.match(r"^(https?:|data:)", src) else "/__demo__/media/" + urllib.parse.quote(src.replace("\\", "/"))

def card_html(c, cfg):
    h = ""
    if c.get("title"):
        h += f"<h1>{c['title']}</h1>"
    if c.get("subtitle"):
        h += f"<p>{c['subtitle']}</p>"
    if c.get("steps"):
        h += "<ol>" + "".join(f"<li id=s{i}><b>{i + 1}</b><span>{t}</span></li>" for i, t in enumerate(c["steps"])) + "</ol>"
    if c.get("stats"):
        h += "<div class=stats>" + "".join(f"<div id=t{i}><b>{n}</b><span>{l}</span></div>" for i, (n, l) in enumerate(c["stats"])) + "</div>"
    if c.get("big"):
        h += f"<div class=big id=big>{c['big']}</div>"
    if c.get("image"):
        h += f"<div class=free><img src='{media(c['image'])}'></div>"
    if c.get("html_file"):
        h += "<div class=free>" + open(os.path.join(cfg["_dir"], c["html_file"]), encoding="utf-8").read() + "</div>"
    if c.get("html"):
        h += c["html"]
    if c.get("show_all"):
        h = h.replace("id=s", "class=on id=s").replace("id=t", "class=on id=t").replace("class=big", "class='big on'")
    return h
