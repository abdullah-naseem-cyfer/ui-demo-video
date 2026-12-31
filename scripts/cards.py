"""Full-frame cards: title, section, compare, stats, checklist, agenda, timeline, quote, big number.

card_html(c, cfg) returns HTML for D.card(). Styles: stage.html + stage/cards.css; count-up and agenda logic: stage/cards.js.
Reveal ids: step:N -> #sN, stat:N -> #tN, big -> #big, left/right -> #left/#right (see references/themes.md).
Parts with class "rv" are hidden until revealed; "rd" parts are shown dimmed and light up when revealed.
Titles and text accept simple HTML (<br>, <b>), as before.
"""
import os
import re


def media(src):
    import urllib.parse
    return src if re.match(r"^(https?:|data:)", src) else "/__demo__/media/" + urllib.parse.quote(src.replace("\\", "/"))


ARROW = re.compile(r"\s*(?:→|->)\s*")


def num(v):
    """A stat value -> HTML that cards.js counts up: "309" counts 0->309, "6 → 2" shows "6 →" and counts 6->2."""
    v = str(v)
    parts = ARROW.split(v, maxsplit=1)
    if len(parts) == 2:
        a, b = parts
        m = re.search(r"-?\d[\d,]*\.?\d*", a)
        frm = f" data-from='{m.group().replace(',', '')}'" if m else ""
        return f"<span class=from>{a}</span><span class=arr>→</span><span class=to data-count='{b}'{frm}>{b}</span>"
    return f"<span data-count='{v}'>{v}</span>"


