"""What WhyNotFound found out, in one shape that every part of the tool shares.

WhyNotFound, by Harikant Sharma.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

WORKS = "works"  # it is there and the terminal can use it
LOST = "lost"  # it is on the computer, but the terminal can't see it
MISSING = "missing"  # it isn't on the computer at all


@dataclass
class Place:
    """One spot where the thing was found."""

    label: str
    path: str


@dataclass
class Fix:
    """A change WhyNotFound can make by itself, and undo later."""

    action: str  # "add-to-path" or "make-runnable"
    target: str  # the folder or the file


@dataclass
class Answer:
    """The full explanation for one missing thing."""

    name: str
    kind: str  # "command", "Python package", "Node package" or "file"
    status: str  # WORKS, LOST or MISSING
    code: str  # a short fixed name for the cause, such as "not-on-path"
    headline: str
    why: str
    steps: list[str] = field(default_factory=list)  # commands to type, in order
    step_note: str = ""  # what the steps do, in a few words
    places: list[Place] = field(default_factory=list)
    prevent: str = ""  # how to stop it happening again
    fix: Fix | None = None

    def as_dict(self):
        return asdict(self)
