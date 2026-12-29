"""Check the whole setup, to catch the problem before it happens.

WhyNotFound, by Harikant Sharma.
"""

import os
from dataclasses import dataclass

from whynotfound import commands, helper, places, pythons, shells

WATCHED = ["python3", "python", "pip", "node", "npm", "git", "java", "ruby", "go"]
# Folders that are often off the PATH on purpose.
QUIET = {"system tools", "Homebrew, kept separate", "programs you installed by hand"}


@dataclass
class Note:
    good: bool
    title: str
    detail: str = ""
    step: str = ""


def check(machine):
    """Return a list of Notes, problems first."""
    notes = (_hidden_folders(machine) + _pip_mismatch(machine) + _several_copies(machine) +
             _dead_folders(machine) + _unsafe_folders(machine) + _helper(machine))
    return sorted(notes, key=lambda note: note.good)


def _hidden_folders(machine):
    notes, seen = [], set()
    for who, folder in places.usual_folders(machine):
        if who in QUIET or machine.on_path(folder) or who in seen:
            continue
        programs = [f for f in sorted(os.listdir(folder))
                    if commands.is_ready(machine, os.path.join(folder, f))
                    and not commands.which(machine, os.path.splitext(f)[0])]
        if programs:
            seen.add(who)
            shown = ", ".join(programs[:4]) + (" and more" if len(programs) > 4 else "")
            count = "1 program" if len(programs) == 1 else f"{len(programs)} programs"
            notes.append(Note(
                False, f"{count} from {who} can't be found",
                f"{machine.short(folder)} has {shown}, but it isn't on your PATH.",
                shells.add_by_hand(machine, folder)[0]))
    return notes or [Note(True, "Every install folder with programs is on your PATH")]


def _pip_mismatch(machine):
    pair = pythons.pip_goes_elsewhere(machine)
    if not pair:
        return [Note(True, "pip and Python match")] if commands.which(machine, "pip") else []
    pip, version, python = pair
    return [Note(
        False, f"pip fills Python {version}, but you run Python {python.short_version}",
        f"Packages you install with {machine.short(pip)} land where your code doesn't look.",
        f"{commands.which_python_name(machine) or 'python3'} -m pip install <package>")]


def _several_copies(machine):
    notes = []
    for name in WATCHED:
        copies = {}
        for folder in machine.path_folders:
            file = commands.find_in(machine, folder, name)
            if file and commands.is_ready(machine, file):
                copies.setdefault(os.path.realpath(file), file)
        if len(copies) > 1:
            files = [machine.short(f) for f in copies.values()]
            notes.append(Note(True, f"You have {len(files)} copies of {name}",
                              f"Your terminal uses {files[0]}."))
    return notes


def _dead_folders(machine):
    dead = [f for f in machine.path_folders if not os.path.isdir(f)]
    if not dead:
        return []
    count = "1 PATH folder doesn't" if len(dead) == 1 else f"{len(dead)} PATH folders don't"
    shown = ", ".join(machine.short(folder) for folder in dead[:3])
    return [Note(True, f"{count} exist any more", f"Harmless: {shown}")]


def _unsafe_folders(machine):
    notes = []
    for folder in machine.path_folders:
        if not os.path.isabs(folder):
            notes.append(Note(
                False, f"Your PATH includes the folder you happen to be in ({folder})",
                "Any project you open could swap a normal command for its own.",
                f"Take {folder} out of the PATH line in your settings"))
        elif not machine.windows and os.path.isdir(folder) and (
                commands.file_mode(folder) & 0o002):
            notes.append(Note(
                False, f"Anyone can put programs in {machine.short(folder)}",
                "It is on your PATH, so you could run somebody else's file by mistake.",
                f"sudo chmod o-w {commands.quoted(folder)}"))
    return notes


def _helper(machine):
    if helper.is_on(machine):
        return [Note(True, "The helper is on")]
    return [Note(True, "The helper is off",
                 "Turn it on and errors explain themselves: whynotfound helper on")]
