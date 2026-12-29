"""Real error messages from real tools must be understood."""

import pytest

from whynotfound.errors import read_error


@pytest.mark.parametrize("message, kind, name", [
    ("zsh: command not found: node", "command", "node"),
    ("bash: nvm: command not found", "command", "nvm"),
    ("-bash: aws: command not found", "command", "aws"),
    ("./deploy.sh: line 12: jq: command not found", "command", "jq"),
    ("/bin/sh: 1: gcc: not found", "command", "gcc"),
    ("sh: vite: command not found", "command", "vite"),
    ("fish: Unknown command: cargo", "command", "cargo"),
    ("/usr/bin/env: ‘python’: No such file or directory", "command", "python"),
    ("env: node: No such file or directory", "command", "node"),
    ("Error: spawn git ENOENT", "command", "git"),
    ('exec: "docker": executable file not found in $PATH', "command", "docker"),
    ("Command 'pip' not found, but can be installed with:", "command", "pip"),
    ("'npm' is not recognized as an internal or external command,", "command", "npm"),
    ("pip : The term 'pip' is not recognized as the name of a cmdlet, function,", "command", "pip"),
    ("The term 'code' is not recognized as a name of a cmdlet, function, script file",
     "command", "code"),
    ("ModuleNotFoundError: No module named 'cv2'", "python", "cv2"),
    ("ImportError: No module named requests", "python", "requests"),
    ("/usr/bin/python3: No module named pip", "python", "pip"),
    ("ModuleNotFoundError: No module named 'google.cloud'", "python", "google.cloud"),
    ('Import "numpy" could not be resolved', "python", "numpy"),
    ("Error: Cannot find module 'express'", "node", "express"),
    ("Error [ERR_MODULE_NOT_FOUND]: Cannot find package 'chalk' imported from /app/i.js",
     "node", "chalk"),
    ("Module not found: Error: Can't resolve './Header' in '/app/src'", "node", "./Header"),
    ('Failed to resolve import "axios" from "src/App.jsx".', "node", "axios"),
    ("error TS2307: Cannot find module '@/lib/db' or its corresponding type declarations.",
     "node", "@/lib/db"),
])
def test_known_messages(message, kind, name):
    assert read_error(message) == (kind, name)


def test_a_long_traceback():
    text = '''Traceback (most recent call last):
  File "/home/sam/app.py", line 1, in <module>
    import requests
ModuleNotFoundError: No module named 'requests'
'''
    assert read_error(text) == ("python", "requests")


@pytest.mark.parametrize("message", [
    "", "All tests passed", "HTTP 404: page not found", "KeyError: 'name'",
])
def test_other_text_is_left_alone(message):
    assert read_error(message) is None
