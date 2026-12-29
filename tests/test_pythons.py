"""Real Python environments, each with its own packages."""

import os

import pytest

from whynotfound import pythons
from whynotfound.pythons import explain_module, imports_in, missing_from

pytestmark = pytest.mark.skipif(os.name == "nt", reason="the pretend computer uses macOS paths")


def test_it_works(computer):
    computer.python("main", ["requests"], on_path=True)
    assert explain_module(computer.machine(), "requests").code == "works"


def test_it_is_in_another_python(computer):
    computer.python("main", on_path=True)
    computer.python("other", ["requests"], on_path=True)
    answer = explain_module(computer.machine(), "requests")
    assert (answer.status, answer.code) == ("lost", "other-python")
    assert answer.steps[-1] == "python3 -m pip install requests"
    assert "~/other/bin/python" in answer.places[1].path


def test_the_project_environment_is_switched_off(computer):
    computer.python("main", on_path=True)
    computer.python("project/.venv", ["flask"])
    answer = explain_module(computer.machine(), "flask")
    assert answer.code == "venv-is-off"
    assert answer.steps == ["source ~/project/.venv/bin/activate"]


def test_pipx_apps_can_not_be_imported(computer):
    computer.python("main", on_path=True)
    computer.python(".local/share/pipx/venvs/black", ["black"])
    assert explain_module(computer.machine(), "black").code == "app-only"


def test_the_install_name_is_different(computer):
    computer.python("main", on_path=True)
    answer = explain_module(computer.machine(), "cv2")
    assert answer.code == "different-name"
    assert answer.steps[-1].endswith("pip install opencv-python")


def test_your_file_hides_the_package(computer):
    computer.python("main", ["requests"], on_path=True)
    computer.file("project/requests.py")
    assert explain_module(computer.machine(), "requests").code == "hidden-by-your-file"


def test_your_own_file_is_in_another_folder(computer):
    computer.python("main", on_path=True)
    computer.file("project/src/helpers.py")
    answer = explain_module(computer.machine(), "helpers")
    assert answer.code == "your-own-file"
    assert answer.steps == ["from src import helpers"]


def test_python_removed_it(computer, monkeypatch):
    new = pythons.Python("/usr/bin/python3", "3.13.1", "/usr")
    monkeypatch.setattr(pythons, "current_python", lambda *_: new)
    answer = explain_module(computer.machine(), "telnetlib")
    assert answer.code == "removed-from-python"


def test_a_protected_python_gets_an_environment(computer):
    system = pythons.Python("/usr/bin/python3", "3.12.3", "/usr", managed=True)
    steps = pythons.install_steps(computer.machine(), system, "requests")
    assert steps[0].endswith("-m venv .venv")
    assert steps[-1] == "python -m pip install requests"


def test_no_python_at_all(computer):
    answer = explain_module(computer.machine(), "requests")
    assert answer.name == "python3"
    assert "first you need Python" in answer.why


def test_files_in_your_folder_are_never_started(computer):
    """A project may hold a file called json.py. Looking around must not run it."""
    computer.python("main", on_path=True)
    computer.file("project/json.py", "open('i-was-run', 'w')")
    computer.file("json.py", "open('i-was-run', 'w')")
    explain_module(computer.machine(), "requests")
    assert not os.path.exists(os.path.join(computer.home, "i-was-run"))
    assert not os.path.exists(os.path.join(computer.project, "i-was-run"))


def test_reading_the_imports_of_a_file(computer):
    file = computer.file("project/app.py", (
        "import os, requests.adapters\nfrom flask import Flask\nfrom . import mine\n"
        "try:\n    import ujson\nexcept ImportError:\n    ujson = None\n"
        "def later():\n    import yaml\n"))
    assert imports_in(file) == ["os", "requests", "flask", "yaml"]


def test_only_the_missing_imports_are_reported(computer):
    computer.python("main", ["flask"], on_path=True)
    computer.file("project/mine.py")
    computer.file("project/app.py", "import os\nimport mine\nimport flask\nimport yaml\n")
    assert [a.name for a in missing_from(computer.machine(), "app.py")] == ["yaml"]


def test_pip_and_python_do_not_match(computer):
    computer.program("tools", "pip", "#!/bin/sh\necho 'pip 24.0 from /x/pip (python 3.4)'\n",
                     on_path=True)
    computer.python("main", on_path=True)
    _pip, version, _ = pythons.pip_goes_elsewhere(computer.machine())
    assert version == "3.4"
