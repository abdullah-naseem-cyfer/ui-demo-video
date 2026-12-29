"""Fetch brand logos from Simple Icons (CC0 SVG paths, https://simpleicons.org) and cache them for the stage.

    python -I icons.py <storyboard.json>            cache every brand the storyboard (and its media/*.json diagrams) names
    python -I icons.py <storyboard.json> aws stripe cache these slugs

Brands are named as "icon": "brand:<slug>" or "brand": "<slug>" (slugs as on simpleicons.org).
Cache: <storyboard dir>/.demo-work/icons/<slug>.json = {"path": <svg path d>, "hex": "#RRGGBB"}; the stage reads it via /__demo__/media/.
Some marks (several Microsoft, AWS, Slack, OpenAI) were withdrawn from Simple Icons at their owners' request; for those the stage
draws a clean monogram tile in the brand colour instead. Logos are trademarks: use them only to depict real integrations.
"""
import glob, json, os, re, sys, urllib.request

SVG = "https://cdn.jsdelivr.net/npm/simple-icons@latest/icons/{}.svg"
DATA = "https://cdn.jsdelivr.net/npm/simple-icons@latest/data/simple-icons.json"
ALIAS = {"gcp": "googlecloud", "google-cloud": "googlecloud", "postgres": "postgresql", "k8s": "kubernetes", "gcal": "googlecalendar",
         "google-calendar": "googlecalendar", "teams": "microsoftteams", "outlook": "microsoftoutlook", "azure": "microsoftazure", "aws": "amazonwebservices"}

# Official colours for marks the current Simple Icons data no longer lists.
HEX = {"linkedin": "#0A66C2", "amazonwebservices": "#FF9900", "microsoftazure": "#0078D4", "microsoftoutlook": "#0078D4", "microsoftteams": "#6264A7",
       "openai": "#10A37F", "salesforce": "#00A1E0", "slack": "#4A154B", "twilio": "#F22F46"}


def slug(s):
    s = s.strip().lower()
    return ALIAS.get(s, re.sub(r"[^a-z0-9]", "", s))


def wanted(sb):
    texts = [open(sb, encoding="utf-8").read()]
    texts += [open(f, encoding="utf-8").read() for f in glob.glob(os.path.join(os.path.dirname(sb), "media", "**", "*.json"), recursive=True)]
    found = set()
    for t in texts:
        found |= set(re.findall(r'"brand:([A-Za-z0-9 ._-]+)"', t)) | set(re.findall(r'"brand"\s*:\s*"([A-Za-z0-9 ._-]+)"', t))
    return sorted({slug(s) for s in found})


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "ui-demo-video-icons"}), timeout=20).read().decode("utf-8")


def colours(out):
    """slug -> hex from the Simple Icons data file, cached next to the icons."""
    f = os.path.join(out, "_simple-icons.json")
    if not os.path.exists(f):
        open(f, "w", encoding="utf-8").write(get(DATA))
    data = json.load(open(f, encoding="utf-8"))
    data = data.get("icons", data) if isinstance(data, dict) else data
    global LICENCES
    LICENCES = {(i.get("slug") or re.sub(r"[^a-z0-9]", "", i["title"].lower().replace("+", "plus").replace(".", "dot").replace("&", "and"))): i.get("license") for i in data}
    return {(i.get("slug") or re.sub(r"[^a-z0-9]", "", i["title"].lower().replace("+", "plus").replace(".", "dot").replace("&", "and"))): "#" + i["hex"] for i in data}


LICENCES = {}


def free(lic):
    """Simple Icons is CC0 as a set, but a few marks carry their own terms; skip non-commercial and share-alike ones."""
    t = (lic or {}).get("type", "") if isinstance(lic, dict) else ""
    return not re.search(r"NC|SA|GPL", t)


def fetch(s, hexes):
    try:
        svg = get(SVG.format(s))
    except Exception:
        return None
    d = re.search(r'<path[^>]*\sd="([^"]+)"', svg)
    return {"path": d.group(1), "hex": hexes.get(s) or HEX.get(s)} if d else None


def main(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    sb = argv[1]
    out = os.path.join(os.path.dirname(os.path.abspath(sb)), ".demo-work", "icons"); os.makedirs(out, exist_ok=True)
    hexes = colours(out)
    for s in [slug(a) for a in argv[2:]] or wanted(sb):
        f = os.path.join(out, s + ".json")
        if os.path.exists(f):
            print(s, "cached"); continue
        lic = LICENCES.get(s)
        if not free(lic):
            print(s, "skipped: its own licence", lic, "is not free to reuse"); continue
        got = fetch(s, hexes)
        if not got:
            print(s, "not in Simple Icons: the stage will draw a monogram tile"); continue
        json.dump(got, open(f, "w", encoding="utf-8")); print(s, "->", f)
        with open(os.path.join(out, "NOTICES.txt"), "a", encoding="utf-8") as n:
            n.write(f"{s}: Simple Icons (https://simpleicons.org), {'licence ' + str(lic) if lic else 'CC0'}. Trademark of its owner; use only to depict a real integration.\n")


if __name__ == "__main__":
    main(sys.argv)
