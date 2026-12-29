"""Makes the answers for the live demo on the website, using the real tool.

It sets up a pretend computer, gives WhyNotFound real error messages, and saves
what it says in web/answers.json. So the demo shows exactly what the tool prints.
"""

import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))

from whynotfound import cli, pythons  # noqa: E402
from whynotfound.machine import Machine  # noqa: E402

YES, NO, HIT = "yes", "no", "hit"

# The error, then what the X-ray shows: four bags (label, is it here?) and three checks.
DEMOS = [
    ("zsh: command not found: pytest",
     [("/usr/bin", NO), ("/usr/local/bin", NO), ("/opt/homebrew/bin", NO), ("~/.local/bin", HIT)],
     [("Folders on your PATH", "not there", NO), ("Folders where installers put things", "~/.local/bin", HIT),
      ("Your shell’s settings file", "no line for it", NO)]),
    ("ModuleNotFoundError: No module named 'requests'",
     [("Python 3.13", NO), ("Python 3.9", NO), (".venv", NO), ("Python 3.11", HIT)],
     [("The Python you use", "not there", NO), ("Every other Python here", "Python 3.11", HIT),
      ("Files with the same name", "none", YES)]),
    ("Error: Cannot find module 'express'",
     [("project", NO), ("folder above", NO), ("global", NO), ("package.json", HIT)],
     [("node_modules, here and above", "not there", NO), ("The list in package.json", "it’s on the list", HIT),
      ("Which installer you use", "npm", YES)]),
    ("ModuleNotFoundError: No module named 'cv2'",
     [("Python 3.13", NO), ("Python 3.11", NO), ("Python 3.9", NO), ("name list", HIT)],
     [("The Python you use", "not there", NO), ("Every other Python here", "not there", NO),
      ("Names that differ", "opencv-python", HIT)]),
    ("zsh: command not found: python",
     [("/usr/bin", NO), ("/usr/local/bin", NO), ("/opt/homebrew/bin", HIT), ("~/.local/bin", NO)],
     [("Folders on your PATH", "not there", NO), ("Other names for it", "python3", HIT)]),
    ("zsh: command not found: vite",
     [("/usr/bin", NO), ("/usr/local/bin", NO), ("/opt/homebrew/bin", NO), ("this project", HIT)],
     [("Folders on your PATH", "not there", NO), ("Inside this project", "node_modules", HIT)]),
    ("zsh: command not found: gti",
     [("/usr/bin", NO), ("/usr/local/bin", NO), ("/opt/homebrew/bin", NO), ("near misses", HIT)],
     [("Folders on your PATH", "not there", NO), ("Folders where installers put things", "not there", NO),
      ("Names that look alike", "git", HIT)]),
    ("ModuleNotFoundError: No module named 'distutils'",
     [("Python 3.13", NO), ("Python 3.11", NO), ("Python 3.9", NO), ("history", HIT)],
     [("The Python you use", "not there", NO), ("Modules that Python removed", "gone in 3.12", HIT)]),
    ("Module not found: Error: Can't resolve './src/header'",
     [("./src/header.js", NO), ("./src/header.jsx", NO), ("./src/header.ts", NO), ("Header.jsx", HIT)],
     [("The exact file", "not there", NO), ("The same name in capitals", "Header.jsx", HIT)]),
]


def program(folder, name):
    os.makedirs(folder, exist_ok=True)
    file = os.path.join(folder, name)
    with open(file, "w", encoding="utf-8") as opened:
        opened.write("#!/bin/sh\n")
    os.chmod(file, 0o755)


def pretend_computer(home):
    path = [os.path.join(home, "usual", name) for name in ("bin", "local", "brew")]
    for name in ("git", "ls", "cat"):
        program(path[0], name)
    for name in ("python3", "node", "npm"):
        program(path[2], name)
    program(os.path.join(home, ".local", "bin"), "pytest")
    project = os.path.join(home, "project")
    program(os.path.join(project, "node_modules", ".bin"), "vite")
    os.makedirs(os.path.join(project, "src"))
    open(os.path.join(project, "src", "Header.jsx"), "w").close()
    with open(os.path.join(project, "package.json"), "w", encoding="utf-8") as file:
        json.dump({"dependencies": {"express": "^5.0.0"}, "devDependencies": {"vite": "^7.0.0"}}, file)
    return Machine(env={"PATH": ":".join(path)}, home=home, cwd=project, system="mac",
                   shell="zsh", pretend=True)


def make():
    old = pythons.Python("/usr/local/bin/python3.11", "3.11.9", "/usr/local",
                         found={"requests": "/usr/local/lib/requests/__init__.py"})
    real = pythons.current_python, pythons.all_pythons
    pythons.all_pythons = lambda *_: [old]
    try:
        with tempfile.TemporaryDirectory() as folder:
            home = os.path.realpath(folder)
            machine = pretend_computer(home)
            main = pythons.Python(os.path.join(home, "usual", "brew", "python3"), "3.13.1",
                                  "/opt/homebrew")
            pythons.current_python = lambda *_, main=main: main
            demos = []
            for error, bags, checks in DEMOS:
                answer = cli.explain(machine, error)[0].as_dict()
                answer.pop("fix")
                text = json.dumps(answer).replace("~/usual/brew", "/opt/homebrew/bin")
                demos.append({"error": error, "bags": bags, "checks": checks,
                              "answer": json.loads(text)})
            return demos
    finally:
        pythons.current_python, pythons.all_pythons = real


def text():
    return json.dumps(make(), ensure_ascii=False, indent=1) + "\n"


if __name__ == "__main__":
    with open(os.path.join(HERE, "..", "answers.json"), "w", encoding="utf-8") as file:
        file.write(text())
