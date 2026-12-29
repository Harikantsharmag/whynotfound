"""The helper: explains a missing thing the moment it happens, by itself.

Switch it on once with "whynotfound helper on". After that, your shell calls
WhyNotFound in two cases:

1. You type a command that doesn't exist.
2. A Python or Node script stops with an error. The helper then reads the file's
   imports (it never runs your script again) and speaks up only if one is missing.

WhyNotFound, by Harikant Sharma.
"""

import os
import re
import shlex
import shutil
import sys
import tempfile
import zipapp

from whynotfound import fixes, nodes, pythons, shells

SNIPPETS = {
    "zsh": r"""
whynotfound() { WHYNOTFOUND_SHELL=zsh {RUN} "$@"; }
_whynotfound() { whynotfound "$@" >&2; }
if (( $+functions[command_not_found_handler] && ! $+functions[_whynotfound_other] )); then
  functions[_whynotfound_other]=$functions[command_not_found_handler]
fi
command_not_found_handler() {
  _whynotfound --helper-command "$1" && return 127
  if (( $+functions[_whynotfound_other] )); then _whynotfound_other "$@"; return; fi
  print -u2 "zsh: command not found: $1"; return 127
}
_whynotfound_before() { _whynotfound_line=$1; }
_whynotfound_after() {
  local result=$?
  if (( result != 0 && result != 127 && result < 129 )) &&
     [[ $_whynotfound_line == (python|node|py\ )* ]]; then
    _whynotfound --helper-after "$_whynotfound_line"
  fi
  _whynotfound_line=
}
autoload -Uz add-zsh-hook
add-zsh-hook preexec _whynotfound_before
add-zsh-hook precmd _whynotfound_after
""",
    "bash": r"""
whynotfound() { WHYNOTFOUND_SHELL=bash {RUN} "$@"; }
_whynotfound() { whynotfound "$@" >&2; }
if declare -F command_not_found_handle >/dev/null &&
   ! declare -F _whynotfound_other >/dev/null; then
  eval "$(declare -f command_not_found_handle |
          sed '1s/command_not_found_handle/_whynotfound_other/')"
fi
command_not_found_handle() {
  _whynotfound --helper-command "$1" && return 127
  if declare -F _whynotfound_other >/dev/null; then _whynotfound_other "$@"; return; fi
  echo "bash: $1: command not found" >&2; return 127
}
_whynotfound_after() {
  local result=$? line number
  read -r number line <<<"$(HISTTIMEFORMAT= history 1)"
  if [[ $number != "$_whynotfound_number" ]]; then
    # Macs come with bash 3, which has no command_not_found_handle. Look at the line instead.
    if (( result == 127 && BASH_VERSINFO[0] < 4 )) && [[ -n $_whynotfound_number ]] &&
       ! type "${line%%[[:space:]]*}" >/dev/null 2>&1; then
      _whynotfound --helper-command "${line%%[[:space:]]*}"
    fi
    if (( result != 0 && result != 127 && result < 129 )) &&
       [[ -n $_whynotfound_number && $line =~ ^(python|node|py\ ) ]]; then
      _whynotfound --helper-after "$line"
    fi
    _whynotfound_number=$number
  fi
  return $result
}
[[ $PROMPT_COMMAND == *_whynotfound_after* ]] ||
  PROMPT_COMMAND="_whynotfound_after${PROMPT_COMMAND:+;$PROMPT_COMMAND}"
""",
    "fish": r"""
function whynotfound; WHYNOTFOUND_SHELL=fish {RUN} $argv; end
function _whynotfound; whynotfound $argv >&2; end
function fish_command_not_found
  _whynotfound --helper-command $argv[1]; or echo "fish: Unknown command: $argv[1]" >&2
end
function _whynotfound_after --on-event fish_postexec
  set -l result $status
  if test $result -ne 0 -a $result -ne 127 -a $result -lt 129
     and string match -qr '^(python|node|py )' -- $argv[1]
    _whynotfound --helper-after $argv[1]
  end
end
""",
    "powershell": r"""
function whynotfound {
  $env:WHYNOTFOUND_SHELL = 'powershell'
  & {RUN} @args
  $env:WHYNOTFOUND_SHELL = $null
}
$ExecutionContext.InvokeCommand.CommandNotFoundAction = {
  param($Name, $Event)
  if ($Name -like 'get-*' -or $Name -match '[\\/]') { return }
  whynotfound --helper-command $Name | Out-Host
}
""",
}


