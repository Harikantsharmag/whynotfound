"""What happens when you type "whynotfound".

WhyNotFound, by Harikant Sharma.
"""

import argparse
import json
import os
import subprocess
import sys

from whynotfound import __version__, checkup, commands, fixes, helper, names, nodes, pythons
from whynotfound.answer import LOST, MISSING, WORKS, Answer
from whynotfound.errors import read_error
from whynotfound.machine import Machine
from whynotfound.report import Printer

ABOUT = """\
Find out why something you installed "isn't there", and how to fix it.

  whynotfound requests             a command, a Python package or a Node package
  whynotfound app.py               check every import in a Python or Node file
  whynotfound "the error text"     paste an error message
  whynotfound run python3 app.py   run a command, and explain it if it fails

  whynotfound checkup              check this computer for hidden problems
  whynotfound helper on            explain errors the moment they happen
  whynotfound undo                 take back the last change made by --fix
"""

SCRIPTS = (".py", ".js", ".mjs", ".cjs")


def main(arguments=None, machine=None, printer=None):
    """Returns 0 if all is well, 1 if something was wrong, 2 if it isn't installed."""
    arguments = list(sys.argv[1:] if arguments is None else arguments)
    machine = machine or Machine()
    printer = printer or Printer()

    # "run" comes first, because everything after it belongs to the other program.
    if arguments[:1] == ["run"] and len(arguments) > 1:
        return run_and_explain(machine, printer, arguments[1:])

    options = _parser().parse_args(arguments)
    if options.helper_command:
        return _helper_command(machine, printer, options.helper_command)
    if options.helper_after:
        for answer in helper.after_failure(machine, options.helper_after):
            printer.answer(answer)
        return 0

    words = options.words
    if words == ["checkup"]:
        notes = checkup.check(machine)
        printer.notes(notes)
        return 0 if all(note.good for note in notes) else 1
    if words == ["undo"]:
        printer.line(fixes.undo(machine) or "There is nothing to undo.")
        return 0
    if words[:1] == ["helper"] and words[1:] in (["on"], ["off"]):
        change = helper.switch_on if words[1] == "on" else helper.switch_off
        printer.line(change(machine))
        return 0

    text = " ".join(words)
    if not text and not sys.stdin.isatty():
        text = sys.stdin.read()  # python3 app.py 2>&1 | whynotfound
    if not text.strip():
        printer.line(ABOUT)
        return 0

    answers = explain(machine, text.strip(), options.kind, options.python)
    if options.json:
        printer.line(json.dumps([answer.as_dict() for answer in answers], indent=2))
    else:
        for answer in answers:
            printer.answer(answer)
        _offer_fix(machine, printer, answers, options)
    return _exit_code(answers)


def explain(machine, text, kind=None, python=None):
    """Turn whatever the person gave us into a list of Answers."""
    file = os.path.join(machine.cwd, text)
    if not kind and text.endswith(SCRIPTS) and os.path.isfile(file):
        missing = (pythons.missing_from(machine, text, python) if text.endswith(".py")
                   else nodes.missing_from(machine, text))
        return missing or [Answer(
            text, "file", WORKS, "works", "Every import in this file can be found.",
            "I checked each one without running the file.")]
    if not kind:
        seen = read_error(text)
        if seen:
            kind, text = seen
        elif " " in text or "\n" in text:
            return [Answer(
                "this message", "error", MISSING, "not-understood",
                headline="I don't see a missing command or package in that text.",
                why="I look for messages such as \"command not found\", \"No module named\" "
                    "and \"Cannot find module\".",
                step_note="Give me just the name instead, for example: whynotfound requests")]
    if kind == "command":
        return [commands.explain_command(machine, text)]
    if kind == "python":
        return [pythons.explain_module(machine, text, python)]
    if kind == "node" or text.startswith("@"):
        return [nodes.explain_package(machine, text)]
    if "/" in text or "\\" in text:
        return [commands.explain_command(machine, text)]
    return _look_everywhere(machine, text, python)


