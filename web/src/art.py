"""Draws the baggage hall. Everything is a set of flat shapes, seen from above at an angle.

WhyNotFound website, by Harikant Sharma.
"""
from math import cos, pi, sin

U = 53


def f(n):
    return f"{n:.1f}".rstrip("0").rstrip(".")


class Iso:
    def __init__(self, ox, oy, u=U):
        self.ox, self.oy, self.u = ox, oy, u

    def p(self, x, y, z=0):
        return (self.ox + (x - y) * self.u * .866, self.oy + (x + y) * self.u * .5 - z * self.u)

    def poly(self, points, cls, extra=""):
        pts = " ".join(f"{f(a)},{f(b)}" for a, b in (self.p(*q) for q in points))
        return f'<polygon class="{cls}" points="{pts}" {extra}/>'

    def box(self, x, y, z, w, d, h, c):
        """Three visible faces: top, the side along x (left), the side along y (right)."""
        return (self.poly([(x, y + d, z), (x + w, y + d, z), (x + w, y + d, z + h), (x, y + d, z + h)], f"{c} l")
                + self.poly([(x + w, y, z), (x + w, y + d, z), (x + w, y + d, z + h), (x + w, y, z + h)], f"{c} r")
                + self.poly([(x, y, z + h), (x + w, y, z + h), (x + w, y + d, z + h), (x, y + d, z + h)], f"{c} t"))

    def on(self, plane, x, y, z=0):
        a, b = self.p(x, y, z)
        m = {"x": ".866,.5,0,1", "y": ".866,-.5,0,1", "floor": ".866,.5,-.866,.5", "floory": ".866,-.5,.866,.5"}[plane]
        return f'transform="matrix({m},{f(a)},{f(b)})"'


def track(x, y, w, d, r, n=14):
    """Points round a rectangle with round ends."""
    out = []
    for cx, cy, start in ((x + w - r, y + r, -pi / 2), (x + w - r, y + d - r, 0),
                          (x + r, y + d - r, pi / 2), (x + r, y + r, pi)):
        for i in range(n + 1):
            a = start + pi / 2 * i / n
            out.append((cx + r * cos(a), cy + r * sin(a)))
    return out


W, D, H = 6.6, 2.7, .5


def belt(iso, y, number, name, lit=True, x=0):
    outer, inner = track(x, y, W, D, D / 2), track(x + .86, y + .86, W - 1.72, D - 1.72, (D - 1.72) / 2)
    base = track(x - .12, y - .12, W + .24, D + .24, D / 2 + .12)
    s = iso.poly([(a + .1, b + .5, 0) for a, b in base], "shade")
    for i in range(18):  # the side wall, drawn as a stack so that it stays one clean shape
        s += iso.poly([(a, b, H * i / 18) for a, b in outer], "beltside")
    s += iso.poly([(a, b, H) for a, b in outer], "rim")
    s += iso.poly([(a, b, H + .01) for a, b in track(x + .07, y + .07, W - .14, D - .14, D / 2 - .07)], "rubber")
    mid = track(x + .43, y + .43, W - .86, D - .86, (D - .86) / 2)
    line = " ".join(f"{f(a)},{f(b)}" for a, b in (iso.p(a, b, H) for a, b in mid + mid[:1]))
    s += f'<polyline class="slats" points="{line}"/>'
    s += iso.poly([(a, b, H) for a, b in inner], "rim")
    s += iso.poly([(a, b, H + .08) for a, b in track(x + .93, y + .93, W - 1.86, D - 1.86, (D - 1.86) / 2)], "island")
    return s, sign(iso, x + W / 2, y + D / 2, number, name, lit)


def sign(iso, cx, cy, number, name, lit):
    c, off = ("sign", "") if lit else ("signoff", " off")
    s = iso.box(cx - .06, cy - .06, H, .12, .12, 1.25, "steel")
    s += iso.box(cx - 1.55, cy - .1, H + 1.2, 3.1, .2, 1.02, c)
    s += (f'<g {iso.on("x", cx - 1.55, cy + .1, H + 2.22)}><text class="signno{off}" x="{f(.16*iso.u)}" y="{f(.78*iso.u)}">{number}</text>'
          f'<text class="signname{off}" x="{f(.86*iso.u)}" y="{f(.47*iso.u)}">{name[0]}</text>'
          f'<text class="signpath{off}" x="{f(.86*iso.u)}" y="{f(.76*iso.u)}">{name[1]}</text></g>')
    return s


