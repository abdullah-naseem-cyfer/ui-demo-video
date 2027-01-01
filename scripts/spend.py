"""What a film cost: a log of paid voice requests and step times, and the report made from it.

  python demo.py start  <storyboard.json>   mark the start of a film, before planning (the file need not exist yet)
  python demo.py report <storyboard.json>   time, audio and Claude usage so far -> .demo-work/<name>/cost-report.html
  python spend.py --selftest

The log is ~/.ui-demo-video/spend.jsonl (UI_DEMO_LEDGER overrides it). Claude usage is read from Claude Code's own
session logs on this computer. Prices: assets/prices.json, overridden by ~/.ui-demo-video/prices.json. The report is
for the maker, so it is never written next to the finished film.
"""
import contextlib, glob, html, json, os, re, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.join(os.path.expanduser("~"), ".ui-demo-video")
STEPS = ("check", "voice", "tts", "record", "sheet", "sync", "join", "all", "cost")
RUN = {"film": None, "scene": None, "run": f"{time.time():.3f}-{os.getpid()}"}  # what this process is working on


# ---------- the log ----------
def ledger():
    return os.environ.get("UI_DEMO_LEDGER") or os.path.join(HOME, "spend.jsonl")


def log(**row):
    """Append one row. A log that can't be written must never stop a film, so it only warns."""
    row = {"t": time.time(), "film": RUN["film"], "session": os.environ.get("CLAUDE_CODE_SESSION_ID"), **row}
    try:
        os.makedirs(os.path.dirname(os.path.abspath(ledger())), exist_ok=True)
        with open(ledger(), "a", encoding="utf-8") as f:  # ponytail: no lock; two processes ending in the same instant could lose a line
            f.write(json.dumps(row) + "\n")
    except OSError as e:
        print("  warning: could not write the cost log:", e)


def charge(provider, model, chars, headers, kind="voice"):
    """One paid request that succeeded. `billed` is the provider's own count, when it sends one."""
    billed = headers.get("character-cost")
    log(kind=kind, provider=provider, model=model, chars=chars, scene=RUN["scene"], run=RUN["run"],
        billed=float(billed) if re.fullmatch(r"\d+(\.\d+)?", billed or "") else None, gen=headers.get("X-Generation-Id"))


@contextlib.contextmanager
def timed(film, step):
    RUN["film"] = os.path.abspath(film); t0 = time.time()
    try:
        yield
    finally:
        log(kind="step", step=step, t=t0, sec=round(time.time() - t0, 2))


def jsonl(path):
    if os.path.exists(path):
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                if isinstance(d, dict):
                    yield d


def start(film):
    RUN["film"] = os.path.abspath(film); log(kind="step", step="start", sec=0)
    print("Started the clock for", RUN["film"])


