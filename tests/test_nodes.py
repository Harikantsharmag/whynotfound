"""Every reason Node can't find a module."""

import os

import pytest

from whynotfound.nodes import explain_package, imports_in, missing_from, package_name

pytestmark = pytest.mark.skipif(os.name == "nt", reason="the pretend computer uses macOS paths")


def test_it_is_installed_in_a_folder_above(computer):
    computer.folder("project/node_modules/express")
    machine = computer.machine(cwd=computer.folder("project/src/api"))
    assert explain_package(machine, "express/lib/router").code == "works"


def test_listed_but_never_installed(computer):
    computer.file("project/package.json", {"dependencies": {"express": "^5.0.0"}})
    answer = explain_package(computer.machine(), "express")
    assert answer.code == "not-installed-yet"
    assert answer.steps == ["npm install"]


def test_the_right_installer_is_used(computer):
    computer.file("project/package.json", {"devDependencies": {"vite": "^7.0.0"}})
    computer.file("project/pnpm-lock.yaml")
    assert explain_package(computer.machine(), "vite").steps == ["pnpm install"]


def test_installed_with_g(computer):
    computer.file("project/package.json", {})
    computer.folder(".nvm/versions/node/v22.0.0/bin")
    computer.folder(".nvm/versions/node/v22.0.0/lib/node_modules/typescript")
    answer = explain_package(computer.machine(), "typescript")
    assert answer.code == "installed-globally"
    assert answer.steps == ["npm install typescript"]


def test_one_folder_too_high(computer):
    computer.file("project/client/package.json", {})
    answer = explain_package(computer.machine(), "react")
    assert answer.code == "wrong-folder"
    assert answer.steps == ["cd client"]


def test_capital_letters_do_not_match(computer):
    computer.file("project/src/Header.jsx")
    answer = explain_package(computer.machine(), "./src/header")
    assert answer.code == "capital-letters"


def test_import_needs_the_file_ending(computer):
    computer.file("project/util.js")
    assert explain_package(computer.machine(), "./util").code == "needs-file-ending"


def test_a_broken_package_json_is_no_problem(computer):
    computer.file("project/package.json", "{ not json")
    assert explain_package(computer.machine(), "express").code == "not-installed"


def test_package_names():
    assert package_name("lodash/fp") == "lodash"
    assert package_name("@babel/core/lib/x") == "@babel/core"


def test_reading_the_imports_of_a_file(computer):
    computer.file("project/util.js")
    file = computer.file("project/app.js", (
        "// require('commented-out')\nconst fs = require('fs')\nimport x from 'axios'\n"
        "const u = require('./util')\nimport('node:path')\nimport 'dotenv/config'\n"))
    assert imports_in(file) == ["axios", "./util", "dotenv/config"]
    assert [a.name for a in missing_from(computer.machine(), "app.js")] == ["axios", "dotenv"]
