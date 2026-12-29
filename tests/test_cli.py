"""What people see when they type whynotfound."""

import json
import os
import subprocess
import sys

import pytest

from whynotfound import cli

posix_only = pytest.mark.skipif(os.name == "nt", reason="the pretend computer uses macOS paths")


@posix_only
def test_a_lost_command(computer, screen):
    computer.program(".local/bin", "black")
    code = cli.main(["black", "--as", "command"], computer.machine(), screen)
    text = screen.stream.getvalue()
    assert code == 1
    assert "isn't looking there" in text and "~/.local/bin/black" in text
    assert computer.home not in text  # the user name stays private


@posix_only
def test_fix_without_asking(computer, screen):
    computer.program(".local/bin", "black")
    cli.main(["black", "--as", "command", "--fix", "--yes"], computer.machine(), screen)
    assert os.path.exists(os.path.join(computer.home, ".bashrc"))
    cli.main(["undo"], computer.machine(), screen)
    assert not os.path.exists(os.path.join(computer.home, ".bashrc"))


@posix_only
def test_json(computer, screen):
    cli.main(["zsh: command not found: terraform", "--json"], computer.machine(), screen)
    answer = json.loads(screen.stream.getvalue())[0]
    assert (answer["name"], answer["code"]) == ("terraform", "not-installed")


@posix_only
def test_text_without_a_known_error(computer, screen):
    assert cli.main(["it is broken, please help"], computer.machine(), screen) == 2
    assert "don't see a missing command" in screen.stream.getvalue()


@posix_only
def test_the_helper_stays_quiet_when_it_knows_nothing(computer, screen):
    assert cli.main(["--helper-command", "blahblah"], computer.machine(), screen) == 1
    assert screen.stream.getvalue() == ""


@posix_only
def test_checkup_finds_hidden_programs(computer, screen):
    computer.program(".cargo/bin", "rg")
    assert cli.main(["checkup"], computer.machine(), screen) == 1
    assert "1 program from Rust (cargo) can't be found" in screen.stream.getvalue()


def test_run_explains_a_failure(tmp_path):
    script = tmp_path / "app.py"
    script.write_text("import surely_not_a_real_package\n")
    done = subprocess.run([sys.executable, "-m", "whynotfound", "run", sys.executable, str(script)],
                          capture_output=True, text=True, encoding="utf-8",
                          env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    assert done.returncode == 1
    assert "surely_not_a_real_package" in done.stdout and "Do this" in done.stdout


def test_a_working_command_is_left_alone():
    done = subprocess.run([sys.executable, "-m", "whynotfound", "run", sys.executable, "-c",
                           "print('fine')"], capture_output=True, text=True)
    assert (done.returncode, done.stdout.strip()) == (0, "fine")


def test_the_one_file_version(tmp_path):
    from whynotfound.helper import pack

    target = tmp_path / "whynotfound.pyz"
    pack(os.path.dirname(cli.__file__), str(target))
    done = subprocess.run([sys.executable, "-I", str(target), "--version"],
                          capture_output=True, text=True, cwd=str(tmp_path))
    assert done.stdout.startswith("WhyNotFound ")
