"""Builds the website: index.html, the three guides, the sitemap and whynotfound.pyz.

Run it from anywhere: python3 web/src/build.py
WhyNotFound, by Harikant Sharma.
"""

import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, ROOT]

import art  # noqa: E402
import causes  # noqa: E402

SITE = "https://harikantsharmag.github.io/whynotfound/"
CODE = "https://github.com/Harikantsharmag/whynotfound"
CSS_VERSION = 2

LOGO = ('<svg viewBox="0 0 44 44" aria-hidden="true"><path d="M4 16L18 3h22v38H4Z" fill="#FF4F9A"/>'
        '<path d="M16 24q0-7 7-7t7 6q0 4-5 6-2 1-2 3" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round"/>'
        '<circle cx="23" cy="37" r="2.5" fill="#fff"/></svg>')
PERSON = ('<svg viewBox="0 0 70 70" aria-hidden="true"><rect width="70" height="70" rx="8" fill="#fff"/>'
          '<g transform="translate(28 62) scale(.42)" fill="#12203A"><path d="M-9 -2V-44H9V-2" fill="none" stroke="#12203A" stroke-width="13" stroke-linecap="round"/>'
          '<path d="M-19 -44V-74Q-19 -92 0 -92T19 -74V-44Z"/><circle cy="-112" r="16"/></g>'
          '<g class="mybag"><rect x="42" y="38" width="17" height="24" rx="3" fill="#FF4F9A"/><path d="M46 38v-6h9v6" fill="none" stroke="#12203A" stroke-width="3"/></g></svg>')
PROMPT = ('<svg viewBox="0 0 70 70" aria-hidden="true"><rect width="70" height="70" rx="8" fill="#12203A"/>'
          '<path d="M15 22l14 13-14 13" fill="none" stroke="#fff" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
          '<path class="caret" d="M36 50h19" stroke="#FF4F9A" stroke-width="7" stroke-linecap="round"/></svg>')

GET = {
    "unix": ["curl -LO https://harikantsharmag.github.io/whynotfound/whynotfound.pyz", "python3 whynotfound.pyz pytest"],
    "win": ["iwr https://harikantsharmag.github.io/whynotfound/whynotfound.pyz -OutFile whynotfound.pyz", "py whynotfound.pyz pytest"],
}
FILES = [
    ("errors.py", "reads the error message"), ("places.py", "knows where installers put things"),
    ("commands.py", "explains missing commands"), ("pythons.py", "asks every Python what it has"),
    ("nodes.py", "explains missing Node modules"), ("fixes.py", "makes a change, and undoes it"),
    ("helper.py", "connects to your shell"),
]
FAQ = [
    ("Why does my terminal say “command not found” after pip install?",
     "pip puts the program in a folder such as ~/.local/bin. If that folder isn’t on your PATH, your terminal never looks there. Add the folder to your PATH and open a new terminal. <a href=\"command-not-found/\">See all 13 reasons</a>."),
    ("Why “No module named” when pip says it’s already installed?",
     "pip and your code are probably using two different Pythons. Install the package with the Python you run: <code>python3 -m pip install name</code>. <a href=\"no-module-named/\">See all 8 reasons</a>."),
    ("Why “Cannot find module” when it’s in package.json?",
     "package.json is only a list. Run <code>npm install</code> in the project’s folder to fetch the packages. <a href=\"cannot-find-module/\">See all 5 reasons</a>."),
    ("Does it work on Windows?",
     "Yes. Every change is tested on Windows, macOS and Linux. On Windows it also spots the Microsoft Store shortcut that pretends to be Python."),
    ("What if it’s wrong?",
     f"<a href=\"{CODE}/issues/new\">Open an issue</a> with the error and the real reason, and it can be taught."),
]
GUIDES = [
    dict(path="command-not-found", reasons=causes.COMMANDS, tag="command not found",
         title="“command not found”: 13 reasons and how to fix each | WhyNotFound",
         h1="“command not found” after you installed it",
         description="Why your terminal says command not found, or is not recognized as an internal or external command, when the program is installed. 13 reasons, each with a check and a fix.",
         intro="On Windows the same error says “is not recognized as an internal or external command”. The program is often there. Your terminal just isn’t looking in the right folder. Here are the 13 reasons, with a way to check each one.",
         example="pytest"),
    dict(path="no-module-named", reasons=causes.PYTHON, tag="No module named",
         title="“No module named …”: 8 reasons and how to fix each | WhyNotFound",
         h1="“No module named” when it is installed",
         description="Why Python says ModuleNotFoundError: No module named, even when pip says the package is already installed. 8 reasons, each with a check and a fix.",
         intro="Python shows this as ModuleNotFoundError or ImportError. Most of the time the package is on your computer, but it went into a different Python. Here are the 8 reasons, with a way to check each one.",
         example="requests"),
    dict(path="cannot-find-module", reasons=causes.NODE, tag="Cannot find module",
         title="“Cannot find module” in Node.js: 5 reasons and fixes | WhyNotFound",
         h1="“Cannot find module” in Node.js",
         description="Why Node.js says Error: Cannot find module, or ERR_MODULE_NOT_FOUND, and how to fix it. 5 reasons, each with a check and a fix.",
         intro="Bundlers word it differently: “Can’t resolve” or “Failed to resolve import”. Node only looks in your project’s own folders. Here are the 5 reasons, with a way to check each one.",
         example="express"),
]
PERSON_DATA = {
    "@type": "Person", "@id": "https://github.com/Harikantsharmag#person", "name": "Harikant Sharma",
    "url": "https://harikantsharmag.github.io/",
    "sameAs": ["https://github.com/Harikantsharmag", "https://www.linkedin.com/in/harikant-sharma-a05b2a240/"],
}


