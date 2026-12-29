"""The folders where installers put programs.

A program can be installed perfectly and still be "not found", because it landed
in one of these folders and the folder isn't on the PATH.

WhyNotFound, by Harikant Sharma.
"""

import glob
import os

# (who puts programs there, folder). ~ is your home folder, * matches any name.
MAC_AND_LINUX = [
    ("pip or pipx", "~/.local/bin"),
    ("pip on macOS", "~/Library/Python/*/bin"),
    ("Python from python.org", "/Library/Frameworks/Python.framework/Versions/*/bin"),
    ("Homebrew", "/opt/homebrew/bin"),
    ("Homebrew", "/opt/homebrew/sbin"),
    ("Homebrew on Linux", "/home/linuxbrew/.linuxbrew/bin"),
    ("Homebrew, kept separate", "/opt/homebrew/opt/*/bin"),
    ("programs you installed by hand", "/usr/local/bin"),
    ("system tools", "/usr/sbin"),
    ("system tools", "/sbin"),
    ("snap", "/snap/bin"),
    ("npm", "~/.npm-global/bin"),
    ("npm", "~/.npm-packages/bin"),
    ("nvm (Node.js versions)", "~/.nvm/versions/node/*/bin"),
    ("fnm (Node.js versions)", "~/.local/share/fnm/node-versions/*/installation/bin"),
    ("Volta", "~/.volta/bin"),
    ("Yarn", "~/.yarn/bin"),
    ("pnpm", "~/.local/share/pnpm"),
    ("pnpm", "~/Library/pnpm"),
    ("Bun", "~/.bun/bin"),
    ("Deno", "~/.deno/bin"),
    ("Rust (cargo)", "~/.cargo/bin"),
    ("Go", "/usr/local/go/bin"),
    ("Go tools", "~/go/bin"),
    ("pyenv", "~/.pyenv/bin"),
    ("pyenv", "~/.pyenv/shims"),
    ("asdf", "~/.asdf/shims"),
    ("mise", "~/.local/share/mise/shims"),
    ("conda", "~/miniconda3/bin"),
    ("conda", "~/anaconda3/bin"),
    ("conda", "~/miniforge3/bin"),
    ("Ruby gems", "~/.gem/ruby/*/bin"),
    ("Ruby gems", "~/.local/share/gem/ruby/*/bin"),
    ("rbenv", "~/.rbenv/shims"),
    ("Composer (PHP)", "~/.composer/vendor/bin"),
    ("Composer (PHP)", "~/.config/composer/vendor/bin"),
    (".NET tools", "~/.dotnet/tools"),
    ("Visual Studio Code", "/Applications/Visual Studio Code.app/Contents/Resources/app/bin"),
    ("Docker Desktop", "/Applications/Docker.app/Contents/Resources/bin"),
    ("your own programs", "~/bin"),
]

WINDOWS = [
    ("Python", r"{LOCALAPPDATA}\Programs\Python\Python*"),
    ("pip", r"{LOCALAPPDATA}\Programs\Python\Python*\Scripts"),
    ("pip", r"{APPDATA}\Python\Python*\Scripts"),
    ("pip (Python from the Microsoft Store)",
     (r"{LOCALAPPDATA}\Packages\PythonSoftwareFoundation.Python.*\LocalCache\local-packages"
     r"\Python*\Scripts")),
    ("Python", r"C:\Python*"),
    ("pip", r"C:\Python*\Scripts"),
    ("pipx or uv", r"{USERPROFILE}\.local\bin"),
    ("npm", r"{APPDATA}\npm"),
    ("Node.js", r"{ProgramFiles}\nodejs"),
    ("Git", r"{ProgramFiles}\Git\cmd"),
    ("GitHub CLI", r"{ProgramFiles}\GitHub CLI"),
    ("Docker Desktop", r"{ProgramFiles}\Docker\Docker\resources\bin"),
    ("Visual Studio Code", r"{LOCALAPPDATA}\Programs\Microsoft VS Code\bin"),
    ("Go", r"{ProgramFiles}\Go\bin"),
    ("Go tools", r"{USERPROFILE}\go\bin"),
    ("Rust (cargo)", r"{USERPROFILE}\.cargo\bin"),
    ("Java", r"{ProgramFiles}\Java\*\bin"),
    ("Java", r"{ProgramFiles}\Eclipse Adoptium\*\bin"),
    ("Bun", r"{USERPROFILE}\.bun\bin"),
    ("Deno", r"{USERPROFILE}\.deno\bin"),
    ("Yarn", r"{LOCALAPPDATA}\Yarn\bin"),
    ("pnpm", r"{LOCALAPPDATA}\pnpm"),
    ("Scoop", r"{USERPROFILE}\scoop\shims"),
    ("Chocolatey", r"{ProgramData}\chocolatey\bin"),
    ("winget", r"{LOCALAPPDATA}\Microsoft\WinGet\Links"),
    (".NET tools", r"{USERPROFILE}\.dotnet\tools"),
    ("conda", r"{USERPROFILE}\miniconda3\Scripts"),
    ("conda", r"{USERPROFILE}\anaconda3\Scripts"),
]


