"""Find out why Python says "No module named ...".

The usual cause: the computer has several Pythons, and each one keeps its own
packages. The package went into one of them, and your code runs in another.

WhyNotFound, by Harikant Sharma.
"""
from __future__ import annotations

import ast
import glob
import json
import os
import re
from dataclasses import dataclass, field

from whynotfound import commands, names, places
from whynotfound.answer import LOST, MISSING, WORKS, Answer, Place

KIND = "Python package"

# A tiny program that each Python runs about itself. It never imports the package:
# it only asks where the package WOULD come from, so nothing of yours is started.
QUESTION = r"""
import sys, os
sys.path = [p for p in sys.path if p not in ("", os.getcwd())]
import json, importlib.util
try:
    import sysconfig
    managed = os.path.exists(os.path.join(sysconfig.get_path("stdlib"), "EXTERNALLY-MANAGED"))
except Exception:
    managed = False
found = {}
for name in sys.argv[1:]:
    try:
        spec = importlib.util.find_spec(name)
    except Exception:
        spec = None
    if spec is not None:
        where = list(spec.submodule_search_locations or [])
        named = spec.origin not in (None, "namespace")
        found[name] = spec.origin if named else (where or ["built in"])[0]
print(json.dumps({
    "version": "%d.%d.%d" % sys.version_info[:3], "prefix": sys.prefix,
    "venv": sys.prefix != sys.base_prefix, "managed": managed, "found": found,
}))
"""


@dataclass
class Python:
    """One Python on this computer, and which of the wanted packages it has."""

    file: str
    version: str
    prefix: str
    venv: bool = False
    managed: bool = False  # the system looks after this one and blocks pip install
    found: dict[str, str] = field(default_factory=dict)

    @property
    def short_version(self):
        return ".".join(self.version.split(".")[:2])


def ask(machine, file, modules):
    """Ask one Python about itself. Returns None if it doesn't answer."""
    # On a Mac without Apple's tools, this file only opens an install window. Don't start it.
    if machine.system == "mac" and file == "/usr/bin/python3" and not machine.run(
            ["/usr/bin/xcode-select", "-p"])[0]:
        return None
    worked, text = machine.run([file, "-c", QUESTION] + list(modules))
    try:
        return Python(file=file, **json.loads(text.splitlines()[-1])) if worked else None
    except (ValueError, IndexError, TypeError):
        return None


def current_python(machine, modules, chosen=None):
    """The Python that starts when you type python3 (or python)."""
    if chosen:
        file = chosen if os.path.isfile(chosen) else commands.which(machine, chosen)
    else:
        name = commands.which_python_name(machine)
        file = commands.which(machine, name) if name else None
    return ask(machine, file, modules) if file else None


def all_pythons(machine, modules):
    """Every other Python that can be found, asked about the same packages."""
    folders = [f for _, f in places.project_folders(machine)] + machine.path_folders
    folders += [f for _, f in places.usual_folders(machine)]
    inside = "Scripts" if machine.windows else "bin"
    for pattern in (
        ".pyenv/versions/*/bin", "miniconda3/envs/*/bin", "anaconda3/envs/*/bin",
        "miniforge3/envs/*/bin", ".local/share/uv/python/*/bin",
        ".local/share/uv/tools/*/" + inside, ".local/share/pipx/venvs/*/" + inside,
        ".local/pipx/venvs/*/" + inside, "pipx/venvs/*/" + inside, ".virtualenvs/*/" + inside,
    ):
        folders += sorted(glob.glob(os.path.join(glob.escape(machine.home), pattern)))

    real_files, result = set(), []
    for folder in folders:
        for file in _pythons_in(folder):
            # A venv's python is a link to the main one, so the folder is part of its identity.
            is_venv = os.path.isfile(os.path.join(os.path.dirname(folder), "pyvenv.cfg"))
            identity = folder if is_venv else os.path.realpath(file)
            if identity in real_files or commands.is_store_shortcut(machine, file):
                continue
            real_files.add(identity)
            python = ask(machine, file, modules)
            if python and not any(
                p.prefix == python.prefix and p.version == python.version for p in result
            ):
                result.append(python)
    return result


def _pythons_in(folder):
    try:
        files = sorted(os.listdir(folder), key=lambda f: (len(f), f))
    except OSError:
        return []
    return [os.path.join(folder, f) for f in files
            if re.match(r"^python(\d(\.\d+)?)?(\.exe)?$", f)]


