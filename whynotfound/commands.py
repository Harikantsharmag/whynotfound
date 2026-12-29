"""Find out why a command isn't found.

WhyNotFound, by Harikant Sharma.
"""

import difflib
import os
import re
import stat

from whynotfound import names, places, shells
from whynotfound.answer import LOST, MISSING, WORKS, Answer, Fix, Place

KIND = "command"


def explain_command(machine, name, quick=False):
    """Look everywhere for a command and return an Answer.

    quick=True skips the slower checks. The terminal helper uses it, so that a
    typing mistake is answered straight away.
    """
    if "/" in name or "\\" in name:
        return _explain_path(machine, name)

    on_path = [(folder, find_in(machine, folder, name)) for folder in machine.path_folders]
    on_path = [(folder, file) for folder, file in on_path if file]
    ready = [(folder, file) for folder, file in on_path if is_ready(machine, file)]
    if ready:
        return _works(machine, name, ready)
    if on_path:
        return _broken(machine, name, on_path[0][1])

    for who, folder in places.project_folders(machine):
        if find_in(machine, folder, name) and not machine.on_path(folder):
            return _in_project(machine, name, who, folder)

    hidden = [
        (who, folder, find_in(machine, folder, name))
        for who, folder in places.usual_folders(machine)
        if not machine.on_path(folder)
    ]
    hidden = [spot for spot in hidden if spot[2] and is_ready(machine, spot[2])]
    if hidden:
        return _not_on_path(machine, name, hidden)

    return _other_name(machine, name) or (
        None if quick else _as_python_module(machine, name)
    ) or _nowhere(machine, name)


# ---- One function per cause ----


def _works(machine, name, ready):
    folder, file = ready[0]
    answer = Answer(
        name, KIND, WORKS, "works",
        headline="It works. Your terminal can find it.",
        why=f"It is in {machine.short(folder)}, which is on your PATH.",
        places=[Place("your terminal uses", machine.short(file))],
    )
    if is_store_shortcut(machine, file):
        answer.status, answer.code = LOST, "store-shortcut"
        answer.headline = "This is only a shortcut to the Microsoft Store, not the real program."
        answer.why = (f"Windows ships an empty {name} that opens the Store. "
                      "The real one isn't installed, or comes later on your PATH.")
        answer.steps = ["py --version", "winget install Python.Python.3.13"]
        answer.step_note = "See if Python is already there. If it isn't, install it"
        answer.prevent = ("Turn the shortcut off: Settings > Apps > Advanced app settings > "
                          "App execution aliases.")
        return answer
    others = [other for _, other in ready[1:]
              if os.path.realpath(other) != os.path.realpath(file)]
    if others:
        answer.code = "several-copies"
        answer.headline = (f"It works, but you have {len(others) + 1} copies "
                           "and only the first is used.")
        answer.why = ("Your computer searches the PATH folders in order and stops at the first "
                      "match. If the version looks wrong, this is why.")
        answer.places += [Place("never reached", machine.short(file)) for file in others]
    if not machine.windows:
        answer.steps = ["hash -r" if machine.shell != "fish" else "exec fish"]
        answer.step_note = "Still an error? Your terminal may remember an old place. Make it forget"
    return answer


def _broken(machine, name, file):
    if os.path.islink(file) and not os.path.exists(file):
        target = os.path.join(os.path.dirname(file), os.readlink(file))
        return Answer(
            name, KIND, LOST, "broken-link",
            headline="There is a shortcut to it, but the real program is gone.",
            why="The shortcut points to a file that was moved or removed. "
                "This often happens after an upgrade.",
            places=[Place("the shortcut", machine.short(file)),
                    Place("points to (missing)", machine.short(os.path.normpath(target)))],
            steps=[f"rm {quoted(machine.short(file))}"],
            step_note=f"Delete the dead shortcut, then install {name} again",
        )
    return Answer(
        name, KIND, LOST, "not-runnable",
        headline="It is there, but the file isn't allowed to run.",
        why="On macOS and Linux a file needs permission before it can start as a program.",
        places=[Place("the file", machine.short(file))],
        steps=[f"chmod +x {quoted(machine.short(file))}"],
        step_note="Give it permission",
        fix=Fix("make-runnable", file),
    )


def _in_project(machine, name, who, folder):
    node = folder.endswith(".bin")
    if node:
        steps, note = [f"npx {name}"], "Start it with npx, which looks inside the project"
        prevent = 'Or add it to "scripts" in package.json. npm finds it there by itself.'
    else:
        steps, note = [activate_command(machine, os.path.dirname(folder))], "Switch it on"
        prevent = "Do this in each new terminal, or let your editor do it for you."
    return Answer(
        name, KIND, LOST, "in-project",
        headline="It is installed, but only inside this project.",
        why=f"It belongs to {who}, and terminals don't look in there by themselves.",
        places=[Place(who, machine.short(folder))],
        steps=steps, step_note=note, prevent=prevent,
    )


