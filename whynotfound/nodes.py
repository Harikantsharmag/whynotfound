"""Find out why Node.js says "Cannot find module ...".

WhyNotFound, by Harikant Sharma.
"""

import json
import os
import re

from whynotfound import places
from whynotfound.answer import LOST, MISSING, WORKS, Answer, Place

KIND = "Node package"

# The lock file shows which installer a project uses.
LOCK_FILES = [("pnpm-lock.yaml", "pnpm"), ("yarn.lock", "yarn"), ("bun.lock", "bun"),
              ("bun.lockb", "bun"), ("package-lock.json", "npm")]
FILE_ENDINGS = ["", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".json",
                "/index.js", "/index.ts", "/index.tsx"]


def explain_package(machine, wanted, script_folder=None):
    """Look for a Node package (or one of your own files) and return an Answer."""
    here = script_folder or machine.cwd
    if wanted.startswith((".", "/")) or re.match(r"^[A-Za-z]:[\\/]", wanted):
        return _your_file(machine, wanted, here)

    name = package_name(wanted)
    folders = places.parents(here, machine.home)
    for folder in folders:
        spot = os.path.join(folder, "node_modules", *name.split("/"))
        if os.path.isdir(spot):
            return Answer(
                name, KIND, WORKS, "works",
                headline="It is installed for this project.",
                why="If the error stays, the package may be damaged or half installed.",
                places=[Place("found here", machine.short(spot))],
                steps=[f"{installer(folders)} install"],
                step_note="Still an error? Install the project's packages again",
            )

    project = next((f for f in folders if os.path.isfile(os.path.join(f, "package.json"))), None)
    if project and name in listed_packages(project):
        tool = installer(folders)
        return Answer(
            name, KIND, LOST, "not-installed-yet",
            headline="Your project asks for it, but nobody has installed it yet.",
            why="package.json is only a shopping list. The packages arrive when you run "
                "the installer. This is normal after you copy or clone a project.",
            places=[Place("on the list", machine.short(os.path.join(project, "package.json")))],
            steps=_go_to(machine, project, here) + [f"{tool} install"],
            step_note="Install everything on the list",
            prevent="Do this after each git clone, and after a git pull that changes package.json.",
        )

    elsewhere = _global_copy(machine, name)
    tool = installer(folders)
    add = "npm install" if tool == "npm" else f"{tool} add"
    if elsewhere:
        return Answer(
            name, KIND, LOST, "installed-globally",
            headline="It is installed, but not for this project.",
            why="\"npm install -g\" is for commands you type. Code can only load packages "
                "from its own project.",
            places=[Place("found here", machine.short(elsewhere))],
            steps=_go_to(machine, project, here) + [f"{add} {name}"],
            step_note="Install it in the project too",
            prevent="Leave out -g for anything your code loads.",
        )
    nested = _project_below(here)
    if not project and nested:
        return Answer(
            name, KIND, LOST, "wrong-folder",
            headline="You are one folder too high.",
            why="Node looks here and upwards, never down. "
                f"The project is in {os.path.basename(nested)}.",
            places=[Place("the project", machine.short(nested))],
            steps=[f"cd {os.path.relpath(nested, here)}"], step_note="Go into the project",
        )
    return Answer(
        name, KIND, MISSING, "not-installed",
        headline="It isn't installed.",
        why="It isn't in node_modules and it isn't listed in package.json.",
        steps=_go_to(machine, project, here) + [f"{add} {name}"],
        step_note="Install it",
        prevent="Check the name on npmjs.com first. Copycat packages use names that look "
                "almost right.",
    )


def _your_file(machine, wanted, here):
    """require("./thing"): one of your own files."""
    full = os.path.normpath(os.path.join(here, wanted))
    label = os.path.basename(full)
    for ending in FILE_ENDINGS:
        if _exact_file(full + ending):
            if ending:
                return Answer(
                    wanted, "file", LOST, "needs-file-ending",
                    headline="The file is there, but its ending is missing.",
                    why="With \"import\", Node wants the full file name, with its ending.",
                    places=[Place("your file", machine.short(full + ending))],
                    steps=[f'import ... from "{wanted + ending}"'],
                    step_note="Write the full name",
                )
            return Answer(wanted, "file", WORKS, "works", "The file is there.",
                          "Node can load it from this folder.",
                          places=[Place("your file", machine.short(full))])
    similar = _different_capitals(full)
    if similar:
        return Answer(
            wanted, "file", LOST, "capital-letters",
            headline="The capital letters don't match.",
            why="Windows and macOS don't mind, but Linux does. That is why code can work on "
                "your computer and fail on the server.",
            places=[Place("you asked for", label), Place("the file is", os.path.basename(similar))],
            step_note="Copy the exact spelling of the file name",
        )
    return Answer(
        wanted, "file", MISSING, "no-such-file",
        headline="There is no file at that place.",
        why=f"The path starts from {machine.short(here)}.",
        places=[Place("Node looked for", machine.short(full))],
        step_note="Check the spelling and the folder",
    )


