"""PieCyfer mark as exact geometry (600x600 box), redrawn from the site's logo.

Two ring segments (an open ring and a cut ring forming a "P") plus the blue dot.
Used to write mark.svg and to build the 3D logo in Blender.
"""
import math

C, R_OUT, R_IN = 300.0, 290.0, 170.0
GREY, BLUE = "#6e6f73", "#3469b3"
DOT_R = 117.0


def _pt(r, deg):
    a = math.radians(deg)
    return (C + r * math.cos(a), C + r * math.sin(a))  # SVG coordinates: y grows downward


def _arc(r, a0, a1, n=72):
    return [_pt(r, a0 + (a1 - a0) * i / n) for i in range(n + 1)]


def _cap(a, n=24, flip=False):
    """Round end cap at angle a (semicircle on the ring's centreline)."""
    cx, cy = _pt((R_OUT + R_IN) / 2, a)
    rr = (R_OUT - R_IN) / 2
    base = math.radians(a)
    pts = []
    for i in range(n + 1):
        t = base + (math.pi * i / n) * (1 if not flip else -1)
        pts.append((cx + rr * math.cos(t), cy + rr * math.sin(t)))
    return pts


def piece_a():
    """Open ring: round cap at the top right, over the top and down the left, cut flat at x=128."""
    a_cap, a_end = -59.0, 126.4        # outer edge meets x=128 at 126.4 degrees
    outer = _arc(R_OUT, a_cap, a_end - 360)          # counter-clockwise: -61 -> -233.6 (== 126.4)
    cut = [(128.0, outer[-1][1]), (128.0, C)]
    inner = _arc(R_IN, 180.0 - 360, a_cap)           # -180 -> -61 back towards the cap
    return outer + cut + inner + _cap_join(a_cap, +1)


def piece_b():
    """Cut ring: round cap at the right, down and round the bottom, cut flat at x=185."""
    a_cap, a_out_end, a_in_end = -28.5, 113.4, 132.6
    outer = _arc(R_OUT, a_cap, a_out_end)
    cut = [(185.0, outer[-1][1]), (185.0, _pt(R_IN, a_in_end)[1])]
    inner = _arc(R_IN, a_in_end, a_cap)
    return outer + cut + inner + _cap_join(a_cap, -1)


def _cap_join(a, bulge, n=24):
    """Round cap at angle a, from the inner edge to the outer edge, bulging towards angle a + bulge (+1/-1)."""
    cx, cy = _pt((R_OUT + R_IN) / 2, a)
    rr = (R_OUT - R_IN) / 2
    ix, iy = _pt(R_IN, a)
    start = math.atan2(iy - cy, ix - cx)
    ar = math.radians(a)
    tx, ty = -math.sin(ar) * bulge, math.cos(ar) * bulge          # tangent pointing towards the gap
    s = +1 if math.cos(start + math.pi / 2) * tx + math.sin(start + math.pi / 2) * ty > 0 else -1
    return [(cx + rr * math.cos(start + s * math.pi * i / n), cy + rr * math.sin(start + s * math.pi * i / n)) for i in range(1, n)]


def path_d(pts):
    return "M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in pts) + " Z"


def svg(mono=None):
    g = mono or GREY
    b = mono or BLUE
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 600">'
            f'<path id="pc-a" fill="{g}" d="{path_d(piece_a())}"/>'
            f'<path id="pc-b" fill="{g}" d="{path_d(piece_b())}"/>'
            f'<circle id="pc-dot" cx="{C}" cy="{C}" r="{DOT_R}" fill="{b}"/></svg>')


if __name__ == "__main__":
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    open(os.path.join(here, "mark.svg"), "w").write(svg())
    open(os.path.join(here, "mark-white.svg"), "w").write(svg("#ffffff"))
    print("wrote mark.svg, mark-white.svg")
