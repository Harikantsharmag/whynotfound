"""Print answers in the terminal.

WhyNotFound, by Harikant Sharma.
"""

import os
import sys
import textwrap

from whynotfound.answer import LOST, WORKS

COLOURS = {"red": "31;1", "green": "32;1", "yellow": "33;1", "blue": "36;1",
           "dim": "2", "bold": "1"}


class Printer:
    def __init__(self, stream=None, colour=None):
        self.stream = stream or sys.stdout
        if colour is None:
            colour = self.stream.isatty() and "NO_COLOR" not in os.environ
        self.colour = colour
        encoding = (getattr(self.stream, "encoding", None) or "ascii").lower()
        fancy = "utf" in encoding
        self.signs = {"works": "✓", "lost": "✗", "missing": "?"} if fancy else {
            "works": "OK", "lost": "X", "missing": "?"}

    def paint(self, text, colour):
        return f"\033[{COLOURS[colour]}m{text}\033[0m" if self.colour else text

    def line(self, text=""):
        encoding = getattr(self.stream, "encoding", None) or "ascii"
        text = text.encode(encoding, "replace").decode(encoding)
        self.stream.write(text + "\n")

    def wrapped(self, text, indent=4):
        for line in textwrap.wrap(text, 76 - indent, break_long_words=False,
                                  break_on_hyphens=False):
            self.line(" " * indent + line)

    def answer(self, answer):
        """Headline, reason, where it is, what to do, and how to avoid it next time."""
        colour = {WORKS: "green", LOST: "red"}.get(answer.status, "yellow")
        self.line()
        self.line("  {} {}  {}".format(
            self.paint(self.signs[answer.status], colour), self.paint(answer.name, "bold"),
            self.paint(answer.kind, "dim")))
        self.line()
        self.line("    " + self.paint(answer.headline, colour))
        self.wrapped(answer.why)
        if answer.places:
            self.line()
            width = max(len(place.label) for place in answer.places)
            for place in answer.places:
                label = self.paint(place.label.ljust(width), "dim")
                self.line(f"    {label}  {place.path}")
        if answer.step_note or answer.steps:
            self.line()
            ending = ":" if answer.steps else "."
            lead = "" if answer.status == WORKS else self.paint("Do this: ", "blue")
            self.line("    " + lead + answer.step_note + ending)
            for step in answer.steps:
                self.line("      " + self.paint(step, "bold"))
        if answer.prevent:
            self.line()
            self.wrapped("Next time: " + answer.prevent)
        self.line()

    def notes(self, notes):
        """The result of a checkup."""
        problems = [note for note in notes if not note.good]
        self.line()
        for note in notes:
            sign = self.paint(self.signs["works" if note.good else "lost"],
                              "green" if note.good else "red")
            self.line("  {} {}".format(sign, self.paint(note.title, "bold")))
            if note.detail:
                self.wrapped(note.detail)
            if note.step and not note.good:
                self.line("      " + self.paint(note.step, "blue"))
            self.line()
        if not problems:
            self.line("  Everything looks right.")
        else:
            self.line("  1 thing to fix." if len(problems) == 1 else
                      f"  {len(problems)} things to fix.")
        self.line()