# ---- Small helpers ----


def package_name(wanted):
    """"lodash/fp" -> "lodash" and "@scope/tool/part" -> "@scope/tool"."""
    parts = wanted.replace("node:", "").split("/")
    return "/".join(parts[:2]) if wanted.startswith("@") else parts[0]


def listed_packages(project):
    try:
        with open(os.path.join(project, "package.json"), encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, ValueError):
        return set()
    listed = set()
    for part in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
        if isinstance(data, dict) and isinstance(data.get(part), dict):
            listed.update(data[part])
    return listed


def installer(folders):
    for folder in folders:
        for lock, tool in LOCK_FILES:
            if os.path.isfile(os.path.join(folder, lock)):
                return tool
    return "npm"


def imports_in(file):
    """The packages and files that a JavaScript file loads."""
    try:
        with open(file, encoding="utf-8", errors="replace") as opened:
            text = opened.read()
    except OSError:
        return []
    text = re.sub(r"/\*.*?\*/|(?m:^\s*//[^\n]*)", "", text, flags=re.DOTALL)
    found = re.findall(
        r"""(?:\bfrom\s*|\brequire\(\s*|\bimport\s*\(?\s*)['"]([^'"\n]+)['"]""", text)
    return [name for name in dict.fromkeys(found) if name.split("/")[0] not in BUILT_IN
            and not name.startswith("node:")]


def missing_from(machine, file):
    """The imports in a JavaScript file that would fail, as a list of Answers."""
    file = os.path.join(machine.cwd, file)
    folder = os.path.dirname(os.path.abspath(file))
    answers = [explain_package(machine, name, folder) for name in imports_in(file)]
    old_style = not file.endswith(".mjs")  # require() may leave the file ending out
    return [a for a in answers if a.status != WORKS
            and not (old_style and a.code == "needs-file-ending")]


def _go_to(machine, project, here):
    if not project or project == here:
        return []
    return [f"cd {machine.short(project)}"]


def _global_copy(machine, name):
    for _, folder in places.usual_folders(machine) + [("", f) for f in machine.path_folders]:
        for middle in ("../lib/node_modules", "node_modules"):
            spot = os.path.normpath(os.path.join(folder, middle, *name.split("/")))
            if os.path.isdir(spot):
                return spot
    return None


def _project_below(folder):
    try:
        for name in sorted(os.listdir(folder)):
            inside = os.path.join(folder, name)
            if name != "node_modules" and os.path.isfile(os.path.join(inside, "package.json")):
                return inside
    except OSError:
        pass
    return None


def _exact_file(path):
    """True only when the capital letters match too, on every system."""
    try:
        return os.path.isfile(path) and os.path.basename(path) in os.listdir(os.path.dirname(path))
    except OSError:
        return False


def _different_capitals(path):
    try:
        files = os.listdir(os.path.dirname(path))
    except OSError:
        return None
    wanted = {(os.path.basename(path) + e).lower() for e in FILE_ENDINGS if "/" not in e}
    return next((os.path.join(os.path.dirname(path), f) for f in files if f.lower() in wanted),
                None)


BUILT_IN = {
    "assert", "async_hooks", "buffer", "child_process", "cluster", "console", "constants",
    "crypto", "dgram", "diagnostics_channel", "dns", "domain", "events", "fs", "http", "http2",
    "https", "inspector", "module", "net", "os", "path", "perf_hooks", "process", "punycode",
    "querystring", "readline", "repl", "stream", "string_decoder", "sys", "timers", "tls",
    "trace_events", "tty", "url", "util", "v8", "vm", "wasi", "worker_threads", "zlib",
}
