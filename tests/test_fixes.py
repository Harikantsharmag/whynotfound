"""Changes must be small, safe and possible to undo."""

import os

import pytest

from whynotfound import fixes, helper
from whynotfound.answer import Fix
from whynotfound.commands import explain_command

pytestmark = pytest.mark.skipif(os.name == "nt", reason="Windows has its own test")


def read(computer, name):
    with open(os.path.join(computer.home, name), encoding="utf-8", newline="") as file:
        return file.read()


@pytest.mark.parametrize("before", [
    "", "alias ll='ls -l'\n", "no newline at the end", "a\r\nb\r\n"])
def test_add_to_path_and_undo(computer, before):
    computer.program(".local/bin", "black")
    computer.file(".bashrc", before)
    machine = computer.machine()
    fixes.apply(machine, explain_command(machine, "black").fix)
    after = read(computer, ".bashrc")
    assert after.startswith(before) and 'export PATH="$PATH:$HOME/.local/bin"' in after
    assert explain_command(machine, "black").code == "old-terminal"
    fixes.undo(machine)
    assert read(computer, ".bashrc") == before


def test_undo_removes_a_file_it_created(computer):
    computer.program(".local/bin", "black")
    machine = computer.machine(shell="zsh")
    fixes.apply(machine, explain_command(machine, "black").fix)
    fixes.undo(machine)
    assert not os.path.exists(os.path.join(computer.home, ".zshrc"))
    assert fixes.undo(machine) is None


def test_undo_keeps_lines_added_later(computer):
    computer.program(".local/bin", "black")
    computer.file(".bashrc", "first\n")
    machine = computer.machine()
    fixes.apply(machine, explain_command(machine, "black").fix)
    computer.file(".bashrc", read(computer, ".bashrc") + "last\n")
    fixes.undo(machine)
    assert read(computer, ".bashrc") == "first\nlast\n"


def test_a_linked_settings_file_stays_a_link(computer):
    computer.program(".local/bin", "black")
    real = computer.file("dotfiles/bashrc", "x\n")
    os.symlink(real, os.path.join(computer.home, ".bashrc"))
    machine = computer.machine()
    fixes.apply(machine, explain_command(machine, "black").fix)
    assert os.path.islink(os.path.join(computer.home, ".bashrc"))


def test_make_runnable_and_undo(computer):
    file = computer.program("tools", "backup", mode=0o644, on_path=True)
    machine = computer.machine()
    fixes.apply(machine, explain_command(machine, "backup").fix)
    assert explain_command(machine, "backup").status == "works"
    fixes.undo(machine)
    assert not os.access(file, os.X_OK)


def test_a_folder_that_anyone_can_write_to_is_refused(computer):
    folder = computer.folder("open")
    os.chmod(folder, 0o777)
    with pytest.raises(fixes.CannotFix):
        fixes.apply(computer.machine(), Fix("add-to-path", folder))


def test_strange_folder_names_are_refused(computer):
    with pytest.raises(fixes.CannotFix):
        fixes.apply(computer.machine(), Fix("add-to-path", computer.folder("$(touch oops)")))


def test_helper_on_and_off(computer):
    computer.file(".bashrc", "mine\n")
    machine = computer.machine()
    helper.switch_on(machine)
    helper.switch_on(machine)  # twice must not add it twice
    assert read(computer, ".bashrc").count("whynotfound/helper") == 2  # one line, named twice
    helper.switch_off(machine)
    assert read(computer, ".bashrc") == "mine\n"


def test_a_failed_script_is_checked_but_never_run_again(computer):
    computer.python("main", on_path=True)
    computer.file("project/app.py", "open('ran', 'w')\nimport yaml\n")
    answers = helper.after_failure(computer.machine(), "python app.py --port 80")
    assert [a.name for a in answers] == ["yaml"]
    assert not os.path.exists(os.path.join(computer.project, "ran"))


def test_a_script_that_failed_for_another_reason_stays_quiet(computer):
    computer.python("main", on_path=True)
    computer.file("project/app.py", "import os\n1 / 0\n")
    assert helper.after_failure(computer.machine(), "python app.py") == []
