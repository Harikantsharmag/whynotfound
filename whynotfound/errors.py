"""Read an error message and work out what is missing.

>>> read_error("zsh: command not found: node")
('command', 'node')
>>> read_error("ModuleNotFoundError: No module named 'cv2'")
('python', 'cv2')

WhyNotFound, by Harikant Sharma.
"""

import re

# Each line: the kind of thing that is missing, and what the error looks like.
# The first pattern that fits wins, so the more exact ones come first.
PATTERNS = [
    # Python
    ("python", r"No module named ['\"]?([\w.]+)['\"]?"),
    ("python", r"Import ['\"]([\w.]+)['\"] could not be resolved"),  # VS Code
    # Node.js
    ("node", r"Cannot find (?:module|package) ['\"]([^'\"]+)['\"]"),
    ("node", r"Can't resolve ['\"]([^'\"]+)['\"]"),  # webpack
    ("node", r"Failed to resolve import ['\"]([^'\"]+)['\"]"),  # Vite
    ("node", r"Could not resolve ['\"]([^'\"]+)['\"]"),  # esbuild
    # Commands, on Windows
    ("command", r"['\"]?([^\s'\"]+)['\"]? is not recognized as (?:an internal|the name|a name)"),
    ("command", r"The term ['\"]([^'\"]+)['\"] is not recognized"),
    # Commands, on macOS and Linux
    ("command", r"command not found: ([^\s'\"]+)"),  # zsh
    ("command", r"[Uu]nknown command:? ['\"]?([^\s'\"]+)"),  # fish
    ("command", r"env: ['\"‘]?([^\s'\"’:]+)['\"’]?: No such file"),  # a script's first line
    ("command", r"spawn (\S+) ENOENT"),  # Node starting another program
    ("command", r"exec: \"([^\"]+)\": executable file not found"),  # Docker and Go
    ("command", r"Command ['\"]([^'\"]+)['\"] not found"),  # Ubuntu's helper
    ("command", r"([^\s:]+): command not found"),  # bash
    ("command", r"sh: (?:\d+: )?([^\s:]+): not found"),  # sh, often inside Docker
]


def read_error(text):
    """Return (kind, name) for the last not-found error in the text, or None."""
    best = None
    for line in text.splitlines():
        for kind, pattern in PATTERNS:
            found = re.search(pattern, line)
            if found:
                best = (kind, found.group(1))
                break
    return best
