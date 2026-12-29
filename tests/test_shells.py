"""The helper inside real shells. A shell that isn't on this computer is skipped."""

import os
import shutil
import subprocess
import sys

import pytest

import whynotfound
from whynotfound import helper

START = {
    "bash": ["bash", "--norc", "-i"],  # bash gets its lines typed in, see below
    "zsh": ["zsh", "-f", "-ic"],
    "fish": ["fish", "--no-config", "-ic"],
    "powershell": ["pwsh", "-NoProfile", "-Command"],
}


@pytest.mark.parametrize("shell", START)
def test_the_helper_explains_a_missing_command(shell, tmp_path):
    if not shutil.which(START[shell][0]) or (os.name == "nt" and shell != "powershell"):
        pytest.skip(f"{shell} isn't installed here")
    folder = tmp_path / "Roaming" / "npm" if os.name == "nt" else tmp_path / ".local" / "bin"
    folder.mkdir(parents=True)
    tool = folder / ("mytool.cmd" if os.name == "nt" else "mytool")
    tool.write_text("#!/bin/sh\necho hello\n")
    tool.chmod(0o755)
    program = tmp_path / "whynotfound.pyz"
    helper.pack(os.path.dirname(whynotfound.__file__), str(program))
    code = tmp_path / "helper.ps1"
    code.write_text(helper.snippet(shell, sys.executable, str(program)))

    env = dict(os.environ, HOME=str(tmp_path), APPDATA=str(tmp_path / "Roaming"),
               PYTHONIOENCODING="utf-8")
    lines = [f". '{code}'", "mytool", "blahxyzblah"]
    typed = shell == "bash"  # the old bash on a Mac only helps after a line was typed
    done = subprocess.run(
        START[shell] + ([] if typed else ["; ".join(lines)]), env=env,
        input="\n".join([*lines, "exit", ""]) if typed else "",
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    text = done.stdout + done.stderr
    assert "your terminal isn't looking there" in text, text
    assert "blahxyzblah" in text  # the shell's own message is still shown
