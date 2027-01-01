# WhyNotFound

**Fix “command not found”, “No module named” and “Cannot find module”.** WhyNotFound looks through your whole computer, finds where the program went, tells you in plain English why your terminal can't see it, and gives you the one command that fixes it.

By [Harikant Sharma](https://harikant.net/). Free, open source, no dependencies.

[**Try it in your browser**](https://harikantsharmag.github.io/whynotfound/) · [Use it](#use-it) · [What it finds](#what-it-finds) · [How it works](#how-it-works)

[![A white cabinet with eight folders. A pink cable leads to the folder with the pink box, and the screen says: it works](web/link-preview.png)](https://harikantsharmag.github.io/whynotfound/)

[![Tests](https://github.com/Harikantsharmag/whynotfound/actions/workflows/ci.yml/badge.svg)](https://github.com/Harikantsharmag/whynotfound/actions/workflows/ci.yml)

```console
$ pytest
zsh: command not found: pytest

$ whynotfound pytest

  ✗ pytest  command

    It is installed, but your terminal isn't looking there.
    Your terminal only looks in a list of folders called the PATH. pytest is
    in a folder that isn't on that list.

    found here (pip or pipx)  ~/.local/bin/pytest

    Do this: Add that folder to the list:
      echo 'export PATH="$PATH:$HOME/.local/bin"' >> ~/.zshrc
      source ~/.zshrc

    Next time: Nothing to remember. This fixes every program in that folder,
    now and later.

  Or let me do it: add --fix to your command. "whynotfound undo" takes it back.
```

## Why it exists

You install something. The installer says it worked. Then your computer says it isn't there.

It is one of the most common problems in programming. In December 2026, 150 Stack Overflow questions about it had been viewed about 101 million times, and GitHub had 63,888 issues from that year alone that say “command not found”. Each one has a long list of answers, because the same message has many different causes. You try them one by one and hope.

WhyNotFound checks the causes for you and tells you which one is yours.

## Use it

You need Python 3.8 or newer. There is nothing to install: it is one file.

**macOS and Linux**

```bash
curl -LO https://harikantsharmag.github.io/whynotfound/whynotfound.pyz
python3 whynotfound.pyz pytest
```

**Windows (PowerShell)**

```powershell
Invoke-WebRequest https://harikantsharmag.github.io/whynotfound/whynotfound.pyz -OutFile whynotfound.pyz
py whynotfound.pyz pytest
```

You can also install it with pip:

```bash
python3 -m pip install https://github.com/Harikantsharmag/whynotfound/archive/refs/heads/main.zip
```

If your terminal then says `whynotfound: command not found`, you have met the problem it solves. Type `python3 -m whynotfound whynotfound`.

### Give it anything

| You type | It does this |
|---|---|
| `whynotfound requests` | looks for a command, a Python package and a Node package |
| `whynotfound "ModuleNotFoundError: No module named 'cv2'"` | reads the error message |
| `whynotfound app.py` | checks every import in a file, without running it |
| `whynotfound run python3 app.py` | runs a command and explains it if it fails |
| `whynotfound checkup` | looks for hidden problems before they happen |
| `whynotfound pytest --fix` | makes the change for you, and asks first |
| `whynotfound undo` | takes back the last change |

### Switch the helper on once

```bash
python3 whynotfound.pyz helper on
```

From then on, your terminal explains the error the moment it happens. Nothing to look up and nothing to remember. It works in zsh, bash, fish and PowerShell. `whynotfound helper off` removes it.

## What it finds

**“command not found” and “is not recognized as an internal or external command”**

- the folder isn't on your PATH
- the setting is right, but this terminal opened before it was saved
- the setting is in a file your shell never reads (`.bashrc` when you use zsh)
- it is installed only inside this project (`node_modules/.bin` or `.venv`)
- you have several copies, and the first one wins
- the file isn't allowed to run
- a shortcut points to a program that was deleted
- it has another name here (`python3`, not `python`)
- it only starts with `python3 -m`
- Windows gave you a shortcut to the Microsoft Store
- a typing mistake
- the script has Windows line endings
- it really isn't installed

**“ModuleNotFoundError: No module named …”**

- pip put it in a different Python from the one you run
- the project's virtual environment isn't switched on
- pipx or uv installed it as a private app
- the install name is different (`cv2` is `opencv-python`)
- your own file has the same name as the package
- it is your own file, in another folder
- newer Pythons removed it (`distutils`, `imp`, `telnetlib`)
- your system ships it separately (`tkinter`)

**“Error: Cannot find module …” in Node.js**

- it is in `package.json`, but nobody ran `npm install`
- it was installed with `-g`, so the project can't load it
- you are one folder too high
- the capital letters don't match, so it breaks only on Linux
- the file ending is missing from an `import`

## Safe by design

- **It never installs packages.** A wrong guess could install a copycat package. It shows you the command, and you decide.
- **It never runs your script again.** It reads the imports in the file.
- **It never goes online.** No account and no tracking.
- **It changes two things only:** your PATH, and the “may run” mark on a file. It asks first, keeps a copy, and `whynotfound undo` takes the change back.
- **It adds folders to the end of the PATH,** so nothing that works today can be replaced. It refuses folders that anyone on the computer can write to.

## How it works

Every part does one job, and each file starts by saying what that job is.

| File | Job |
|---|---|
| [`errors.py`](whynotfound/errors.py) | reads an error message and works out what is missing |
| [`places.py`](whynotfound/places.py) | the folders where installers put programs |
| [`commands.py`](whynotfound/commands.py) | explains a missing command |
| [`pythons.py`](whynotfound/pythons.py) | asks every Python on the computer what it has |
| [`nodes.py`](whynotfound/nodes.py) | explains a missing Node module |
| [`shells.py`](whynotfound/shells.py) | knows which settings file each shell reads |
| [`fixes.py`](whynotfound/fixes.py) | makes a change, writes it down, and undoes it |
| [`helper.py`](whynotfound/helper.py) | connects to your shell |
| [`checkup.py`](whynotfound/checkup.py) | looks for problems before they happen |

Other programs can use it too: add `--json`. The exit code is 0 when it works, 1 when it was found in the wrong place, and 2 when it isn't on the computer.

### Run the tests

```bash
python3 -m pip install pytest
python3 -m pytest
```

The website is built by [`web/src/build.py`](web/src/build.py). Its 3D cabinet is in [`web/model`](web/model) and uses three.js (`cd web && npm install && npm run build`). The answers in its demo are printed by the real tool.

The tests build a pretend computer in a temporary folder, with real Python environments, and run on Linux, macOS and Windows.

### Add a cause

Did it get something wrong, or miss a reason? [Open an issue](https://github.com/Harikantsharmag/whynotfound/issues/new) with the error message and what the real reason was. That is the most useful thing you can send. New install folders go in `places.py`, and new error messages go in `errors.py`.

Longer guides, with a check and a fix for every reason: [command not found](https://harikantsharmag.github.io/whynotfound/command-not-found/), [No module named](https://harikantsharmag.github.io/whynotfound/no-module-named/), [Cannot find module](https://harikantsharmag.github.io/whynotfound/cannot-find-module/).

## What it can't do

- It only sees this computer. If the error is inside a Docker container or on a server, run it there.
- It can't see shell aliases and functions.
- For Python and Node errors, the helper watches scripts you start with `python` or `node` in zsh, bash and fish. In PowerShell it explains missing commands only.

## Who made it

**Harikant Sharma** created WhyNotFound to end a problem that developers still have. He studies Information Systems Engineering at Humber Polytechnic in Toronto.

[Portfolio](https://harikant.net/) · [LinkedIn](https://www.linkedin.com/in/harikant-sharma-a05b2a240/) · [GitHub](https://github.com/Harikantsharmag)

[MIT License](LICENSE)