def case(iso, x, y, z, c, w=.95, d=.42, h=.8, tag=False, inside=""):
    s = iso.box(x, y, z + .06, w, d, h, "case " + c)
    for t in (.24, .7):
        s += iso.poly([(x + w * t, y + d, z + .06), (x + w * t + .07, y + d, z + .06), (x + w * t + .07, y + d, z + h + .06), (x + w * t, y + d, z + h + .06)], "strap")
        s += iso.poly([(x + w * t, y, z + h + .06), (x + w * t + .07, y, z + h + .06), (x + w * t + .07, y + d, z + h + .06), (x + w * t, y + d, z + h + .06)], "strap")
    a, b = iso.p(x + w * .36, y + d / 2, z + h + .06)
    e, g = iso.p(x + w * .66, y + d / 2, z + h + .06)
    s += f'<path class="handle" d="M{f(a)} {f(b)}v-{f(.16*iso.u)}L{f(e)} {f(g-.16*iso.u)}V{f(g)}"/>'
    if tag:
        s += (f'<g {iso.on("x", x + w * .38, y + d, z + h * .82)}><rect class="tag" width="{f(.3*iso.u)}" height="{f(.4*iso.u)}" rx="3"/>'
              f'<path class="tagline" d="M{f(.06*iso.u)} {f(.12*iso.u)}h{f(.18*iso.u)}M{f(.06*iso.u)} {f(.2*iso.u)}h{f(.18*iso.u)}M{f(.06*iso.u)} {f(.28*iso.u)}h{f(.1*iso.u)}"/></g>')
    return s + inside


def person(x, y, s=1, flip=False, shirt="p1", hair="#2A1B18", skin="#C98F68"):
    """A traveller seen from a little above. The feet stand at x, y."""
    k = -s if flip else s
    return f'''<g transform="translate({f(x)} {f(y)}) scale({k} {s})">
<ellipse class="shade" cx="4" cy="1" rx="25" ry="10"/>
<path d="M-9 -2V-44H9V-2" fill="none" stroke="#1B2C4A" stroke-width="11" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M-15 0h10M3 0h11" stroke="#F4F8FB" stroke-width="6" stroke-linecap="round"/>
<path class="{shirt}" d="M-17 -44V-76Q-17 -92 -2 -92H3Q18 -92 18 -76V-44Z"/>
<path d="M14 -82Q28 -68 24 -54L36 -62" fill="none" class="{shirt}s" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>
<rect x="33" y="-79" width="13" height="19" rx="2.5" fill="#fff" stroke="#1B2C4A" stroke-width="2" transform="rotate(12 39 -70)"/>
<circle cx="37" cy="-61" r="5.5" fill="{skin}"/>
<rect x="-5" y="-101" width="11" height="13" fill="{skin}"/>
<circle cx="1" cy="-111" r="14.5" fill="{skin}"/>
<path d="M-15 -106Q-19 -128 1 -128Q17 -128 16 -113Q6 -114 1 -120Q-4 -110 -9 -110V-101Q-14 -101 -15 -106Z" fill="{hair}"/>
</g>'''


def dog(x, y, s=1, flip=False, sniff=False):
    """The search dog, in a blue work vest. The front feet stand near x, y."""
    k = -s if flip else s
    head = "translate(-6 30) rotate(-28 58 60)" if sniff else ""
    return f'''<g class="dog" transform="translate({f(x)} {f(y)}) scale({k} {s})"><g transform="translate(-60 -128)">
<ellipse class="shade" cx="104" cy="130" rx="74" ry="13"/><g class="hop">
<g class="tail"><path d="M158 74Q186 60 182 26" fill="none" stroke="#C97B3C" stroke-width="13" stroke-linecap="round"/><path d="M183 34L182 25" stroke="#FFF7EC" stroke-width="13" stroke-linecap="round"/></g>
<path d="M144 84v40M84 88v38" stroke="#E3C9A8" stroke-width="15" stroke-linecap="round"/>
<path d="M66 60Q76 50 100 52H140Q166 54 166 80Q166 104 144 104H86Q62 104 62 82Z" fill="#C97B3C"/>
<path d="M156 84v41M70 86v40" stroke="#FFF7EC" stroke-width="16" stroke-linecap="round"/>
<path class="vest" d="M82 51H138Q142 78 136 105H86Q78 78 82 51Z"/>
<path d="M83 62H140" stroke="#fff" stroke-width="4" opacity=".9"/>
<text x="{-110 if flip else 110}" y="94" text-anchor="middle" class="vesttext"{' transform="scale(-1 1)"' if flip else ""}>?</text>
<g class="head"><g transform="{head}">
<path d="M52 92Q48 64 60 46L88 54Q90 78 78 94Z" fill="#FFF7EC"/>
<path d="M22 46Q20 18 50 14Q80 12 84 38Q86 62 62 66H40Q12 70 6 58Q4 48 22 46Z" fill="#C97B3C"/>
<path d="M24 45Q26 34 40 34Q46 44 44 66H38Q12 70 6 58Q4 48 24 45Z" fill="#FFF7EC"/>
<ellipse cx="9" cy="51" rx="8" ry="6.5" fill="#1B2C4A"/>
<circle cx="41" cy="33" r="4.6" fill="#1B2C4A"/><circle cx="39.6" cy="31.4" r="1.5" fill="#fff"/>
<path d="M14 62Q24 68 34 62" fill="none" stroke="#1B2C4A" stroke-width="2.6" stroke-linecap="round"/>
<path class="ear" d="M62 18Q90 18 90 48Q90 74 76 76Q62 74 62 50Q58 32 62 18Z" fill="#8E4F22"/>
</g></g></g></g></g>'''