def snippet(shell, python, program):
    """The code that goes into a shell's settings. -I keeps files in your folder out of it."""
    if shell == "powershell":
        run = "'{}' -I '{}'".format(python.replace("'", "''"), program.replace("'", "''"))
    else:
        run = f"{shlex.quote(python)} -I {shlex.quote(program)}"
    return SNIPPETS[shell].strip().replace("{RUN}", run)


def switch_on(machine):
    """Save a private copy of WhyNotFound and connect it to the shell."""
    if is_on(machine):
        return "The helper is already on."
    folder = os.path.join(machine.home, ".whynotfound")
    os.makedirs(folder, exist_ok=True)
    program = os.path.join(folder, "whynotfound.pyz")
    _pack(program)
    # In a virtual environment, use the main Python, which stays when the project is deleted.
    python = getattr(sys, "_base_executable", None) or sys.executable
    code = os.path.join(folder, "helper." + {"powershell": "ps1"}.get(machine.shell, machine.shell))
    with open(code, "w", encoding="utf-8") as file:
        file.write(snippet(machine.shell, python, program) + "\n")
    fixes.add_to_settings(machine, _settings(machine), _load_line(machine, code))
    return "The helper is on. Open a new terminal to start using it."


def switch_off(machine):
    """Take the helper's line out of the shell's settings."""
    if not is_on(machine):
        return "The helper is already off."
    file = os.path.realpath(_settings(machine))
    with open(file, encoding="utf-8", newline="") as opened:
        text = opened.read()
    text = re.sub(rf"(?m)^{re.escape(shells.MARK)}\n[^\n]*\.whynotfound[/\\]helper\.[^\n]*\n",
                  "", text)
    with open(file, "w", encoding="utf-8", newline="") as opened:
        opened.write(text)
    return "The helper is off. Terminals that are open now keep it until you close them."


def is_on(machine):
    try:
        with open(_settings(machine), encoding="utf-8", errors="replace") as file:
            return ".whynotfound/helper." in file.read().replace("\\", "/")
    except OSError:
        return False


def after_failure(machine, line):
    """A script just failed. Return Answers for the imports that explain it, or nothing."""
    try:
        words = shlex.split(line, posix=not machine.windows)
    except ValueError:
        return []
    program = os.path.basename(words[0]) if words else ""
    script = next((w for w in words[1:] if re.search(r"\.(py|js|mjs|cjs)$", w)), None)
    if script and program.startswith("py") and script.endswith(".py"):
        return pythons.missing_from(machine, script, words[0])
    if script and program.startswith("node"):
        return nodes.missing_from(machine, script)
    if len(words) > 2 and words[1] == "-m" and program.startswith("py"):
        answer = pythons.explain_module(machine, words[2], words[0])
        return [answer] if answer.status != "works" else []
    return []


def _settings(machine):
    if machine.shell == "powershell":
        worked, file = machine.run(["pwsh" if _has_pwsh(machine) else "powershell",
                                    "-NoProfile", "-Command", "$PROFILE"], timeout=30)
        if worked and file:
            return file
        return os.path.join(machine.home, "Documents", "PowerShell",
                            "Microsoft.PowerShell_profile.ps1")
    return shells.config_file(machine)


def _has_pwsh(machine):
    # PowerShell 7 puts its own folder in PSModulePath. The old one that ships with Windows doesn't.
    modules = machine.env.get("PSModulePath") or machine.env.get("PSMODULEPATH") or ""
    return bool(re.search(r"[\\/]powershell[\\/]7", modules, re.IGNORECASE)) or not machine.windows


def _load_line(machine, code):
    if machine.shell == "powershell":
        return ". '{}'".format(code.replace("'", "''"))
    short = "$HOME" + code[len(machine.home):]
    if machine.shell == "fish":
        return f'test -f "{short}"; and source "{short}"'
    return f'[ -f "{short}" ] && . "{short}"'


def _pack(target):
    """Put the whole program in one file."""
    source = os.path.dirname(os.path.abspath(__file__))
    if not os.path.isdir(source):  # already running from the one-file version
        archive = source.partition(".pyz")[0] + ".pyz"
        if os.path.abspath(archive) != os.path.abspath(target):
            shutil.copyfile(archive, target)
        return
    pack(source, target)


def pack(package, target):
    with tempfile.TemporaryDirectory() as folder:
        shutil.copytree(package, os.path.join(folder, "whynotfound"),
                        ignore=shutil.ignore_patterns("__pycache__"))
        zipapp.create_archive(folder, target, main="whynotfound.cli:start", compressed=True)
