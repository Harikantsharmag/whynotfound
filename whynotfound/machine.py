"""Everything WhyNotFound needs to know about the computer it runs on.

All the other files ask this one instead of reading the system directly. That is
also what makes the tests possible: they hand in a pretend computer.

WhyNotFound, by Harikant Sharma.
"""

import os
import re
import subprocess
import sys


class Machine:
    """The computer: its settings, its folders, and a safe way to run a program."""

    def __init__(self, env=None, home=None, cwd=None, system=None, shell=None, pretend=False):
        self.env = dict(os.environ if env is None else env)
        self.home = home or os.path.expanduser("~")
        self.cwd = cwd or os.getcwd()
        self.system = system or _system_name()  # "linux", "mac" or "windows"
        self.pretend = pretend  # tests use this to leave the real system folders out
        self.shell = shell or self._find_shell()

    # ---- The PATH: the list of folders the computer looks in ----

    @property
    def path_folders(self):
        """The folders on PATH, in the order they are searched, without repeats."""
        separator = ";" if self.windows else ":"
        seen, folders = set(), []
        for folder in self.env.get("PATH", "").split(separator):
            folder = folder.strip().strip('"')
            if folder and self.same(folder) not in seen:
                seen.add(self.same(folder))
                folders.append(folder)
        return folders

    def on_path(self, folder):
        return self.same(folder) in {self.same(f) for f in self.path_folders}

    @property
    def windows(self):
        return self.system == "windows"

    def same(self, folder):
        """One spelling per folder, so ~/bin and ~/bin/ count as the same place."""
        folder = os.path.normpath(folder)
        return folder.lower() if self.windows else folder

    def short(self, path):
        """Show /home/sam/bin as ~/bin. Easier to read, and hides the user name."""
        home = os.path.normpath(self.home)
        if path == home or path.startswith(home + os.sep):
            return "~" + path[len(home):]
        return path

    # ---- Running other programs ----

    def run(self, command, timeout=10):
        """Run a program and return (worked, text). Never raises."""
        try:
            done = subprocess.run(
                command, stdin=subprocess.DEVNULL, capture_output=True, check=False,
                timeout=timeout, env=self.env, cwd=self.home,
            )
        except (OSError, subprocess.SubprocessError, ValueError):
            return False, ""
        return done.returncode == 0, done.stdout.decode("utf-8", "replace").strip()

    # ---- Which shell is this? ----

    def _find_shell(self):
        """Work out the shell: "zsh", "bash", "fish" or "powershell"."""
        told = self.env.get("WHYNOTFOUND_SHELL")
        if told:
            return told
        if self.windows and not self.env.get("MSYSTEM"):  # MSYSTEM means Git Bash
            return "powershell"
        parent = ""
        if hasattr(os, "getppid") and not self.windows:
            parent = self.run(["ps", "-o", "comm=", "-p", str(os.getppid())])[1]
        for text in (parent, self.env.get("SHELL", "")):
            found = re.search(r"(zsh|bash|fish|pwsh)$", text.strip().lstrip("-"))
            if found:
                return found.group(1).replace("pwsh", "powershell")
        return "bash"


def _system_name():
    if sys.platform.startswith("win") or sys.platform in ("cygwin", "msys"):
        return "windows"
    return "mac" if sys.platform == "darwin" else "linux"