BELTS = [("usual tools", "/usr/bin"), ("your own", "/usr/local/bin"), ("Homebrew", "/opt/homebrew/bin"),
         ("not on the list", "~/.local/bin")]


def floor(iso, x0, x1, y0, y1):
    s = ""
    for i in range(x0, x1 + 1, 2):
        a, b = iso.p(i, y0), iso.p(i, y1)
        s += f"M{f(a[0])} {f(a[1])}L{f(b[0])} {f(b[1])}"
    for i in range(y0, y1 + 1, 2):
        a, b = iso.p(x0, i), iso.p(x1, i)
        s += f"M{f(a[0])} {f(a[1])}L{f(b[0])} {f(b[1])}"
    return f'<path class="tiles" d="{s}"/>'


def stanchions(iso, y, x0, x1, n):
    s, step = "", (x1 - x0) / (n - 1)
    pts = [iso.p(x0 + i * step, y) for i in range(n)]
    for i, (a, b) in enumerate(pts):
        if i:
            pa, pb = pts[i - 1]
            for h in (46, 30):
                s += f'<path class="rope" d="M{f(pa)} {f(pb-h)}Q{f((pa+a)/2)} {f((pb+b)/2-h+13)} {f(a)} {f(b-h)}"/>'
    for a, b in pts:
        s += (f'<ellipse class="postbase" cx="{f(a)}" cy="{f(b)}" rx="11" ry="6"/><path class="post" d="M{f(a)} {f(b)}v-50"/>'
              f'<circle class="postbase" cx="{f(a)}" cy="{f(b-52)}" r="5"/>')
    return s


LANE = 13.58  # how long one round trip on a belt is


def on_belt(u):
    """The middle of a bag after travelling u along the belt. site.js has the same sum."""
    straight, r, cy = W - D, (D - .86) / 2, D / 2
    turn = pi * r
    u %= 2 * (straight + turn)
    if u < straight:
        return D / 2 + u, cy - r
    if u < straight + turn:
        a = -pi / 2 + (u - straight) / r
        return W - D / 2 + r * cos(a), cy + r * sin(a)
    if u < 2 * straight + turn:
        return W - D / 2 - (u - straight - turn), cy + r
    a = pi / 2 + (u - 2 * straight - turn) / r
    return D / 2 + r * cos(a), cy + r * sin(a)


# For each belt: (place on the belt, colour, width, depth, height, is it the one we lost?)
BAGS = [
    [(1.3, "c3", .95, .42, .8, 0), (4.6, "c4", .7, .42, .6, 0), (8.9, "c1", .95, .42, .8, 0), (10.6, "c2", .75, .42, .7, 0)],
    [],
    [(3.3, "c1", .95, .42, .8, 0), (10.1, "c3", .8, .42, .66, 0)],
    [(.1, "c4", .95, .42, .8, 0), (8.35, "pink", 1.15, .5, .98, 1), (11.3, "c2", .8, .42, .62, 0)],
]


