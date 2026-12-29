"""Resolve storyboard-relative asset paths safely: no absolute, drive, UNC or parent-escaping paths."""
import os, re


def asset_path(cfg, rel, must_exist=False):
    """Return the real path of `rel` inside the storyboard folder, or raise SystemExit."""
    if not isinstance(rel, str) or not rel or os.path.isabs(rel) or re.match(r"^([A-Za-z]:|[\\/]{2})", rel):
        raise SystemExit(f"Asset path must be relative to the storyboard folder: {rel!r}")
    base = os.path.realpath(cfg["_dir"])
    p = os.path.realpath(os.path.join(base, rel))
    if os.path.commonpath([base, p]) != base:
        raise SystemExit(f"Asset path escapes the storyboard folder: {rel!r}")
    if must_exist and not os.path.isfile(p):
        raise SystemExit(f"Asset not found: {rel}")
    return p


def contained(base, rel):
    """Real path of URL path `rel` under `base`, or None if it escapes (used by the local HTTP routes)."""
    rel = rel.replace("\\", "/").lstrip("/")
    if re.match(r"^([A-Za-z]:|/)", rel):
        return None
    b = os.path.realpath(base)
    p = os.path.realpath(os.path.join(b, rel))
    return p if os.path.commonpath([b, p]) == b else None