def _not_on_path(machine, name, hidden):
    who, folder, file = hidden[0]
    answer = Answer(
        name, KIND, LOST, "not-on-path",
        headline="It is installed, but your terminal isn't looking there.",
        why="Your terminal only looks in a list of folders called the PATH. "
            f"{name} is in a folder that isn't on that list.",
        places=[Place(f"found here ({maker})", machine.short(spot)) for maker, _, spot in hidden],
        steps=shells.add_by_hand(machine, folder),
        step_note="Add that folder to the list",
        prevent="Nothing to remember. This fixes every program in that folder, now and later.",
        fix=Fix("add-to-path", folder),
    )
    if machine.windows and machine.shell == "powershell":
        saved = {machine.same(f) for f in shells.windows_saved_path(machine)}
        if machine.same(folder) in saved:
            return _reopen(answer, "Windows already has the right setting")
        return answer

    mentions = shells.settings_that_mention(machine, folder)
    if any(shell == machine.shell for shell, _ in mentions):
        file = next(file for shell, file in mentions if shell == machine.shell)
        return _reopen(answer, f"{machine.short(file)} already has the right line")
    if mentions:
        shell, file = mentions[0]
        answer.code = "wrong-settings-file"
        answer.headline = "The setting is there, but in a file your terminal never reads."
        answer.why = (f"You use {machine.shell}, but the folder was added in "
                      f"{machine.short(file)}, which only {shell} reads.")
        answer.step_note = "Add the folder to the right file"
    return answer


def _reopen(answer, reason):
    answer.code, answer.fix = "old-terminal", None
    answer.headline = "It is ready. This terminal is just too old to know."
    answer.why = f"{reason}, but a terminal only reads its settings when it opens."
    answer.steps, answer.step_note = [], "Close this terminal and open a new one"
    answer.prevent = "In VS Code, close the whole program, not only the terminal panel."
    return answer


def _other_name(machine, name):
    """python/python3 mix-ups, and typing mistakes."""
    twin = {"python": "python3", "pip": "pip3", "python3": "python", "pip3": "pip"}.get(name)
    if twin and which(machine, twin):
        answer = Answer(
            name, KIND, LOST, "other-name",
            headline=f"On this computer it is called {twin}.",
            why=f"Many systems only install the name with a 3, because plain {name} used to mean "
                "Python 2." if twin.endswith("3") else
                "This computer only has the name without the 3.",
            places=[Place("use this one", machine.short(which(machine, twin)))],
            steps=[f"{twin} --version"], step_note="Use this name instead",
        )
        if name.startswith("pip"):
            answer.steps = [f"{which_python_name(machine) or 'python3'} -m pip --version"]
            answer.prevent = "This form always matches the Python you run."
        return answer
    close = similar_commands(machine, name)
    if close and name not in names.HOMEPAGES:
        return Answer(
            name, KIND, MISSING, "typing-mistake",
            headline=f"There is no {name}. Did you mean {' or '.join(close)}?",
            why="Nothing with that exact name is installed, but the names above are.",
            steps=[close[0]], step_note="Try this",
        )
    return None


def _as_python_module(machine, name):
    """pip install worked, but only "python3 -m name" starts it."""
    if name not in names.RUNS_AS_MODULE:
        return None
    module = "pip" if name == "pip3" else name
    python = which_python_name(machine)
    if python and machine.run([which(machine, python), "-m", module, "--version"])[0]:
        return Answer(
            name, KIND, LOST, "runs-as-module",
            headline="It is installed. It just starts another way.",
            why=f"Python has {module}, but there is no separate {name} program on your PATH.",
            places=[Place("inside", machine.short(which(machine, python)))],
            steps=[f"{python} -m {module} --version"],
            step_note="Start it through Python",
            prevent=f"\"{python} -m {module}\" always works, and always uses the right Python.",
        )
    return None


def _nowhere(machine, name):
    page = names.HOMEPAGES.get(name)
    return Answer(
        name, KIND, MISSING, "not-installed",
        headline="It isn't on this computer.",
        why=f"I looked in the {len(machine.path_folders)} folders on your PATH "
            "and in every usual install folder.",
        steps=[], step_note=f"Install it from {page}" if page else
        "Install it, then ask me again if it still isn't found",
        prevent="If the installer said it worked, look for the folder name it printed."
        if not page else "",
    )