def explain_module(machine, module, chosen=None, script_folder=None):
    """Look in every Python for a package and return an Answer."""
    module = module.split(".")[0]
    here = script_folder or machine.cwd
    python = current_python(machine, [module], chosen)
    if not python:
        answer = commands.explain_command(machine, chosen or "python3")
        answer.why = f"{module} is a Python package, but first you need Python. {answer.why}"
        return answer

    same_name = _file_with_same_name(here, module)
    if module in python.found:
        if same_name:
            return _hidden_by_your_file(machine, module, same_name)
        return Answer(
            module, KIND, WORKS, "works",
            headline="It works in the Python you use.",
            why="If your editor still complains, it is using a different Python. "
                "Pick this one in its settings.",
            places=[_place(machine, "your Python", python),
                    Place("the package", machine.short(python.found[module]))],
        )

    if module in names.REMOVED:
        gone_in, instead = names.REMOVED[module]
        if _at_least(python.version, gone_in):
            return Answer(
                module, KIND, MISSING, "removed-from-python",
                headline=f"It isn't lost. Python {gone_in} removed it.",
                why=f"You run Python {python.short_version}. Older versions included {module}, "
                    "so older code expects it.",
                places=[_place(machine, "your Python", python)],
                step_note=f"Use this instead: {instead}",
            )
    if module in ("tkinter", "_tkinter"):
        return _tkinter(machine, python)

    if same_name:
        return _your_own_file(machine, module, same_name, here, found_next_to_you=True)

    others = [p for p in all_pythons(machine, [module])
              if module in p.found and p.prefix != python.prefix]
    if others:
        return _in_another_python(machine, module, python, others)
    own_file = _search_project(here, module)
    if own_file:
        return _your_own_file(machine, module, own_file, here)
    return _nowhere(machine, module, python)


# ---- One function per cause ----


def _in_another_python(machine, module, python, others):
    other = others[0]
    versions = (f"Yours is {python.version}. The package is in {other.version}."
                if python.version != other.version else
                f"Both are Python {python.version}, but they are separate copies.")
    answer = Answer(
        module, KIND, LOST, "other-python",
        headline="It is installed, but in a different Python.",
        why="Each Python keeps its own packages and can't see the others'. "
            + versions,
        places=[_place(machine, "you are using", python)] +
               [_place(machine, "it is in", p) for p in others[:3]],
        steps=install_steps(machine, python, module),
        step_note="Install it for the Python you use",
        prevent=f"Type \"{_name(machine, python)} -m pip install\" instead of \"pip install\". "
                "Then the package always lands in the right Python.",
    )
    if other.venv and _is_project_venv(machine, other):
        answer.code = "venv-is-off"
        answer.headline = "It is in this project's environment, which isn't switched on."
        answer.why = (f"This project has its own Python in {machine.short(other.prefix)}. "
                      "Your terminal is still using the main one.")
        answer.steps = [commands.activate_command(machine, other.prefix)]
        answer.step_note = "Switch it on"
        answer.prevent = ("Do this in each new terminal. In VS Code, run "
                          "\"Python: Select Interpreter\" once and pick this environment.")
    elif "pipx" in other.prefix or os.path.join("uv", "tools") in other.prefix:
        answer.code = "app-only"
        answer.headline = "It was installed as an app, so your code can't import it."
        answer.why = ("pipx and \"uv tool\" give each app a private Python. "
                      "That is right for commands, but not for packages you import.")
    return answer


def _hidden_by_your_file(machine, module, file):
    return Answer(
        module, KIND, LOST, "hidden-by-your-file",
        headline="Your own file has the same name, so Python loads that instead.",
        why="Python looks next to your code first. It finds your "
            f"{os.path.basename(file)} and never reaches the real package.",
        places=[Place("your file", machine.short(file))],
        steps=[f"mv {os.path.basename(file)} my_{os.path.basename(file)}"],
        step_note="Rename your file",
        prevent="Don't name a file after a package you import.",
    )


def _your_own_file(machine, module, file, here, found_next_to_you=False):
    folder = os.path.dirname(file)
    if found_next_to_you:
        return Answer(
            module, "file", WORKS, "your-own-file",
            headline="It is your own file, and it is in this folder.",
            why="Python finds it when you start your code from here.",
            places=[Place("your file", machine.short(file))],
        )
    return Answer(
        module, "file", LOST, "your-own-file",
        headline="It is your own file, but Python is looking in another folder.",
        why="Python looks next to the script you start. "
            f"Your {os.path.basename(file)} is in {os.path.relpath(folder, here)}.",
        places=[Place("your file", machine.short(file))],
        steps=["from {} import {}".format(
            ".".join(os.path.relpath(folder, here).split(os.sep)), module)],
        step_note=f"Import it with its folder name, and start your code from {machine.short(here)}",
    )


def _tkinter(machine, python):
    package = {"mac": [f"brew install python-tk@{python.short_version}"],
               "linux": ["sudo apt install python3-tk"], "windows": []}[machine.system]
    return Answer(
        "tkinter", KIND, MISSING, "system-package",
        headline="It belongs to Python, but your system ships it separately.",
        why="pip can't install tkinter. It comes from the system's own installer.",
        places=[_place(machine, "your Python", python)],
        steps=package,
        step_note="Install the missing part" if package else
        "Run the Python installer again, choose Modify, and tick \"tcl/tk\"",
    )


