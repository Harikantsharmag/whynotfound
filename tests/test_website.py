"""The website must match its sources, and its demo must match the real tool."""

import json
import os
import re
import sys
import zipfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "web", "src"))

import answers  # noqa: E402
import build  # noqa: E402

from whynotfound.errors import PATTERNS  # noqa: E402


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as file:
        return file.read()


@pytest.mark.parametrize("path", build.pages())
def test_the_page_was_built_from_its_sources(path):
    assert read(path) == build.pages()[path], "run: python3 web/src/build.py"


def test_every_reason_has_a_lamp_on_the_cabinet():
    script = read("web/model/reasons.js")
    for name in ("COMMANDS", "PYTHON", "NODE"):
        labels = re.search(rf"{name} = \[(.+?)\];", script).group(1)
        assert labels.count("',") + 1 == len(getattr(build.causes, name)), name
    for demo in json.loads(read("web/answers.json")):
        assert demo["answer"]["code"] in build.LAMPS


def test_credits_and_search():
    page = read("index.html")
    title = re.search(r"<title>(.+?)</title>", page).group(1)
    description = re.search(r'name="description" content="(.+?)"', page).group(1)
    assert len(title) <= 65 and 120 <= len(description) <= 180
    assert "Harikant Sharma" in title and "Humber Polytechnic" in description
    assert 'href="https://harikant.net/"' in page


@pytest.mark.skipif(os.name == "nt", reason="the pretend computer is a Mac")
def test_the_demo_shows_what_the_tool_says():
    assert read("web/answers.json") == answers.text(), "run: python3 web/src/answers.py"


def test_the_download_holds_the_newest_code():
    with zipfile.ZipFile(os.path.join(ROOT, "whynotfound.pyz")) as archive:
        packed = {name for name in archive.namelist() if name.endswith(".py")}
        for name in packed - {"__main__.py"}:
            assert archive.read(name).decode().replace("\r\n", "\n") == read(name), name
    files = [f for f in os.listdir(os.path.join(ROOT, "whynotfound")) if f.endswith(".py")]
    assert len(packed) == 1 + len(files)


@pytest.mark.parametrize("path", [p for p in build.pages() if p.endswith(".html")])
def test_links_lead_somewhere(path):
    page = read(path)
    folder = os.path.dirname(os.path.join(ROOT, path))
    for link in re.findall(r'(?:href|src|srcset)="([^"]+)"', page):
        if link.startswith("#"):
            assert f'id="{link[1:]}"' in page, link
        elif not link.startswith(("http", "data:")):
            target = os.path.join(folder, re.split(r"[?#]", link)[0])
            assert os.path.exists(target), link
    data = r'<script type="application/[^"]*json"[^>]*>(.+?)</script>'
    for block in re.findall(data, page, re.S):
        json.loads(block)


def test_the_browser_knows_the_same_error_messages():
    script = read("web/finder.js")
    in_browser = re.findall(r"^  \['(?:python|node|command)', /", script, re.M)
    assert len(in_browser) == len(PATTERNS)
