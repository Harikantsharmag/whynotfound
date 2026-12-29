"""A pretend computer for the tests. Its folders are real, but live in a temporary place."""

import io
import json
import os
import subprocess
import sys

import pytest

from whynotfound.machine import Machine
from whynotfound.report import Printer


class Computer:
    def __init__(self, folder):
        self.home = os.path.realpath(str(folder / "home"))
        self.project = os.path.join(self.home, "project")
        self.path = []
        os.makedirs(self.project)

    def program(self, folder, name, text="#!/bin/sh\necho hello\n", mode=0o755, on_path=False):
        """Put a small program in a folder, and maybe put that folder on the PATH."""
        folder = self.folder(folder, on_path)
        file = os.path.join(folder, name)
        with open(file, "w", encoding="utf-8", newline="") as opened:
            opened.write(text)
        os.chmod(file, mode)
        return file

    def folder(self, folder, on_path=False):
        folder = os.path.join(self.home, folder)
        os.makedirs(folder, exist_ok=True)
        if on_path and folder not in self.path:
            self.path.append(folder)
        return folder

    def file(self, name, text=""):
        file = os.path.join(self.home, name)
        os.makedirs(os.path.dirname(file), exist_ok=True)
        with open(file, "w", encoding="utf-8", newline="") as opened:
            opened.write(text if isinstance(text, str) else json.dumps(text))
        return file

    def python(self, folder, packages=(), on_path=False):
        """Make a real, empty Python environment that holds only these packages."""
        folder = os.path.join(self.home, folder)
        subprocess.run([sys.executable, "-m", "venv", "--without-pip", folder], check=True)
        inside = "Scripts" if os.name == "nt" else "bin"
        for package in packages:
            site = subprocess.check_output(
                [os.path.join(folder, inside, "python"), "-c",
                 "import sysconfig; print(sysconfig.get_path('purelib'))"], text=True).strip()
            os.makedirs(os.path.join(site, package))
            with open(os.path.join(site, package, "__init__.py"), "w"):
                pass
        if on_path:
            self.path.append(os.path.join(folder, inside))
        return folder

    def machine(self, shell="bash", system="linux", cwd=None, **env):
        env["PATH"] = (";" if system == "windows" else ":").join(self.path)
        for name in ("SYSTEMROOT", "TEMP"):  # Windows programs need these to start
            if name in os.environ:
                env.setdefault(name, os.environ[name])
        return Machine(env=env, home=self.home, cwd=cwd or self.project, system=system, shell=shell,
                       pretend=True)


@pytest.fixture
def computer(tmp_path):
    return Computer(tmp_path)


@pytest.fixture
def screen():
    """A printer that writes into memory. Read it with screen.stream.getvalue()."""
    return Printer(io.StringIO(), colour=False)
