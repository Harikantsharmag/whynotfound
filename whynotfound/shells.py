"""Shells and their settings files: read them, and add a folder to the PATH.

A "shell" is the program that reads what you type in a terminal. Each one reads
its own settings file when a new terminal opens, and that file sets the PATH.

WhyNotFound, by Harikant Sharma.
"""

import os
import re

MARK = "# added by whynotfound (undo with: whynotfound undo)"


def config_file(machine, shell=None):
    """The settings file that this shell reads each time a terminal opens."""
    shell = shell or machine.shell
    home = machine.home
    if shell == "zsh":
        return os.path.join(machine.env.get("ZDOTDIR") or home, ".zshrc")
    if shell == "fish":
        base = machine.env.get("XDG_CONFIG_HOME") or os.path.join(home, ".config")
        return os.path.join(base, "fish", "config.fish")
    if machine.system == "mac":
        # On a Mac, a new bash terminal reads .bash_profile and skips .bashrc.
        return os.path.join(home, ".bash_profile")
    return os.path.join(home, ".bashrc")


def files_read_by(machine, shell):
    """Every settings file this shell may read, most important first."""
    names = {
        "zsh": [".zshrc", ".zprofile", ".zshenv", ".zlogin"],
        "bash": [".bash_profile", ".bash_login", ".profile", ".bashrc"],
    }.get(shell, [])
    files = [config_file(machine, shell)]
    return files + [f for f in (os.path.join(machine.home, n) for n in names) if f not in files]


def settings_that_mention(machine, folder):
    """Find [(shell, file)] where a settings file already adds this folder to the PATH."""
    found = []
    for shell in ("zsh", "bash", "fish"):
        for path in files_read_by(machine, shell):
            if any(_line_adds(line, folder, machine) for line in _lines(path)):
                found.append((shell, path))
    return found


def path_line(machine, folder, shell=None):
    """The line that adds a folder to the END of the PATH.

    The end matters: a folder at the end can never replace a program that already works.
    """
    folder = os.path.normpath(folder)
    if folder.startswith(machine.home + os.sep):
        folder = "$HOME" + folder[len(machine.home):]
    if (shell or machine.shell) == "fish":
        return f'fish_add_path --append "{folder}"'
    return f'export PATH="$PATH:{folder}"'


def add_by_hand(machine, folder):
    """The commands someone can type to add the folder themselves."""
    if machine.windows and machine.shell == "powershell":
        return [
            ("[Environment]::SetEnvironmentVariable('Path', "
            f"[Environment]::GetEnvironmentVariable('Path','User') + ';{folder}', 'User')"),
        ]
    file = machine.short(config_file(machine))
    return [f"echo '{path_line(machine, folder)}' >> {file}", f"source {file}"]


def _line_adds(line, folder, machine):
    """Does this settings line put the folder on the PATH?"""
    line = line.strip()
    if line.startswith("#") or "path" not in line.lower():
        return False
    spelled_out = re.sub(r"\$\{?HOME\}?|(?<![\w/])~(?=/)", lambda _: machine.home, line)
    pieces = re.split(r"[\s:;\"'=()]+", spelled_out)
    return machine.same(folder) in {machine.same(p) for p in pieces if p}


def _lines(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as file:
            return file.readlines()
    except OSError:
        return []


# ---- Windows keeps the PATH in its registry instead of a file ----


def windows_saved_path(machine):
    """The PATH that a new Windows terminal will get."""
    folders = []
    for value in (_registry_path("machine"), _registry_path("user")):
        for folder in value.split(";"):
            folder = re.sub(r"%(\w+)%",
                            lambda m: machine.env.get(m.group(1), m.group(0)), folder.strip())
            if folder:
                folders.append(folder)
    return folders


def _registry_path(whose):
    try:
        import winreg
    except ImportError:
        return ""
    where = {
        "user": (winreg.HKEY_CURRENT_USER, "Environment"),
        "machine": (winreg.HKEY_LOCAL_MACHINE,
                    r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
    }[whose]
    try:
        with winreg.OpenKey(*where) as key:
            return winreg.QueryValueEx(key, "Path")[0]
    except OSError:
        return ""