def _explain_path(machine, name):
    """The person typed a path, such as ./run.sh, instead of a bare name."""
    file = os.path.join(machine.cwd, os.path.expanduser(name))
    if os.path.isfile(file):
        if is_ready(machine, file):
            missing = _missing_interpreter(machine, file)
            if missing:
                return missing
            return Answer(name, KIND, WORKS, "works", "It is there and it can run.",
                          "You gave its exact place, so the PATH isn't used.")
        return _broken(machine, name, file)
    return Answer(
        name, "file", MISSING, "no-such-file",
        headline="There is no file at that place.",
        why=f"You are in {machine.short(machine.cwd)}, and the path starts from there.",
        step_note="Check the spelling, or go to the folder that has the file",
    )


def _missing_interpreter(machine, file):
    """A script that starts with "#!/usr/bin/env thing" fails if thing is missing."""
    try:
        with open(file, "rb") as opened:
            first = opened.readline(200)
    except OSError:
        return None
    found = re.match(rb"#!\s*(\S+)(?:\s+(\S+))?", first)
    if not found:
        return None
    if first.rstrip(b"\n").endswith(b"\r"):
        return Answer(
            os.path.basename(file), "file", LOST, "windows-line-endings",
            headline="The file was saved with Windows line endings.",
            why="Its first line ends with a hidden character, so the computer looks for a "
                "program whose name doesn't exist.",
            steps=[f"sed -i.bak 's/\\r$//' {quoted(machine.short(file))}"],
            step_note="Remove the hidden characters (a .bak copy is kept)",
            prevent="In Git, add a .gitattributes file with the line: *.sh text eol=lf",
        )
    program = found.group(1).decode("utf-8", "replace")
    if program.endswith("/env") and found.group(2):
        wanted = found.group(2).decode("utf-8", "replace")
        if not which(machine, wanted):
            answer = explain_command(machine, wanted)
            answer.why = f"The script needs {wanted} to run. {answer.why}"
            return answer
    return None


# ---- Small helpers, also used by the other files ----


def find_in(machine, folder, name):
    """The full path of a command inside one folder, or None."""
    endings = [""]
    if machine.windows:
        endings = (machine.env.get("PATHEXT") or ".COM;.EXE;.BAT;.CMD").lower().split(";")
        endings = [""] + endings if os.path.splitext(name)[1] else endings + [".ps1"]
    for ending in endings:
        file = os.path.join(folder, name + ending)
        if os.path.isfile(file) or os.path.islink(file):
            return file
    return None


def is_ready(machine, file):
    return os.path.isfile(file) and (machine.windows or os.access(file, os.X_OK))


def is_store_shortcut(machine, file):
    """Windows has fake python.exe files that only open the Microsoft Store."""
    if not machine.windows or "windowsapps" not in file.lower():
        return False
    name = os.path.basename(file).lower()
    return name.startswith("python") and not machine.run([file, "--version"])[1]


def which(machine, name):
    """The file your terminal would start for this name, or None."""
    for folder in machine.path_folders:
        file = find_in(machine, folder, name)
        if file and is_ready(machine, file):
            return file
    return None


def which_python_name(machine):
    """The name to type for Python here: "python" or "python3"."""
    order = ("python", "py", "python3") if machine.windows else ("python3", "python")
    if machine.env.get("VIRTUAL_ENV"):
        order = ("python",) + order
    for name in order:
        file = which(machine, name)
        if file and not is_store_shortcut(machine, file):
            return name
    return None


def all_commands(machine):
    """The name of every command on the PATH. Used to spot typing mistakes."""
    found = set()
    for folder in machine.path_folders:
        try:
            files = os.listdir(folder)
        except OSError:
            continue
        found.update(os.path.splitext(f)[0] if machine.windows else f for f in files)
    return sorted(found)


def similar_commands(machine, name):
    """Up to three commands that look like a typing mistake of this name."""
    every = all_commands(machine)
    swapped = [c for c in every if sorted(c) == sorted(name)]  # gti -> git
    close = difflib.get_close_matches(name, every, n=3, cutoff=0.8 if len(name) > 4 else 0.85)
    return list(dict.fromkeys(swapped + close))[:3]


def activate_command(machine, venv):
    """The command that switches a Python environment on."""
    venv = machine.short(venv)
    if machine.windows and machine.shell == "powershell":
        script = os.path.join(venv.replace("~", "$HOME", 1), "Scripts", "Activate.ps1")
        return f"& {quoted(script)}"
    inside = "Scripts" if machine.windows else "bin"
    ending = ".fish" if machine.shell == "fish" else ""
    script = quoted(f"{venv}/{inside}/activate{ending}")
    return f"source {script}"


def quoted(path):
    """Add quotes when a path has a space, so that the command can be pasted safely."""
    if re.match(r"^[\w@%+=:,./~$\\-]+$", path):
        return path
    if path.startswith("~/"):
        path = "$HOME" + path[1:]
    return f'"{path}"'


def file_mode(file):
    return stat.S_IMODE(os.stat(file).st_mode)