def flaps(text, width):
    return "".join(f'<i class="flap">{html.escape(c) if c != " " else ""}</i>' for c in text.upper().ljust(width))


def number(text):
    return f'<span class="hide">{text} </span><span class="flaps" aria-hidden="true">{flaps(text.rjust(11), 11)}</span>'


def board():
    head = "<tr><th>Your suitcase</th><th>You wait at</th><th>It is on</th></tr>"
    rows = [("git", 1, 1), ("pytest", 2, 4), ("npm", 3, 3)]
    return "<table>" + head + "".join(
        f'<tr{" class=hot" if a != b else ""}><td>{flaps(name, 8)}</td><td>{flaps(f"belt {a}", 6)}</td>'
        f'<td>{flaps(f"belt {b}", 6)}</td></tr>' for name, a, b in rows) + "</table>"


def marked(text):
    """Turn `x` into <code>x</code>."""
    return re.sub(r"`(.+?)`", r"<code>\1</code>", html.escape(text, quote=False))


def command(text):
    shown = re.sub(r"(?<=[\w])/(?=\w)", "/<wbr>", html.escape(text))  # break long links after a slash
    return (f'<div class="cmd"><code>{shown}</code>'
            f'<button type="button" class="js" data-copy="{html.escape(text)}"><span>Copy</span></button></div>')


def print_answer(answer):
    """The answer as the terminal shows it. site.js builds the same thing for the other errors."""
    e = html.escape
    sign, colour = {"works": ("✓", "c"), "lost": ("✗", "p")}.get(answer["status"], ("?", "y"))
    out = [f'<span class="{colour}">{sign}</span> <span class="w">{e(answer["name"])}</span>  <span class="g">{e(answer["kind"])}</span>', "",
           f'<span class="{colour}">{e(answer["headline"])}</span>', e(answer["why"])]
    if answer["places"]:
        out.append("")
        out += [f'<span class="g">{e(p["label"])}</span>  {e(p["path"])}' for p in answer["places"]]
    if answer["step_note"]:
        out += ["", f'<span class="c">Do this:</span> {e(answer["step_note"])}{":" if answer["steps"] else "."}']
        out += [f'  <span class="w">{e(s)}</span>' for s in answer["steps"]]
    if answer["prevent"]:
        out += ["", "Next time: " + e(answer["prevent"])]
    return "\n".join(out)


def checks(items):
    return "".join(f'<li class="{state}"><i></i><span>{html.escape(a)}</span><em>{html.escape(b)}</em></li>' for a, b, state in items)