def bag(iso, y0, u, c, w, d, h, lost):
    """Drawn at the belt's corner, then moved, so that site.js can keep moving it."""
    x, y = on_belt(u)
    dx, dy = (x - y) * iso.u * .866, (x + y) * iso.u * .5
    return (f'<g class="bag{" lost" if lost else ""}" data-u="{u}" transform="translate({f(dx)} {f(dy)})">'
            + case(iso, -w / 2, y0 - d / 2, H, c, w=w, d=d, h=h, tag=bool(lost), inside=xray_inside(iso, y0, w, d, h, lost)) + '</g>'), y


def xray_inside(iso, y0, w, d, h, lost):
    """What the X-ray view shows inside a bag. Hidden in the normal view."""
    k = iso.u
    a = f'<g class="inside" {iso.on("x", -w / 2, y0 + d / 2, H + h + .06)}>'
    if lost:
        return a + f'<path class="hot" d="M{f(.2*k)} {f(.26*k)}h{f(.28*k)}l{f(.1*k)} {f(.1*k)}h{f(.36*k)}v{f(.4*k)}h-{f(.74*k)}z"/></g>'
    return a + f'<path d="M{f(.14*k)} {f(.16*k)}h{f(.24*k)}v{f(.3*k)}h-{f(.24*k)}zM{f(.46*k)} {f(.24*k)}h{f(.2*k)}v{f(.22*k)}h-{f(.2*k)}z"/></g>'


def hall():
    """The opening scene: four belts, one traveller, one pink case, one dog."""
    iso = Iso(615, 575)
    s, gap = floor(iso, -14, 30, -26, 16), 3.7
    for i in (3, 2, 1, 0):  # from far to near
        y = -gap * i - (.75 if i == 3 else 0)
        base, post = belt(iso, y, i + 1, BELTS[i], lit=i < 3)
        drawn = [bag(iso, y, *b) for b in BAGS[i]]
        drawn.sort(key=lambda pair: pair[1])
        far = "".join(g for g, by in drawn if by < D / 2)
        near = "".join(g for g, by in drawn if by >= D / 2)
        s += f'<g class="belt" data-belt="{i + 1}">{base}<g class="far">{far}</g>{post}<g class="near">{near}</g></g>'
        if i == 3:
            s += dog(*iso.p(W - .1, y + D + .25), .66) + stanchions(iso, y + D + .85, -.6, W + .8, 6)
        if i == 1:
            s += person(*iso.p(5.5, y + D + .5), 1.12)
    return (f'<svg viewBox="0 0 1440 900" preserveAspectRatio="xMaxYMid" class="hall" data-u="{U}" role="img" aria-label="A baggage hall with four numbered belts. '
            'A traveller waits at empty belt 2. A pink suitcase goes round on belt 4, behind a rope, and a search dog has found it.">'
            f'{s}</svg>')


def straight(iso, x0, x1, y):
    """One long belt that runs down the page."""
    s = iso.poly([(x0, y + .5, 0), (x1, y + .5, 0), (x1, y + 2.5, 0), (x0, y + 2.5, 0)], "shade")
    s += iso.poly([(x0, y + 1.9, 0), (x1, y + 1.9, 0), (x1, y + 1.9, .5), (x0, y + 1.9, .5)], "beltside")
    s += iso.poly([(x0, y, .5), (x1, y, .5), (x1, y + 1.9, .5), (x0, y + 1.9, .5)], "rim")
    s += iso.poly([(x0, y + .12, .5), (x1, y + .12, .5), (x1, y + 1.78, .5), (x0, y + 1.78, .5)], "rubber")
    d = ""
    for i in range(int(x0 * 2), int(x1 * 2)):
        a, b = iso.p(i / 2, y + .2, .5), iso.p(i / 2, y + 1.7, .5)
        d += f"M{f(a[0])} {f(a[1])}L{f(b[0])} {f(b[1])}"
    return s + f'<path class="slat" d="{d}"/>'


PINK = dict(w=1.3, d=.6, h=1.1, tag=True)
STOPS = (1.2, 8.9, 13.7, 17.9)


def gate(iso, x, lit, name, path, number, big=True):
    """A sign over the belt. Returns the part behind the belt, and the part in front."""
    c, off = ("sign", "") if lit else ("signoff", " off")
    behind = iso.box(x, -.35, 0, .16, .16, 2.9, "steel")
    front = iso.box(x, 2.1, 0, .16, .16, 2.9, "steel") + iso.box(x - .1, -.55, 2.5, .3, 3, 1.0, c)
    k = iso.u / 74
    front += (f'<g {iso.on("y", x + .2, 2.45, 3.5)}><text class="signno{off}" style="font-size:{f(52*k)}px" x="{f(14*k)}" y="{f(58*k)}">{number}</text>'
              f'<text class="signname{off}" style="font-size:{f(21*k if big else 22*k)}px" x="{f(62*k)}" y="{f((34 if big else 46)*k)}">{name}</text>'
              + (f'<text class="signpath{off}" style="font-size:14px" x="62" y="56">{path}</text>' if big else "") + '</g>')
    return behind, front


