"""Make a change to the computer, write it down, and undo it when asked.

WhyNotFound changes two things only: your PATH, and the "may run" mark on a file.
It never installs packages by itself, because a wrong guess could install a
copycat package. For those it shows the command and lets you decide.

WhyNotFound, by Harikant Sharma.
"""

import json
import os
import shutil

from whynotfound import commands, shells


class CannotFix(Exception):
    """The change isn't safe to make. The message says why."""


def journal(machine):
    """The file that remembers every change, so that undo works."""
    return os.path.join(machine.home, ".whynotfound", "changes.json")


def describe(machine, fix):
    """Say in plain words what a fix will change."""
    if fix.action == "make-runnable":
        return f"allow {machine.short(fix.target)} to run"
    where = "your Windows user PATH" if _uses_registry(machine) else machine.short(
        shells.config_file(machine))
    return f"add {machine.short(fix.target)} to {where}"


def apply(machine, fix):
    """Do it, and return what the person should do next."""
    if fix.action == "make-runnable":
        mode = commands.file_mode(fix.target)
        os.chmod(fix.target, mode | ((mode & 0o444) >> 2))  # whoever may read it may now run it
        _remember(machine, {"action": fix.action, "file": fix.target, "mode": mode})
        return "Done. Try your command again."
    _check_folder(fix.target)
    if _uses_registry(machine):
        _change_windows_path(add=fix.target)
        _remember(machine, {"action": "windows-path", "folder": fix.target})
        return "Done. Close this terminal and open a new one."
    add_to_settings(machine, shells.config_file(machine), shells.path_line(machine, fix.target))
    settings = machine.short(shells.config_file(machine))
    return f"Done. Open a new terminal, or run: source {settings}"


def add_to_settings(machine, file, lines):
    """Add lines to the end of a settings file. A copy of the old file is kept."""
    file = os.path.realpath(file)  # settings files are often links into a dotfiles folder
    text, is_new = "", not os.path.exists(file)
    if not is_new:
        with open(file, encoding="utf-8", newline="") as opened:
            text = opened.read()
        shutil.copy2(file, file + ".whynotfound-backup")
    new_line = "" if not text or text.endswith("\n") else "\n"
    block = f"{new_line}{shells.MARK}\n{lines}\n"
    os.makedirs(os.path.dirname(file), exist_ok=True)
    with open(file, "a", encoding="utf-8", newline="") as opened:
        opened.write(block)
    _remember(machine, {"action": "settings", "file": file, "block": block, "is_new": is_new})


def undo(machine):
    """Take back the last change. Returns what happened, or None if there is nothing left."""
    changes = _read(machine)
    if not changes:
        return None
    last = changes[-1]
    message = {"settings": _undo_settings, "make-runnable": _undo_mode,
               "windows-path": _undo_windows}[last["action"]](machine, last)
    _write(machine, changes[:-1])
    return message


def _undo_settings(machine, change):
    file, short = change["file"], machine.short(change["file"])
    try:
        with open(file, encoding="utf-8", newline="") as opened:
            text = opened.read()
    except OSError:
        return f"{short} is already gone, so there was nothing to undo."
    if change["block"] not in text:
        return f"Somebody already changed those lines in {short}, so I left the file alone."
    before, _, after = text.rpartition(change["block"])
    if change["is_new"] and not (before + after).strip():
        os.remove(file)
        return f"Removed {short}, which I had created."
    with open(file, "w", encoding="utf-8", newline="") as opened:
        opened.write(before + after)
    return f"Took my lines out of {short}. Everything else in it is unchanged."


def _undo_mode(machine, change):
    if os.path.exists(change["file"]):
        os.chmod(change["file"], change["mode"])
    return f"{machine.short(change['file'])} is back to how it was."


def _undo_windows(machine, change):
    _change_windows_path(remove=change["folder"])
    return f"Took {machine.short(change['folder'])} off your PATH again."


def _check_folder(folder):
    """Refuse folders that would make the PATH unsafe."""
    if any(letter in folder for letter in "\"'$`\n;") or (os.name != "nt" and ":" in folder):
        raise CannotFix("The folder name has special characters, so please add it by hand.")
    if os.name != "nt" and commands.file_mode(folder) & 0o002:
        raise CannotFix("Anyone on this computer can put files in that folder. Adding it to "
                        "your PATH would let them run programs as you.")


def _uses_registry(machine):
    return machine.windows and machine.shell == "powershell"


def _change_windows_path(add=None, remove=None):
    import ctypes
    import winreg

    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, "Environment", 0,
                            winreg.KEY_READ | winreg.KEY_WRITE) as key:
        try:
            value, kind = winreg.QueryValueEx(key, "Path")
        except OSError:
            value, kind = "", winreg.REG_EXPAND_SZ
        folders = [f for f in value.split(";") if f]
        if remove:
            folders = [f for f in folders if f.lower() != remove.lower()]
        elif add.lower() not in [f.lower() for f in folders]:
            folders.append(add)
        winreg.SetValueEx(key, "Path", 0, kind, ";".join(folders))
    # Tell Windows, so that new terminals get the new PATH without a restart.
    ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x1A, 0, "Environment", 2, 2000, None)


def _remember(machine, change):
    _write(machine, _read(machine) + [change])


def _read(machine):
    try:
        with open(journal(machine), encoding="utf-8") as file:
            return json.load(file)
    except (OSError, ValueError):
        return []


def _write(machine, changes):
    os.makedirs(os.path.dirname(journal(machine)), exist_ok=True)
    with open(journal(machine), "w", encoding="utf-8") as file:
        json.dump(changes, file, indent=2)