def reason_list(reasons):
    return "<ul>" + "".join(
        f"<li><details><summary>{html.escape(title, quote=False)}</summary><p>{marked(why)}</p>"
        f"<p><b>Check:</b> {marked(check)}</p><p><b>Fix:</b> {marked(fix)}</p></details></li>"
        for title, why, check, fix in reasons) + "</ul>"


def cause_columns():
    half = (len(causes.COMMANDS) + 1) // 2
    groups = [("Commands", "command-not-found", [causes.COMMANDS[:half], causes.COMMANDS[half:]]),
              ("Python", "no-module-named", [causes.PYTHON]), ("Node.js", "cannot-find-module", [causes.NODE])]
    return "".join(
        f'<div><h3><a href="{path}/">{name}</a><span>{sum(map(len, lists))}</span></h3>'
        f'<div class="lists">{"".join(map(reason_list, lists))}</div></div>' for name, path, lists in groups)


def head(up=""):
    return (
        '<meta property="og:type" content="website">\n<meta property="og:site_name" content="WhyNotFound">\n'
        '{{social}}'
        f'<meta property="og:image" content="{SITE}web/link-preview.png">\n<meta property="og:image:width" content="1280">\n'
        '<meta property="og:image:height" content="640">\n<meta property="og:image:alt" content="A baggage hall. The pink suitcase is on a belt that is not on the list.">\n'
        '<meta name="twitter:card" content="summary_large_image">\n<meta name="theme-color" content="#DCE8F2">\n'
        f'<link rel="icon" href="{up}web/icon.svg" type="image/svg+xml">\n'
        f'<link rel="preload" href="{up}web/fonts/overpass.woff2" as="font" type="font/woff2" crossorigin>\n'
        f'<link rel="stylesheet" href="{up}web/site.css?v={CSS_VERSION}">')


def social(title, description, url):
    e = html.escape
    return (f'<meta property="og:title" content="{e(title)}">\n<meta property="og:description" content="{e(description)}">\n'
            f'<meta property="og:url" content="{url}">\n')


def fill(template, values):
    for name, value in values.items():
        template = template.replace("{{" + name + "}}", str(value))
    left = re.findall(r"\{\{\w+\}\}", template)
    assert not left, left
    return template