def card_html(c, cfg):
    lay = c.get("layout", "title")
    on = bool(c.get("show_all"))
    k = {"n": 0}

    def rise():  # staggered entrance order
        k["n"] += 1
        return f" style='--i:{k['n']}'"

    def rv(cls=""):  # hidden until revealed, unless show_all
        return f"class='{cls} rise'{rise()}" if on else f"class='{cls} rv'"

    def rd(cls=""):  # dimmed until revealed
        return f"class='{cls} rd{' on' if on else ''}'"

    def head(default_kicker=""):
        h = ""
        if c.get("kicker") or default_kicker:
            h += f"<div class='kick rise'{rise()}>{c.get('kicker') or default_kicker}</div>"
        if c.get("title"):
            h += f"<h1 class=rise{rise()}>{c['title']}</h1>"
        if c.get("subtitle"):
            h += f"<p class='sub rise'{rise()}>{c['subtitle']}</p>"
        return h

    def stat_cells(stats):
        out = ""
        for i, s in enumerate(stats):
            note = f"<i>{s[2]}</i>" if len(s) > 2 else ""
            out += f"<div {rv('stat')} id=t{i}><b>{num(s[0])}</b><span>{s[1]}</span>{note}</div>"
        return out

    if lay == "section":
        h = f"<div class='cd cd-section'><div class='kick rise'{rise()}>{c.get('kicker', '')}</div>"
        h += f"<div class='rule rise'{rise()}></div><h1 class=rise{rise()}>{c.get('title', '')}</h1>"
        if c.get("subtitle"):
            h += f"<p class='sub rise'{rise()}>{c['subtitle']}</p>"
        return h + "</div>"

    if lay == "compare":
        def col(side, d):
            d = d or {}
            pts = "".join(f"<li>{p}</li>" for p in d.get("points", []))
            img = f"<img src='{media(d['image'])}' alt=''>" if d.get("image") else ""
            ttl = f"<h3>{d['title']}</h3>" if d.get("title") else ""
            return f"<div {rv('col col-' + ('right' if side == c.get('emphasis', 'right') else 'left'))} id={side}><div class=lab>{d.get('label', '')}</div>{ttl}{img}<ul>{pts}</ul></div>"
        return (f"<div class='cd cd-compare'>{head()}<div class=cols>{col('left', c.get('left'))}"
                f"<div class='mid rise'{rise()}>→</div>{col('right', c.get('right'))}</div></div>")

    if lay == "stats":
        n = len(c.get("stats", []))
        return f"<div class='cd cd-stats'>{head()}<div class='grid g{min(max(n, 1), 4)}'>{stat_cells(c.get('stats', []))}</div></div>"

    if lay == "checklist":
        items = "".join(
            f"<div {rd('ck')} id=s{i}><svg viewBox='0 0 24 24'><path d='M5 12.5l4.5 4.5L19 7.5'/></svg><span>{t}</span></div>"
            for i, t in enumerate(c.get("items", [])))
        return f"<div class='cd cd-checklist'>{head()}<div class='list rise'{rise()}>{items}</div></div>"

    if lay == "agenda":
        cur = c.get("current", -1)
        items = "".join(
            f"<div class='ag rd rise{' on' if i == cur else ''}{' done' if 0 <= i < cur else ''}' id=s{i}{rise()}>"
            f"<b>{i + 1:02d}</b><span>{t}</span></div>" for i, t in enumerate(c.get("items", [])))
        return f"<div class='cd cd-agenda'>{head('Agenda')}<div class=list>{items}</div></div>"

    if lay == "timeline":
        steps = c.get("steps", [])
        cells = ""
        for i, s in enumerate(steps):
            s = s if isinstance(s, dict) else {"title": s}
            lab = f"<em>{s['label']}</em>" if s.get("label") else ""
            txt = f"<span>{s['text']}</span>" if s.get("text") else ""
            cells += f"<div {rd('tl')} id=s{i}><div class=dot></div>{lab}<strong>{s.get('title', '')}</strong>{txt}</div>"
        return f"<div class='cd cd-timeline'>{head()}<div class='track rise'{rise()}>{cells}</div></div>"

    if lay == "quote":
        av = f"<img src='{media(c['avatar'])}' alt=''>" if c.get("avatar") else ""
        return (f"<div class='cd cd-quote'><div class='qm rise'{rise()}>“</div>"
                f"<blockquote class=rise{rise()}>{c.get('quote', '')}</blockquote>"
                f"<div class='who rise'{rise()}>{av}<div><b>{c.get('name', '')}</b><span>{c.get('role', '')}</span></div></div></div>")

    if lay == "big":
        lab = f"<p class=lab>{c['label']}</p>" if c.get("label") else ""
        return f"<div class='cd cd-big'>{head()}<div {rv('bn')} id=big><b>{num(c.get('value', ''))}</b>{lab}</div></div>"

    # title (default): the original keys, all still supported
    mark = f"<img class='mark rise'{rise()} src='{media(c['logo'])}' alt=''>" if c.get("logo") else ""
    h = f"<div class='cd cd-title'>{mark}{head()}"
    if c.get("steps"):
        h += "<ol>" + "".join(f"<li {rv('st')} id=s{i}><b>{i + 1}</b><span>{t}</span></li>" for i, t in enumerate(c["steps"])) + "</ol>"
    if c.get("stats"):
        h += f"<div class=stats>{stat_cells(c['stats'])}</div>"
    if c.get("big"):
        h += f"<div {rv('big')} id=big>{num(c['big'])}</div>"
    if c.get("image"):
        h += f"<div class='free rise'{rise()}><img src='{media(c['image'])}' alt=''></div>"
    if c.get("html_file"):
        h += "<div class=free>" + open(os.path.join(cfg["_dir"], c["html_file"]), encoding="utf-8").read() + "</div>"
    if c.get("html"):
        h += c["html"]
    return h + "</div>"


if __name__ == "__main__":
    assert "data-from='6'" in num("6 → 2") and "data-count='2'" in num("6 -> 2")
    assert "data-count='$1.2M'" in num("$1.2M")
    t = card_html({"title": "T", "steps": ["a"], "stats": [["3", "x"]], "big": "9"}, {})
    assert "id=s0" in t and "id=t0" in t and "id=big" in t and " rv'" in t
    assert "class='mark rise'" in card_html({"title": "T", "logo": "media/logo.png"}, {})
    assert " rv'" not in card_html({"title": "T", "steps": ["a"], "show_all": True}, {})
    for lay in ("section", "compare", "stats", "checklist", "agenda", "timeline", "quote", "big"):
        assert "cd-" + lay in card_html({"layout": lay}, {}), lay
    print("ok")