def _look_everywhere(machine, name, python):
    """Only a name was given, so it could be a command or a package."""
    answers = [commands.explain_command(machine, name),
               pythons.explain_module(machine, name, python),
               nodes.explain_package(machine, name)]
    # Without Python, the package search reports on Python itself. That isn't the question.
    answers = [answer for answer in answers if answer.name.split(".")[0] == name.split(".")[0]]
    found = [a for a in answers if a.status == LOST and a.code != "wrong-folder"]
    found += [a for a in answers if a.status == WORKS]
    if found:
        return found
    known = [a for a in answers if a.code in ("typing-mistake", "different-name",
                                              "removed-from-python", "system-package")]
    if known:
        return known[-1:]
    if name in names.HOMEPAGES:
        return answers[:1]
    installs = [step for a in answers[1:] for step in a.steps]
    return [Answer(
        name, "command or package", MISSING, "not-installed",
        headline=f"Nothing called {name} is on this computer.",
        why="I looked for a command, a Python package and a Node package.",
        steps=installs, step_note="If it is a package, install it with one of these",
        prevent="Check the name on pypi.org or npmjs.com first. Copycat packages use names "
                "that look almost right.")]


def run_and_explain(machine, printer, command):
    """Run a command as normal. If it fails because something is missing, explain it."""
    try:
        running = subprocess.Popen(command, stderr=subprocess.PIPE)
    except FileNotFoundError:
        printer.answer(commands.explain_command(machine, command[0]))
        return 127
    except PermissionError:
        printer.answer(commands.explain_command(machine, command[0]))
        return 126
    errors = []
    for line in running.stderr:
        sys.stderr.buffer.write(line)
        sys.stderr.flush()
        errors = (errors + [line.decode("utf-8", "replace")])[-200:]
    code = running.wait()
    seen = read_error("".join(errors)) if code else None
    if seen:
        kind, name = seen
        python = command[0] if os.path.basename(command[0]).startswith("py") else None
        for answer in explain(machine, name, kind, python):
            printer.answer(answer)
    return code


def _helper_command(machine, printer, name):
    """Called by the shell. Says nothing (and returns 1) when it has nothing useful to add."""
    answer = commands.explain_command(machine, name, quick=True)
    if answer.code == "not-installed" and name not in names.HOMEPAGES:
        return 1
    printer.answer(answer)
    if answer.fix:
        printer.line(f"  Or let me do it: whynotfound {name} --fix\n")
    return 0


def _offer_fix(machine, printer, answers, options):
    fix = next((answer.fix for answer in answers if answer.fix), None)
    if not fix:
        if options.fix:
            printer.line("  There is nothing here that I can change safely by myself. "
                         "Use the steps above.")
        return
    if not options.fix:
        printer.line("  Or let me do it: add --fix to your command. "
                     "\"whynotfound undo\" takes it back.\n")
        return
    printer.line(f"  I will {fixes.describe(machine, fix)}.")
    if not options.yes:
        try:
            if input("  OK? [y/N] ").strip().lower() not in ("y", "yes"):
                printer.line("  Nothing was changed.")
                return
        except EOFError:
            printer.line("  Nothing was changed. Add --yes to skip this question.")
            return
    try:
        printer.line("  " + fixes.apply(machine, fix))
    except (fixes.CannotFix, OSError) as problem:
        printer.line(f"  Nothing was changed. {problem}")


def _exit_code(answers):
    states = {answer.status for answer in answers}
    return 1 if LOST in states else 2 if MISSING in states else 0


def _parser():
    parser = argparse.ArgumentParser(
        prog="whynotfound", description=ABOUT, usage="whynotfound <name, file or error>",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("words", nargs="*", help=argparse.SUPPRESS)
    parser.add_argument("--fix", action="store_true", help="make the change for me (asks first)")
    parser.add_argument("--yes", action="store_true", help="don't ask before the change")
    parser.add_argument("--as", dest="kind", choices=["command", "python", "node"],
                        help="say what kind of thing it is")
    parser.add_argument("--python", help="check this Python instead, for example python3.12")
    parser.add_argument("--json", action="store_true", help="print the answer for other programs")
    parser.add_argument("--version", action="version", version="WhyNotFound " + __version__)
    parser.add_argument("--helper-command", help=argparse.SUPPRESS)
    parser.add_argument("--helper-after", help=argparse.SUPPRESS)
    return parser


def start():
    """The entry point of the one-file version (whynotfound.pyz)."""
    sys.exit(main())
