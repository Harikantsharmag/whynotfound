"""Every reason a command can go missing, on a pretend computer."""

import os

import pytest

from whynotfound.commands import explain_command
from whynotfound.shells import settings_that_mention

pytestmark = pytest.mark.skipif(os.name == "nt", reason="these are the macOS and Linux causes")


def test_it_works(computer):
    computer.program("tools", "jq", on_path=True)
    answer = explain_command(computer.machine(), "jq")
    assert (answer.status, answer.code) == ("works", "works")


def test_two_copies_only_the_first_is_used(computer):
    first = computer.program("a", "node", on_path=True)
    computer.program("b", "node", "#!/bin/sh\necho other\n", on_path=True)
    answer = explain_command(computer.machine(), "node")
    assert answer.code == "several-copies"
    assert answer.places[0].path == first.replace(computer.home, "~")
    assert answer.places[1].label == "never reached"


def test_installed_in_a_folder_that_is_not_on_the_path(computer):
    computer.program(".local/bin", "black")
    answer = explain_command(computer.machine(), "black")
    assert (answer.status, answer.code) == ("lost", "not-on-path")
    assert answer.fix.target == os.path.join(computer.home, ".local/bin")
    assert "echo 'export PATH=\"$PATH:$HOME/.local/bin\"' >> ~/.bashrc" in answer.steps


def test_npm_was_told_to_use_its_own_folder(computer):
    computer.file(".npmrc", "prefix=${HOME}/my-npm\n")
    computer.program("my-npm/bin", "eslint")
    assert explain_command(computer.machine(), "eslint").code == "not-on-path"


def test_the_newest_version_comes_first(computer):
    computer.program(".nvm/versions/node/v9.1.0/bin", "node")
    computer.program(".nvm/versions/node/v22.4.1/bin", "node")
    assert "v22.4.1" in explain_command(computer.machine(), "node").fix.target


@pytest.mark.parametrize("line", [
    'export PATH="$HOME/.local/bin:$PATH"',
    "export PATH=$PATH:~/.local/bin",
    "PATH=${HOME}/.local/bin/:$PATH",
])
def test_the_setting_is_right_but_the_terminal_is_old(computer, line):
    computer.program(".local/bin", "black")
    computer.file(".zshrc", line + "\n")
    answer = explain_command(computer.machine(shell="zsh"), "black")
    assert answer.code == "old-terminal"
    assert answer.fix is None


def test_the_setting_is_in_a_file_the_shell_never_reads(computer):
    computer.program(".local/bin", "black")
    computer.file(".bashrc", 'export PATH="$HOME/.local/bin:$PATH"\n')
    answer = explain_command(computer.machine(shell="zsh"), "black")
    assert answer.code == "wrong-settings-file"
    assert "~/.bashrc" in answer.why and "~/.zshrc" in answer.steps[0]


def test_a_commented_out_line_does_not_count(computer):
    computer.file(".bashrc", '# export PATH="$HOME/.local/bin:$PATH"\n')
    assert not settings_that_mention(computer.machine(), os.path.join(computer.home, ".local/bin"))


def test_a_file_without_permission_to_run(computer):
    computer.program("tools", "backup", mode=0o644, on_path=True)
    answer = explain_command(computer.machine(), "backup")
    assert answer.code == "not-runnable"
    assert answer.fix.action == "make-runnable"


def test_a_shortcut_to_nothing(computer):
    folder = computer.folder("tools", on_path=True)
    os.symlink(os.path.join(computer.home, "old/node"), os.path.join(folder, "node"))
    answer = explain_command(computer.machine(), "node")
    assert answer.code == "broken-link"
    assert answer.places[1].path == "~/old/node"


def test_a_program_inside_the_node_project(computer):
    computer.program("project/node_modules/.bin", "vite")
    answer = explain_command(computer.machine(), "vite")
    assert answer.code == "in-project"
    assert answer.steps == ["npx vite"]


def test_a_program_inside_the_python_environment(computer):
    computer.file("project/.venv/pyvenv.cfg")
    computer.program("project/.venv/bin", "flask")
    answer = explain_command(computer.machine(), "flask")
    assert answer.steps == ["source ~/project/.venv/bin/activate"]


def test_python_is_called_python3(computer):
    computer.program("bin2", "python3", on_path=True)
    answer = explain_command(computer.machine(), "python")
    assert answer.code == "other-name"
    assert "python3" in answer.headline


@pytest.mark.parametrize("typed, meant", [("gti", "git"), ("dokcer", "docker"), ("nodee", "node")])
def test_typing_mistakes(computer, typed, meant):
    for name in ("git", "docker", "node", "ls"):
        computer.program("tools", name, on_path=True)
    answer = explain_command(computer.machine(), typed)
    assert answer.code == "typing-mistake"
    assert answer.steps == [meant]


def test_really_not_installed(computer):
    answer = explain_command(computer.machine(), "terraform")
    assert (answer.status, answer.code) == ("missing", "not-installed")
    assert "hashicorp.com" in answer.step_note


def test_a_script_with_windows_line_endings(computer):
    computer.program("project", "run.sh", "#!/bin/bash\r\necho hi\r\n")
    assert explain_command(computer.machine(), "./run.sh").code == "windows-line-endings"


def test_a_script_whose_interpreter_is_missing(computer):
    computer.program("project", "tool", "#!/usr/bin/env python\n")
    computer.program("bin2", "python3", on_path=True)
    answer = explain_command(computer.machine(), "./tool")
    assert answer.name == "python"
    assert answer.why.startswith("The script needs python to run.")


def test_fish_gets_fish_commands(computer):
    computer.program(".cargo/bin", "rg")
    answer = explain_command(computer.machine(shell="fish"), "rg")
    assert "fish_add_path" in answer.steps[0] and "config.fish" in answer.steps[0]