# ---------- Claude Code's session logs ----------
def epoch(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def read_session(files, lo, hi):
    """-> (requests [(t, file, model, usage)], busy [(a, b)]) between lo and hi. A message is logged once per content
    block with the same usage, so it is counted once. Busy runs from each prompt to the last thing done before the
    next. A background job or helper reporting back is not a prompt: the time up to it was spent working."""
    seen, calls, busy = set(), [], []
    for f in files:
        a = b = None
        for d in jsonl(f):
            m = d.get("message")
            if d.get("type") not in ("user", "assistant") or not isinstance(m, dict) or not d.get("timestamp"):
                continue
            t, c = epoch(d["timestamp"]), m.get("content")
            origin = d.get("origin"); background = isinstance(origin, dict) and origin.get("kind") in ("task-notification", "peer")
            prompt = d["type"] == "user" and not background and not (isinstance(c, list) and any(isinstance(x, dict) and x.get("type") == "tool_result" for x in c))
            if prompt or a is None:
                if a is not None:
                    busy.append((a, b))
                a = t
            b = t
            u = m.get("usage"); key = (m.get("id"), d.get("requestId"))
            if u and lo <= t <= hi and key not in seen and m.get("model") != "<synthetic>":
                seen.add(key); calls.append((t, f, m.get("model") or "unknown", u))
        if a is not None:
            busy.append((a, b))
    return calls, [(max(a, lo), min(b, hi)) for a, b in busy if b > lo and a < hi]


def union(spans):
    out = []
    for a, b in sorted(spans):
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def claude_cost(model, u, prices):
    """API list price of one request, or None for a model without a price."""
    p = next((prices[k] for k in sorted(prices, key=len, reverse=True) if model.startswith(k)), None)
    if not p:
        return None
    w, split = u.get("cache_creation_input_tokens") or 0, u.get("cache_creation") or {}
    w1 = split.get("ephemeral_1h_input_tokens") or 0
    inp, read = u.get("input_tokens") or 0, u.get("cache_read_input_tokens") or 0
    usd = (inp * p["input"] + (u.get("output_tokens") or 0) * p["output"] + (w - w1) * p["write_5m"] + w1 * p["write_1h"] + read * p["read"]) / 1e6
    if u.get("speed") == "fast":
        usd *= p.get("fast", 1)
    if inp + w + read > p.get("long_over", float("inf")):
        usd *= p["long"]
    return usd * (1.1 if u.get("inference_geo") == "us" else 1)


# ---------- audio ----------
def load_prices():
    p = json.load(open(os.path.join(HERE, "..", "assets", "prices.json"), encoding="utf-8"))
    own = os.path.join(HOME, "prices.json")
    if os.path.exists(own):
        mine = json.load(open(own, encoding="utf-8"))
        for k in ("claude", "voice_per_1k_chars"):
            p[k].update(mine.get(k) or {})
        p["elevenlabs_per_1k_credits"] = mine.get("elevenlabs_per_1k_credits")
    return p


def openrouter_cost(gen):
    """The real charge for one OpenRouter request. Written from their API reference; not yet run against a live key."""
    import tts
    key = tts.find_key("OPENROUTER_API_KEY")
    if not (key and gen):
        return None
    try:
        q = urllib.request.Request("https://openrouter.ai/api/v1/generation?id=" + urllib.parse.quote(gen), headers={"Authorization": "Bearer " + key})
        return float(json.load(urllib.request.urlopen(q, timeout=20))["data"]["total_cost"])
    except Exception:
        return None


def audio_summary(rows, prices, credit=None, lookup=openrouter_cost):
    """Totals per provider and model. A scene voiced again in a later run is a retake."""
    first, out = {}, {}
    for r in sorted(rows, key=lambda r: r["t"]):
        a = out.setdefault((r["provider"], r["model"], r["kind"]), {"chars": 0, "retake_chars": 0, "retakes": set(), "billed": 0, "requests": 0, "usd": 0.0, "unpriced": 0})
        a["requests"] += 1; a["chars"] += r["chars"]; a["billed"] += r["billed"] or 0
        if r["kind"] == "voice" and first.setdefault(r["scene"], r["run"]) != r["run"]:
            a["retake_chars"] += r["chars"]; a["retakes"].add((r["scene"], r["run"]))
        usd = lookup(r.get("gen")) if r["provider"] == "openrouter" else None
        if r["provider"] == "elevenlabs" and credit is not None and r["billed"] is not None:
            usd = r["billed"] * credit / 1000
        if usd is None and r["kind"] == "voice":
            rate = prices.get(f"{r['provider']}/{r['model']}")
            usd = None if rate is None else r["chars"] * rate / 1000
        if usd is None:
            a["unpriced"] += 1
        else:
            a["usd"] += usd
    return out


# ---------- the report ----------
def collect(film, prices, root=None):
    film = os.path.abspath(film); same = lambda p: os.path.normcase(p or "") == os.path.normcase(film)
    everything = list(jsonl(ledger())); mine = [r for r in everything if same(r.get("film"))]
    if not mine:
        raise SystemExit(f"Nothing is logged for {film}. Films made before the cost log existed can't be reported.")
    root = root or os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude"), "projects")
    end = lambda r: r["t"] + (r.get("sec") or 0)
    windows, spans, who, others, missing = [], [], {}, set(), False
    for sid in dict.fromkeys(r["session"] for r in mine):
        rs = [r for r in mine if r["session"] == sid]; lo, hi = min(r["t"] for r in rs), max(map(end, rs))
        windows.append((lo, hi)); spans += [(r["t"], end(r)) for r in rs if r.get("sec")]
        main = glob.glob(os.path.join(root, "*", glob.escape(sid) + ".jsonl")) if sid else []
        if not main:
            missing = True; continue
        helpers = [f for m in main for f in glob.glob(os.path.join(glob.escape(m[:-6]), "**", "agent-*.jsonl"), recursive=True)]
        calls, busy = read_session(main + helpers, lo, hi); spans += busy
        for _, f, model, u in calls:
            w = who.setdefault((f in helpers, f if f in helpers else "", model), {"requests": 0, "out": 0, "in": 0, "write": 0, "read": 0, "usd": 0.0, "unpriced": 0})
            usd = claude_cost(model, u, prices["claude"]); w["requests"] += 1
            for k, src in (("out", "output_tokens"), ("in", "input_tokens"), ("write", "cache_creation_input_tokens"), ("read", "cache_read_input_tokens")):
                w[k] += u.get(src) or 0
            w["usd"] += usd or 0; w["unpriced"] += usd is None
        others |= {r["film"] for r in everything if r.get("film") and not same(r["film"]) and (r.get("provider") or r.get("step") in ("start", "record", "join", "all")) and r["session"] == sid and lo <= r["t"] <= hi}
    claude = []
    for (is_helper, f, model), w in who.items():
        name = "Main session"
        if is_helper:
            try:
                name = json.load(open(f[:-6] + ".meta.json", encoding="utf-8")).get("description") or "Helper agent"
            except (OSError, ValueError):
                name = "Helper agent"
        claude.append({"name": name, "helper": is_helper, "model": model, **w})
    spans, windows = union(spans), union(windows)
    # paid requests outside a film (a generated sting) count when they fall inside its window
    paid = [r for r in everything if r.get("provider") and (same(r.get("film")) or not r.get("film") and any(a <= r["t"] <= b for a, b in windows))]
    steps = {}
    for r in mine:
        if r["kind"] == "step" and r["step"] != "start":
            s = steps.setdefault(r["step"], [0, 0.0]); s[0] += 1; s[1] += r["sec"]
    total, working = (sum(b - a for a, b in x) for x in (windows, spans))
    audio = audio_summary(paid, prices["voice_per_1k_chars"], prices.get("elevenlabs_per_1k_credits"))
    return {"film": film, "audio": audio, "claude": sorted(claude, key=lambda c: (c["helper"], -c["usd"])), "steps": steps,
            "total": total, "working": working, "windows": windows, "spans": spans, "others": sorted(others), "missing": missing,
            "started": any(r.get("step") == "start" for r in mine), "checked": prices["checked"], "credit": prices.get("elevenlabs_per_1k_credits"),
            "audio_usd": sum(a["usd"] for a in audio.values()), "claude_usd": sum(c["usd"] for c in claude),
            "unpriced": any(x["unpriced"] for x in [*audio.values(), *claude])}


def clock(s):
    s = round(s); h, m = divmod(s // 60, 60)
    return f"{h} h {m:02d} min" if h else f"{m} min {s % 60:02d} s" if m else f"{s} s"


def money(x):
    return f"${x:.2f}" if x >= 0.01 or not x else "under $0.01"


def notes(r):
    out = ["Claude dollars are what these tokens cost at API list prices. On a Claude subscription you are not billed this amount.",
           f"Audio dollars use {'your own credit price' if r['credit'] is not None else 'the public API price, not your plan'}. Prices were checked on {r['checked']}; your own go in {os.path.join(HOME, 'prices.json')}.",
           "Command times are added up, so commands that ran side by side can come to more than the time that passed.",
           "The count stops at the last logged step, so the closing message and this report are not in it."]
    if not r["started"]:
        out.insert(0, "No start was marked, so planning before the first command is not counted.")
    if r["others"]:
        out.insert(0, "Time and tokens are shared with other films made in the same session and period: " + ", ".join(os.path.basename(os.path.dirname(o)) + "/" + os.path.basename(o) for o in r["others"]) + ".")
    if r["missing"]:
        out.insert(0, "Some steps ran outside Claude Code, or their session log is gone, so their tokens are missing.")
    if r["unpriced"]:
        out.insert(0, "Something used has no price in the price file, so the total is too low.")
    return out


def lines(r):
    """The report as (label, detail, usd|None) rows, shared by the chat summary and the page."""
    audio = []
    for (prov, model, kind), a in r["audio"].items():
        d = f"{a['chars']:,} characters in {a['requests']} requests" if kind == "voice" else f"{a['requests']} requests"
        if a["billed"]:
            d += f", {a['billed']:,.0f} credits billed"
        if kind == "voice":
            d += f", {len(a['retakes'])} scene retakes ({a['retake_chars']:,} characters)" if a["retakes"] else ", no retakes"
        audio.append((f"{prov} {model}" + ("" if kind == "voice" else f" ({kind})"), d, None if a["unpriced"] == a["requests"] else a["usd"]))
    k = lambda n: f"{n / 1e6:.1f}M" if n >= 1e6 else f"{n / 1e3:.1f}k" if n >= 1000 else str(n)
    claude = [(f"{c['name']} ({c['model'].replace('claude-', '')})", f"{k(c['out'])} tokens written, {k(c['in'] + c['write'])} read new, {k(c['read'])} re-read from cache",
               None if c["unpriced"] == c["requests"] else c["usd"]) for c in r["claude"]]
    return audio, claude


PIXELS = {"0": "111101101101111", "1": "010110010010111", "2": "111001111100111", "3": "111001111001111", "4": "101101111001001",
          "5": "111100111001111", "6": "111100111101111", "7": "111001001001001", "8": "111101111101111", "9": "111101111001111",
          "$": "011110010011110", ".": "00001"}


def big(text):
    """Digits three lines tall: 5 pixel rows, two to a character."""
    rows = [""] * 3
    for ch in text:
        p = PIXELS[ch]; w = len(p) // 5; p += "0" * w
        for y in range(3):
            rows[y] += "".join(" ▀▄█"[int(p[2 * y * w + x]) + 2 * int(p[(2 * y + 1) * w + x])] for x in range(w)) + " "
    return rows


def card(r, title, length, width=58):
    """The result at a glance, for the terminal and the chat. Everything else is on the page."""
    fit = lambda s, n: s if len(s) <= n else s[:n - 1] + "…"
    line = lambda s="": "│   " + fit(s, width - 6).ljust(width - 6) + "   │"
    total = r["audio_usd"] + r["claude_usd"]; rough = lambda s: f"{s:.0f} s" if s < 60 else clock(round(s / 60) * 60).replace(" 00 s", "")
    def row(name, usd, items):
        k = round(22 * usd / total) if total else 0; k = max(k, 1) if usd else 0
        end = money(usd) if not items or any(x["unpriced"] < x["requests"] for x in items) else "no price"
        return line(f"{name:9}{'━' * k}{'─' * (22 - k)}{end:>13}")
    voice = [a for (_, _, k), a in r["audio"].items() if k == "voice"]; written = sum(c["out"] for c in r["claude"])
    chars, retakes = sum(a["chars"] for a in voice), sum(len(a["retakes"]) for a in voice)
    helpers = len({(c["name"], c["helper"]) for c in r["claude"] if c["helper"]}); many = lambda n, w: f"{n or 'no'} {w}{'' if n == 1 else 's'}"
    wait = r["total"] - r["working"]
    side = ["at least" if r["unpriced"] or r["missing"] else "", f"for a {length // 60}:{length % 60:02d} film" if length else "so far", f"made in {rough(r['total'])}"]
    out = ["╭─ ui-demo-video " + "─" * (width - 16) + "╮", line(), line(title), line()] + [line(f"{a}   {b}") for a, b in zip(big(f"${total:.2f}"), side)]
    out += [line(), row("Claude", r["claude_usd"], r["claude"]), row("Voice", r["audio_usd"], list(r["audio"].values())), line()]
    out += [line(f"{chars:,} characters spoken, {many(retakes, 'retake')}"), line(f"{written:,} tokens written, {many(helpers, 'helper')}")]
    out += ([line(f"{rough(wait)} of the time was waiting for you")] if wait >= 60 else []) + [line()]
    return "\n".join(out + ["╰" + "─" * width + "╯"])


def page(r, title, length):
    e, usd = html.escape, lambda x: "no price" if x is None else money(x)
    audio, claude = lines(r); lo, hi = r["windows"][0][0], r["windows"][-1][1]; span = max(hi - lo, 1)
    bar = "".join(f'<i style="left:{(a - lo) / span * 100:.3f}%;width:{max((b - a) / span * 100, 0.15):.3f}%"></i>' for a, b in r["spans"])
    rows = lambda xs, none: "".join(f"<tr><th scope=row>{e(a)}</th><td>{e(b)}</td><td class=n>{usd(c)}</td></tr>" for a, b, c in xs) or f"<tr><td colspan=3>{none}</td></tr>"
    steps = "".join(f"<tr><th scope=row>{e(k)}</th><td>{n} run{'s' * (n > 1)}</td><td class=n>{clock(s)}</td></tr>" for k, (n, s) in r["steps"].items())
    day = lambda t: time.strftime("%d %b %Y, %H:%M", time.localtime(t))
    return f"""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Cost of {e(title)}</title>
<style>
:root{{--ink:#16314a;--soft:#566b7d;--line:#d5dde4;--work:#1b7f79;--idle:#e6ebef}}
*{{box-sizing:border-box}}body{{margin:0;background:#fff;color:var(--ink);font:16px/1.5 "Segoe UI Variable Text","Segoe UI",system-ui,sans-serif}}
main{{max-width:860px;margin:0 auto;padding:48px 24px 64px}}h1{{font-size:30px;line-height:1.2;font-weight:600;margin:0 0 4px;overflow-wrap:anywhere}}
h2{{font-size:19px;font-weight:600;margin:40px 0 6px}}p{{margin:0}}.sub,li,td{{color:var(--soft)}}
.bar{{position:relative;height:44px;background:var(--idle);margin:32px 0 8px;border-radius:4px;overflow:hidden}}.bar i{{position:absolute;top:0;bottom:0;background:var(--work)}}
.ends{{display:flex;justify-content:space-between;gap:16px;font-size:14px;color:var(--soft)}}
.key b{{color:var(--work)}}table{{width:100%;border-collapse:collapse}}th,td{{text-align:left;padding:10px 16px 10px 0;border-bottom:1px solid var(--line);vertical-align:top;font-weight:400}}
th{{width:36%}}.n{{text-align:right;padding-right:0;white-space:nowrap;color:var(--ink);font-variant-numeric:tabular-nums}}
.total th,.total td{{border:0;font-size:22px;font-weight:600;color:var(--ink);padding-top:18px}}ul{{margin:40px 0 0;padding-left:18px;font-size:14px}}li{{margin:4px 0;max-width:76ch}}
@media(max-width:560px){{th,td{{display:block;width:auto;border:0;padding:2px 0}}tr{{display:block;padding:10px 0;border-bottom:1px solid var(--line)}}.n{{text-align:left}}}}
</style><main><h1>{e(title)}</h1><p class=sub>{f"{length // 60:.0f}:{length % 60:02.0f} film, made" if length else "Made"} {day(lo)} to {day(hi)}</p>
<div class=bar role=img aria-label="Working time across the whole period">{bar}</div><div class=ends><span>{day(lo)}</span><span>{day(hi)}</span></div>
<p class=key style="margin-top:12px"><b>{clock(r['working'])} working</b>, {clock(max(r['total'] - r['working'], 0))} waiting for you, {clock(r['total'])} in all</p>
<h2>Audio</h2><table>{rows(audio, "No paid audio.")}</table><h2>Claude</h2><table>{rows(claude, "No Claude usage found.")}
<tr class=total><th scope=row colspan=2>Total{", at least" if r["unpriced"] or r["missing"] else ""}</th><td class=n>{money(r['audio_usd'] + r['claude_usd'])}</td></tr></table>
<h2>Commands</h2><table>{steps}</table><ul>{"".join(f"<li>{e(n)}</li>" for n in notes(r))}</ul></main></html>"""


def report(film):
    film = os.path.abspath(film); r = collect(film, load_prices()); name = os.path.splitext(os.path.basename(film))[0]; length = 0; title = os.path.basename(os.path.dirname(film))
    if os.path.exists(film):
        import tts
        from safepath import asset_path
        cfg = json.load(open(film, encoding="utf-8")); cfg["_dir"] = os.path.dirname(film)
        video = asset_path(cfg, cfg.get("output", "demo.mp4")); title = os.path.splitext(os.path.basename(video))[0]
        if os.path.exists(video):
            length = tts.duration(__import__("imageio_ffmpeg").get_ffmpeg_exe(), video)
    out = os.path.join(os.path.dirname(film), ".demo-work", name, "cost-report.html"); os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(page(r, title, round(length)))
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # a Windows pipe defaults to cp1252, which has no block characters
    print(card(r, title, round(length)))
    for n in notes(r)[:-4]:  # only what is unusual about this film; the standing notes are on the page
        print("Note:", n)
    print("Claude is priced at API rates, not what a subscription bills. Full report:", out)


def selftest():
    import tempfile
    prices = json.load(open(os.path.join(HERE, "..", "assets", "prices.json"), encoding="utf-8")); M = 1_000_000
    near = lambda a, b: abs(a - b) < 1e-6
    c = prices["claude"]
    assert near(claude_cost("claude-opus-5-6", {"input_tokens": M, "output_tokens": M, "cache_read_input_tokens": M, "cache_creation_input_tokens": 2 * M, "cache_creation": {"ephemeral_1h_input_tokens": M}}, c), 4 + 20 + .2 + 5 + 8)
    assert near(claude_cost("claude-opus-5-6", {"output_tokens": M, "speed": "fast"}, c), 40) and claude_cost("claude-new-9", {}, c) is None
    assert near(claude_cost("claude-haiku-5-5-20261001", {"input_tokens": M}, c), .5) and near(claude_cost("claude-haiku-5-5", {"input_tokens": 1000}, c), .0001)
    with tempfile.TemporaryDirectory() as d:
        os.environ["UI_DEMO_LEDGER"] = os.path.join(d, "l.jsonl"); film, other = os.path.join(d, "a", "s.json"), os.path.join(d, "b", "s.json")
        iso = lambda t: datetime.fromtimestamp(t, timezone.utc).isoformat()
        T = 1_800_000_000; paid = dict(kind="voice", provider="elevenlabs", model="eleven_v3", billed=100.0, gen=None, film=film, session="S")
        log(kind="step", step="start", sec=0, film=film, session="S", t=T)
        log(**paid, chars=100, scene="x", run="1", t=T + 10); log(**paid, chars=50, scene="x", run="1", t=T + 11)   # two requests, one take
        log(**paid, chars=100, scene="x", run="2", t=T + 20)                                                     # a retake
        log(kind="step", step="record", sec=50, film=film, session="S", t=T + 150)
        os.makedirs(os.path.join(d, "p", "proj", "S", "subagents"))
        say = lambda t, i, n=M: {"type": "assistant", "timestamp": iso(t), "requestId": "r" + i, "message": {"id": i, "model": "claude-opus-5-6", "content": [], "usage": {"output_tokens": n}}}
        ask = lambda t, c: {"type": "user", "timestamp": iso(t), "message": {"content": c}}
        write = lambda f, rs: open(os.path.join(d, "p", "proj", f), "w", encoding="utf-8").write("\n".join(map(json.dumps, rs)))
        write("S.jsonl", [ask(T - 50, "before"), say(T - 40, "0"), ask(T, "go"), say(T + 5, "1"), say(T + 6, "1"), ask(T + 30, [{"type": "tool_result"}]), say(T + 40, "2"), ask(T + 190, "more"), say(T + 191, "3"), {**ask(T + 198, "done"), "origin": {"kind": "task-notification"}}, say(T + 900, "4")])
        write("S/subagents/agent-h.jsonl", [ask(T + 30, "help"), say(T + 60, "h")]); write("S/subagents/agent-h.meta.json", [{"description": "Critic"}])
        r = collect(film, prices, os.path.join(d, "p"))
        a = r["audio"][("elevenlabs", "eleven_v3", "voice")]
        assert (a["chars"], a["retake_chars"], len(a["retakes"])) == (250, 100, 1) and near(r["audio_usd"], .02), a
        assert near(collect(film, {**prices, "elevenlabs_per_1k_credits": .1}, os.path.join(d, "p"))["audio_usd"], .03)  # your own credit price wins
        assert [(x["name"], x["out"]) for x in r["claude"]] == [("Main session", 3 * M), ("Critic", M)] and near(r["claude_usd"], 80), r["claude"]
        assert near(r["total"], 200) and near(r["working"], 110), (r["total"], r["working"])  # 0-60 and 150-200
        _, busy = read_session([os.path.join(d, "p", "proj", "S.jsonl")], T, T + 200)
        assert busy[-1] == (T + 190, T + 200), busy  # waiting on a background job is work
        assert not r["others"] and not r["unpriced"] and r["started"]
        log(kind="step", step="cost", sec=0, film=d, session="S", t=T + 99); log(kind="step", step="record", sec=1, film=other, session="S", t=T + 100); log(**{**paid, "model": "new"}, chars=9, scene="y", run="3", t=T + 100)
        r = collect(film, prices, os.path.join(d, "p")); assert r["others"] == [other] and r["unpriced"] and "&lt;b&gt;" in page(r, "<b>", 61)
        pic = card(r, "A very long film title " * 5, 61).split("\n")
        assert len({len(x) for x in pic}) == 1, pic
    print("spend selftest: PASS")


if __name__ == "__main__":
    selftest() if sys.argv[1:] == ["--selftest"] else print(__doc__)
