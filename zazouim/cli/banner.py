"""Large, terminal-width-aware startup identity for ZAZOUIM."""
from __future__ import annotations

import shutil
import time

from rich.console import Console
from rich.text import Text

EMERALD = "bold #54df95"
SILVER = "#e4eae6"
MUTED = "grey70"

# A deliberately compact five-line display alphabet. It keeps the ZAZOUIM title
# large without depending on a platform-specific Figlet font.
_GLYPHS: dict[str, tuple[str, str, str, str, str]] = {
    "A": (" ### ", "#   #", "#####", "#   #", "#   #"),
    "I": ("###", " # ", " # ", " # ", "###"),
    "M": ("#   #", "## ##", "# # #", "#   #", "#   #"),
    "O": (" ### ", "#   #", "#   #", "#   #", " ### "),
    "U": ("#   #", "#   #", "#   #", "#   #", " ### "),
    "Z": ("#####", "   # ", "  #  ", " #   ", "#####"),
    " ": ("  ", "  ", "  ", "  ", "  "),
}

# Unicode is expressed as escapes so this source file remains safe in legacy
# Windows code pages. The fallback is used when stdout cannot encode UTF-8.
MOON_UNICODE = """        \u2584\u2588\u2588\u2588\u2588\u2588\u2584
      \u2584\u2588\u2588\u2588\u2588\u2580
     \u2588\u2588\u2588\u2588\u2580
    \u2588\u2588\u2588\u2588
    \u2588\u2588\u2588\u2588
     \u2588\u2588\u2588\u2588\u2584
      \u2580\u2588\u2588\u2588\u2588\u2584
        \u2580\u2588\u2588\u2588\u2588\u2588\u2580"""
MOON_ASCII = """        .-'''-.
      .'       `.
     /   .--.    \\
    ;   /    \\    ;
    |  ;      ;   |
    ;   \\    /    ;
     \\   `--'   /
      `.      .'
        `-..-'"""


def render(text: str, spacing: int = 2) -> str:
    """Render ASCII block text in five rows; unknown characters become spaces."""
    rows = ["" for _ in range(5)]
    gap = " " * spacing
    for character in text.upper():
        glyph = _GLYPHS.get(character, _GLYPHS[" "])
        width = max(len(part) for part in glyph)
        for index, part in enumerate(glyph):
            rows[index] += part.ljust(width) + gap
    return "\n".join(row.rstrip() for row in rows)


def _center(line: str, width: int, shift: int = 0) -> str:
    """Center a line with a small intentional right-side visual offset."""
    return " " * max(0, (width - len(line)) // 2 + shift) + line


def _moon(console: Console) -> str:
    encoding = (getattr(console, "encoding", None) or "utf-8").casefold()
    return MOON_UNICODE if "utf" in encoding else MOON_ASCII


def show(console: Console, animate: bool = True) -> None:
    """Print the centered banner, revealing its five title rows when interactive.

    The animation is limited to the requested visual identity; initialization
    progress is reported separately by the caller and never fabricated here.
    """
    terminal_width = shutil.get_terminal_size((100, 30)).columns
    spacing = 2 if terminal_width >= 46 else 1
    art = render("ZAZOUIM", spacing=spacing)
    art_width = max(len(row) for row in art.splitlines())
    width = max(art_width, terminal_width)
    shift = 3 if terminal_width >= 60 else 1
    console.print()
    console.print()
    for row in art.splitlines():
        console.print(Text(_center(row, width, shift), style=EMERALD))
        if animate and console.is_terminal:
            time.sleep(0.10)
    rule = "=" * art_width
    console.print(Text(_center(rule, width, shift), style="#356b4d"))
    console.print(Text(_center("INTELLIGENT FILE ORGANIZER", width, shift), style=MUTED))
    console.print(Text(_center("Version 1.0.0", width, shift), style=MUTED))
    console.print(Text(_center(rule, width, shift), style="#356b4d"))
    for row in _moon(console).splitlines():
        console.print(Text(_center(row, width, shift), style=SILVER))
    console.print()
    for line in ("Tools by Davi", "Support by Bryan Adams", "https://github.com/KhonsuGod"):
        console.print(Text(_center(line, width, shift), style=MUTED))
