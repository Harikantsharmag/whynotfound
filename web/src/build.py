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

import causes  # noqa: E402

SITE = "https://harikantsharmag.github.io/whynotfound/"
CODE = "https://github.com/Harikantsharmag/whynotfound"
CSS_VERSION = 4

STILLS = {
    "start": ("start", "A white cabinet with a screen on top. The screen says: pytest, not found. Below it are eight folders. A pink cable leads to folder 2, but the pink box with the program is in folder 7."),
    "turn": ("your-turn", "The doors of the folders are closed. Three were opened, and the pink box wasn’t there. The screen says: not found."),
    "tool": ("the-tool", "All eight folders are open. The pink cable now leads to folder 7, where the pink box is. The screen says: it works."),
    "reasons": ("reasons", "The back of the cabinet has a lamp for each of the 26 reasons. The one that says “Folder isn’t listed” is lit."),
    "end": ("end", "The cabinet in daylight. The pink cable leads to the pink box, and the screen says: it works."),
}
# Which of the 26 lamps belongs to each answer of the tool. The order is the one in causes.py.
LAMPS = {"not-on-path": 0, "in-project": 3, "other-name": 7, "typing-mistake": 10, "other-python": 13, "different-name": 16,
         "removed-from-python": 19, "not-installed-yet": 21, "capital-letters": 24}
EXAMPLES = (0, 1, 2, 6)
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
    "url": "https://harikant.net/",
    "sameAs": ["https://github.com/Harikantsharmag", "https://www.linkedin.com/in/harikant-sharma-a05b2a240/"],
}


def marked(text):
    """Turn `x` into <code>x</code>."""
    return re.sub(r"`(.+?)`", r"<code>\1</code>", html.escape(text, quote=False))


def command(text):
    shown = re.sub(r"(?<=[\w])/(?=\w)", "/<wbr>", html.escape(text))  # break long links after a slash
    return (f'<div class="cmd"><code>{shown}</code>'
            f'<button type="button" data-copy="{html.escape(text)}">Copy</button></div>')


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


def still(key, up="", eager=False):
    name, alt = STILLS[key]
    load = 'fetchpriority="low"' if eager else 'loading="lazy"'
    return (f'<picture class="still"><source media="(max-aspect-ratio: 19/20)" srcset="{up}web/stills/{name}-tall.webp">'
            f'<img {load} src="{up}web/stills/{name}.webp" width="1600" height="1000" alt="{alt}"></picture>')


def footer():
    return ('<footer class="foot"><div class="wrap"><p>© 2026 Harikant Sharma, Bachelor of Engineering (Honours) student at Humber Polytechnic '
            '(formerly Humber College), Toronto. <a href="https://www.linkedin.com/in/harikant-sharma-a05b2a240/">LinkedIn</a></p>'
            '<button type="button" class="link only3d" id="motion" aria-pressed="false">Pause motion</button></div></footer>')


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
        f'<div><h4><a href="{path}/">{name}</a>, {sum(map(len, lists))} reasons</h4>'
        f'<div class="lists">{"".join(map(reason_list, lists))}</div></div>' for name, path, lists in groups)


def head(up=""):
    return (
        '<meta property="og:type" content="website">\n<meta property="og:site_name" content="WhyNotFound">\n'
        '{{social}}'
        f'<meta property="og:image" content="{SITE}web/link-preview.png">\n<meta property="og:image:width" content="1280">\n'
        '<meta property="og:image:height" content="640">\n<meta property="og:image:alt" content="A white cabinet with eight folders. A pink cable leads to the folder with the pink box, and the screen says: it works.">\n'
        '<meta name="twitter:card" content="summary_large_image">\n<meta name="theme-color" content="#030a30">\n'
        f'<link rel="icon" href="{up}web/icon.svg" type="image/svg+xml">\n'
        f'<link rel="preload" href="{up}web/fonts/mona-sans.woff2" as="font" type="font/woff2" crossorigin>\n'
        f'<link rel="stylesheet" href="{up}web/site.css?v={CSS_VERSION}">\n'
        f'<script src="{up}web/start.js?v=2"{" data-page=guide" if up else ""}></script>')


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
    demos = [dict(error=d["error"], answer=d["answer"], reason=LAMPS[d["answer"]["code"]]) for d in demos]

    def buttons(numbers):
        return "".join(f'<button type="button" data-demo="{i}" aria-pressed="{"true" if i == 0 else "false"}">{html.escape(short[i])}</button>' for i in numbers)

    return fill(page, {
        "head": head().replace("{{social}}", social(title, description, SITE)), "jsonld": json.dumps(data, ensure_ascii=False),
        "site": SITE, **{f"still_{key}": still(key, eager=key == "start") for key in STILLS}, "footer": footer(),
        "folders": "".join(f'<button type="button" aria-label="Folder {i}">{i}</button>' for i in range(1, 9)),
        "examples": buttons(EXAMPLES), "chips": buttons(range(len(demos))),
        "first_reason": f'<b>{html.escape(first["answer"]["headline"])}</b>{html.escape(first["answer"]["why"])}',
        "first_error": html.escape(first["error"]), "first_answer": print_answer(first["answer"]),
        **{f"get_{os_name}": "".join(map(command, GET[os_name])) for os_name in GET},
        "help_unix": command("python3 whynotfound.pyz helper on"), "help_win": command("py whynotfound.pyz helper on"),
        "count": len(causes.COMMANDS + causes.PYTHON + causes.NODE), "causes": cause_columns(),
        "files": "".join(f'<tr><th scope="row"><a href="{CODE}/blob/main/whynotfound/{a}">{a}</a></th><td>{b}</td></tr>' for a, b in FILES),
        "faq": "".join(f"<details{' open' if i == 0 else ''}><summary>{q}</summary><p>{a}</p></details>" for i, (q, a) in enumerate(FAQ)),
        "demos": json.dumps(demos, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
    })


def slug(title):
    return re.sub(r"[^a-z0-9]+", "-", title.lower().replace("’", "")).strip("-")


def guide_page(guide):
    others = " ".join(f'<a href="../{g["path"]}/">{g["tag"]}</a>' for g in GUIDES if g is not guide)
    reasons = "".join(
        f'<section class="reason" id="{slug(t)}"><h3>{html.escape(t, quote=False)}</h3><p>{marked(why)}</p>'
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
        "path": guide["path"], "jsonld": json.dumps(data, ensure_ascii=False), "still": still("start", "../", True), "footer": footer(), "number": len(guide["reasons"]), "h1": guide["h1"], "intro": guide["intro"],
        "commands": command(GET["unix"][0]) + command(f"python3 whynotfound.pyz {guide['example']}"),
        "toc": "".join(f'<li><a href="#{slug(t)}">{html.escape(t, quote=False)}</a></li>' for t, *_ in guide["reasons"]),
        "reasons": reasons, "others": others,
    })


def sitemap():
    pages = [SITE] + [SITE + g["path"] + "/" for g in GUIDES]
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "".join(f"<url><loc>{p}</loc><lastmod>2026-12-31</lastmod></url>\n" for p in pages) + "</urlset>\n")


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