def story_svg():
    """The suitcase's trip. Without JavaScript it stands at every stop; with it, it rides."""
    iso = Iso(150, 300, 74)
    s = floor(iso, -14, 24, -22, 24) + straight(iso, -6, 24, 0)
    a1, b1 = gate(iso, 7.8, True, "on the list", "PATH", 2)
    a2, b2 = gate(iso, 12.6, False, "not on the list", "~/.local/bin", 4)
    s += a1 + a2
    for i, x in enumerate(STOPS):
        s += f'<g class="{"rider" if i == 0 else "ghost"}">{case(iso, x, .55, .5, "pink", **PINK)}</g>'
    s += f'<g class="gate" data-stop="2">{b1}</g><g class="gate" data-stop="3">{b2}</g>'
    s += person(*iso.p(14.9, 3.4), 1.7) + dog(*iso.p(18.3, 2.75), 1.15, flip=True)
    return f'<svg viewBox="0 0 1440 1248" class="storyart" aria-hidden="true">{s}</svg>'


def stop_svg(i):
    """A small picture for one step of the story, for phones."""
    iso = Iso(170, 60, 46)
    s = floor(iso, -10, 14, -14, 14) + straight(iso, -8, 14, 0)
    bag = f'<g class="slide">{case(iso, 2.2 if i in (1, 2) else 1.6, .55, .5, "pink", **PINK)}</g>'
    if i in (1, 2):
        a, b = gate(iso, 1.1, i == 1, "on the list" if i == 1 else "not on the list", "", 2 if i == 1 else 4, big=False)
        s += a + bag + b
    else:
        s += bag
    if i == 3:
        s += dog(*iso.p(3.6, 2.7), .75)
    return f'<svg class="mini" viewBox="0 {-75 if i in (1, 2) else -20} 350 {300 if i in (1, 2) else 245}" aria-hidden="true">{s}</svg>'


def goodbye():
    iso = Iso(150, 60, 60)
    return (f'<svg class="bye" viewBox="0 0 640 330" aria-hidden="true">{floor(iso, -14, 20, -20, 16)}{belt(iso, 0, 2, ("", ""))[0]}'
            f'{case(iso, 3.2, 1.98, H, "pink", w=1.2, d=.5, h=1, tag=True)}{dog(*iso.p(6.4, 2.0), .95)}</svg>')


INSIDE = [
    '<path d="M48 60h30v44H48zM86 72h22v52H86z"/><circle cx="64" cy="132" r="15"/>',
    '<path d="M44 62h62v26H44zM52 100h42v38H52z"/>',
    '<circle cx="62" cy="76" r="18"/><path d="M80 98h28v40H80zM44 112h26v24H44z"/>',
    '<path d="M46 58h24v34H46zM80 70h26v26H80zM54 106h44v28H54z"/>',
]


def xray(labels, hit):
    """The scanner screen: four bags, one for each place that is checked."""
    s = ""
    for i, label in enumerate(labels):
        s += (f'<g transform="translate({22 + i * 172} 24)" class="xb x{i}{" hit" if i == hit else ""}">'
              '<path d="M50 22V6q0-6 6-6h38q6 0 6 6v16" class="xl"/><rect width="150" height="150" y="22" rx="16"/>'
              '<rect x="10" y="32" width="130" height="130" rx="9" class="xi"/><path d="M34 22v150M116 22v150" class="xl"/>'
              '<circle cx="24" cy="182" r="9"/><circle cx="126" cy="182" r="9"/>'
              f'<g class="xo">{INSIDE[i]}</g>'
              '<g class="xh"><path class="xhot" d="M42 64h26l8 9h34v66H42z"/><path class="xmark" d="M60 104l12 12 22-24"/></g>'
              f'<text x="75" y="224" text-anchor="middle" class="xp">{label}</text></g>')
    return ('<svg viewBox="0 0 706 262" class="xray" aria-hidden="true"><path class="xbelt" d="M0 216h706"/>'
            f'{s}<rect class="beam" x="-60" y="0" width="60" height="216"/></svg>')
