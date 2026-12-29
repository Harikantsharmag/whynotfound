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
    for link in re.findall(r'(?:href|src)="([^"]+)"', page):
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