def read(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as file:
        return file.read()


def home_page():
    with open(os.path.join(HERE, "..", "answers.json"), encoding="utf-8") as file:
        demos = json.load(file)
    first = demos[0]
    page = read("page.html")
    title = html.unescape(re.search(r"<title>(.+?)</title>", page).group(1))
    description = html.unescape(re.search(r'name="description" content="(.+?)"', page).group(1))
    data = {"@context": "https://schema.org", "@graph": [
        {"@type": "SoftwareApplication", "@id": SITE + "#app", "name": "WhyNotFound", "url": SITE,
         "description": description, "applicationCategory": "DeveloperApplication",
         "operatingSystem": "Windows, macOS, Linux", "softwareVersion": version(),
         "downloadUrl": SITE + "whynotfound.pyz", "license": CODE + "/blob/main/LICENSE",
         "image": SITE + "web/link-preview.png", "sameAs": [CODE], "author": {"@id": PERSON_DATA["@id"]},
         "offers": {"@type": "Offer", "price": "0", "priceCurrency": "CAD"}},
        {"@type": "WebSite", "@id": SITE + "#site", "name": "WhyNotFound", "url": SITE, "inLanguage": "en",
         "author": {"@id": PERSON_DATA["@id"]}},
        {"@type": "FAQPage", "@id": SITE + "#questions", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": re.sub("<[^>]+>", "", a)}}
            for q, a in FAQ]},
        PERSON_DATA]}
    short = [d["error"].split(": ", 1)[1] for d in demos]
    return fill(page, {
        "head": head().replace("{{social}}", social(title, description, SITE)), "jsonld": json.dumps(data, ensure_ascii=False),
        "site": SITE, "logo": LOGO, "icon_person": PERSON, "icon_code": PROMPT, "hall": art.hall(), "board": board(),
        "story": art.story_svg(), **{f"stop{i}": art.stop_svg(i) for i in range(4)},
        "n1": number("101,000,000"), "n2": number("63,888"), "n3": number("48,969"),
        "chips": "".join(f'<button type="button" data-demo="{i}" aria-pressed="{"true" if i == 0 else "false"}">{html.escape(s)}</button>' for i, s in enumerate(short[:4])),
        "first_error": html.escape(first["error"]), "first_answer": print_answer(first["answer"]),
        "first_checks": checks(first["checks"]), "xray": art.xray([b[0] for b in first["bags"]], 3),
        **{f"get_{os_name}": "".join(map(command, GET[os_name])) for os_name in GET},
        "help_unix": command("python3 whynotfound.pyz helper on"), "help_win": command("py whynotfound.pyz helper on"),
        "count": len(causes.COMMANDS + causes.PYTHON + causes.NODE), "causes": cause_columns(),
        "files": "".join(f'<tr><th scope="row"><a href="{CODE}/blob/main/whynotfound/{a}">{a}</a></th><td>{b}</td></tr>' for a, b in FILES),
        "faq": "".join(f"<details{' open' if i == 0 else ''}><summary>{q}</summary><p>{a}</p></details>" for i, (q, a) in enumerate(FAQ)),
        "goodbye": art.goodbye(), "curtain": "<i></i>" * 12,
        "demos": json.dumps(demos, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
    })


def slug(title):
    return re.sub(r"[^a-z0-9]+", "-", title.lower().replace("’", "")).strip("-")


def guide_page(guide):
    others = " ".join(f'<a href="../{g["path"]}/">{g["tag"]}</a>' for g in GUIDES if g is not guide)
    reasons = "".join(
        f'<section class="reason" id="{slug(t)}"><h2>{html.escape(t, quote=False)}</h2><p>{marked(why)}</p>'
        f"<dl><div><dt>Check</dt><dd>{marked(check)}</dd></div><div><dt>Fix</dt><dd>{marked(fix)}</dd></div></dl></section>"
        for t, why, check, fix in guide["reasons"])
    url = SITE + guide["path"] + "/"
    data = {"@context": "https://schema.org", "@graph": [
        {"@type": "TechArticle", "headline": guide["h1"], "description": guide["description"], "url": url, "inLanguage": "en",
         "image": SITE + "web/link-preview.png", "author": {"@id": PERSON_DATA["@id"]}, "about": {"@id": SITE + "#app"},
         "datePublished": "2026-12-29"},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "WhyNotFound", "item": SITE},
            {"@type": "ListItem", "position": 2, "name": guide["tag"], "item": url}]},
        PERSON_DATA]}
    return fill(read("guide.html"), {
        "head": head("../").replace("{{social}}", social(guide["title"], guide["description"], url)),
        "title": html.escape(guide["title"]), "description": html.escape(guide["description"]), "site": SITE,
        "path": guide["path"], "jsonld": json.dumps(data, ensure_ascii=False), "logo": LOGO, "h1": guide["h1"], "intro": guide["intro"],
        "commands": command(GET["unix"][0]) + command(f"python3 whynotfound.pyz {guide['example']}"),
        "toc": "".join(f'<li><a href="#{slug(t)}">{html.escape(t, quote=False)}</a></li>' for t, *_ in guide["reasons"]),
        "reasons": reasons, "others": others,
    })


def sitemap():
    pages = [SITE] + [SITE + g["path"] + "/" for g in GUIDES]
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "".join(f"<url><loc>{p}</loc><lastmod>2026-12-29</lastmod></url>\n" for p in pages) + "</urlset>\n")


def version():
    from whynotfound import __version__
    return __version__


def pages():
    """Every text file that this program writes: {path: text}."""
    result = {"index.html": home_page(), "sitemap.xml": sitemap()}
    for guide in GUIDES:
        result[guide["path"] + "/index.html"] = guide_page(guide)
    return result


if __name__ == "__main__":
    for path, text in pages().items():
        path = os.path.join(ROOT, path)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as file:
            file.write(text)
    from whynotfound.helper import pack
    pack(os.path.join(ROOT, "whynotfound"), os.path.join(ROOT, "whynotfound.pyz"))