def usual_folders(machine):
    """Return [(who, folder)] for the install folders that exist on this computer."""
    found = []
    for who, pattern in WINDOWS if machine.windows else MAC_AND_LINUX:
        pattern = _fill_in(pattern, machine)
        if pattern and not (machine.pretend and not pattern.startswith(glob.escape(machine.home))):
            # Newest version first, so Python 3.13 comes before Python 3.9.
            folders = sorted(glob.glob(pattern), key=_version_order, reverse=True)
            found += [(who, folder) for folder in folders if os.path.isdir(folder)]
    # npm can be told to use any folder, so read its own settings file too.
    prefix = _npm_prefix(machine)
    if prefix:
        folder = prefix if machine.windows else os.path.join(prefix, "bin")
        if os.path.isdir(folder) and folder not in [f for _, f in found]:
            found.append(("npm", folder))
    return found


def project_folders(machine):
    """Folders inside your project that hold programs: Node's .bin and Python's venv."""
    inside = "Scripts" if machine.windows else "bin"
    found = []
    for folder in parents(machine.cwd, machine.home):
        found.append(("this project's Node packages", os.path.join(folder, "node_modules", ".bin")))
        for venv in (".venv", "venv", "env"):
            if os.path.isfile(os.path.join(folder, venv, "pyvenv.cfg")):
                found.append(("this project's Python environment",
                              os.path.join(folder, venv, inside)))
    return [(who, folder) for who, folder in found if os.path.isdir(folder)]


def parents(folder, stop):
    """The folder itself, then each folder above it. Goes no higher than `stop`."""
    result = [folder]
    while folder != stop and os.path.dirname(folder) != folder:
        folder = os.path.dirname(folder)
        result.append(folder)
    return result


def _fill_in(pattern, machine):
    if not machine.windows:
        return pattern.replace("~", glob.escape(machine.home), 1)
    for name in ("LOCALAPPDATA", "APPDATA", "USERPROFILE", "ProgramFiles", "ProgramData"):
        if f"{{{name}}}" in pattern:
            value = machine.env.get(name) or machine.env.get(name.upper())
            if not value:
                return None
            pattern = pattern.replace(f"{{{name}}}", glob.escape(value))
    return pattern


def _version_order(path):
    """Turn .../v22.4.1/bin into numbers, so that 22 sorts after 9."""
    numbers, current = [], ""
    for letter in path + " ":
        if letter.isdigit():
            current += letter
        elif current:
            numbers.append(int(current))
            current = ""
    return numbers


def _npm_prefix(machine):
    try:
        with open(os.path.join(machine.home, ".npmrc"), encoding="utf-8") as file:
            for line in file:
                name, _, value = line.partition("=")
                if name.strip() == "prefix" and value.strip():
                    value = value.strip().strip("\"'")
                    return value.replace("${HOME}", machine.home).replace("~", machine.home, 1)
    except (OSError, UnicodeDecodeError):
        pass
    return None