def _nowhere(machine, module, python):
    package = names.PIP_NAMES.get(module, module)
    renamed = package != module
    return Answer(
        module, KIND, MISSING, "different-name" if renamed else "not-installed",
        headline=f"It isn't installed. Its install name is {package}." if renamed else
        "It isn't installed in any Python here.",
        why=f"You import {module}, but the package is called {package}." if renamed else
            "I asked every Python I could find on this computer.",
        places=[_place(machine, "your Python", python)],
        steps=install_steps(machine, python, module),
        step_note="Install it for the Python you use",
        prevent="" if renamed else
        "Check the name on pypi.org first. Copycat packages use names that look almost right.",
    )


# ---- Small helpers ----


def install_steps(machine, python, module):
    """The install command that goes into exactly this Python."""
    package = names.PIP_NAMES.get(module, module)
    if python.managed and not python.venv:
        # The system protects this Python, so make an environment for the project.
        venv = os.path.join(machine.cwd, ".venv")
        steps = [] if os.path.isdir(venv) else [f"{_name(machine, python)} -m venv .venv"]
        return steps + [
            commands.activate_command(machine, ".venv"), f"python -m pip install {package}"]
    return [f"{_name(machine, python)} -m pip install {package}"]


def pip_goes_elsewhere(machine):
    """If typing "pip" fills a different Python than typing "python", return both."""
    pip = commands.which(machine, "pip") or commands.which(machine, "pip3")
    python = current_python(machine, [])
    if not pip or not python:
        return None
    # pip answers: pip 25.0 from /somewhere/site-packages/pip (python 3.11)
    text = machine.run([pip, "--version"])[1]
    found = re.search(r"from (.+) \(python (\d+\.\d+)\)", text)
    if not found or found.group(2) == python.short_version:
        return None
    return pip, found.group(2), python


def imports_in(file):
    """The packages that a Python file needs, without running it.

    Imports inside "try:" are left out, because the file can live without them.
    """
    try:
        with open(file, "rb") as opened:
            tree = ast.parse(opened.read())
    except (OSError, SyntaxError, ValueError):
        return []
    found = []

    def look(node):
        if isinstance(node, ast.Try):
            return
        if isinstance(node, ast.Import):
            found.extend(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            found.append(node.module.split(".")[0])
        for child in ast.iter_child_nodes(node):
            look(child)

    look(tree)
    return list(dict.fromkeys(found))


def missing_from(machine, file, chosen=None):
    """The imports in a Python file that would fail, as a list of Answers."""
    folder = os.path.dirname(os.path.abspath(os.path.join(machine.cwd, file)))
    wanted = imports_in(os.path.join(machine.cwd, file))
    python = current_python(machine, wanted, chosen)
    if not python:
        return [explain_module(machine, wanted[0], chosen, folder)] if wanted else []
    missing: list[str] = [name for name in wanted
                          if name not in python.found and not _file_with_same_name(folder, name)]
    hidden = [name for name in wanted if name in python.found
              and "site-packages" in python.found[name] and _file_with_same_name(folder, name)]
    return [explain_module(machine, name, chosen, folder) for name in missing + hidden]


def _place(machine, label, python):
    kind = "environment " if python.venv else ""
    return Place(label, f"{machine.short(python.file)}  ({kind}Python {python.version})")


def _name(machine, python):
    """What to type to start this Python: "python3" when that is enough, else its full path."""
    for name in ("python3", "python", "py"):
        if commands.which(machine, name) == python.file:
            return name
    return commands.quoted(machine.short(python.file))


def _is_project_venv(machine, python):
    folder = os.path.dirname(python.prefix)
    if folder == machine.home and machine.cwd != machine.home:
        return False
    return folder in places.parents(machine.cwd, machine.home)


def _file_with_same_name(folder, module):
    file = os.path.join(folder, module + ".py")
    if os.path.isfile(file):
        return file
    package = os.path.join(folder, module, "__init__.py")
    return package if os.path.isfile(package) else None


def _search_project(folder, module, depth=3):
    """Look a few folders down for your own file with this name."""
    start = folder.rstrip(os.sep).count(os.sep)
    skip = {"node_modules", "site-packages", "__pycache__", "venv", "env", "build", "dist"}
    for current, folders, _ in os.walk(folder):
        if current.count(os.sep) - start >= depth:
            folders[:] = []
        folders[:] = sorted(f for f in folders if f not in skip and not f.startswith("."))
        file = _file_with_same_name(current, module)
        if file and current != folder:
            return file
    return None


def _at_least(version, other):
    return [int(n) for n in version.split(".")[:2]] >= [int(n) for n in other.split(".")]
