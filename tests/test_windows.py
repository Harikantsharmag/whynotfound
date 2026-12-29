"""Checks that need a real Windows computer. They run on GitHub's Windows machines."""

import os

import pytest

from whynotfound import fixes, shells
from whynotfound.answer import Fix
from whynotfound.commands import explain_command
from whynotfound.machine import Machine

pytestmark = pytest.mark.skipif(os.name != "nt", reason="only for Windows")


@pytest.fixture
def machine(tmp_path):
    env = dict(os.environ, APPDATA=str(tmp_path / "Roaming"), PATH=str(tmp_path / "tools"))
    (tmp_path / "tools").mkdir()
    return Machine(env=env, home=str(tmp_path), cwd=str(tmp_path), system="windows",
                   shell="powershell")


def test_a_program_from_npm_is_off_the_path(machine, tmp_path):
    folder = tmp_path / "Roaming" / "npm"
    folder.mkdir(parents=True)
    (folder / "eslint.cmd").write_text("@echo hello\n")
    answer = explain_command(machine, "eslint")
    assert answer.code == "not-on-path"
    assert answer.fix.target == str(folder)


def test_file_endings_are_optional(machine, tmp_path):
    (tmp_path / "tools" / "jq.exe").write_bytes(b"")
    assert explain_command(machine, "jq").status == "works"
    assert explain_command(machine, "JQ.exe").status == "works"


def test_the_saved_path_changes_and_changes_back(machine, tmp_path):
    before = shells.windows_saved_path(machine)
    folder = str(tmp_path / "tools")
    fixes.apply(machine, Fix("add-to-path", folder))
    assert folder in shells.windows_saved_path(machine)
    fixes.undo(machine)
    assert shells.windows_saved_path(machine) == before
