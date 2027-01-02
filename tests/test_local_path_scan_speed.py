#!/usr/bin/env python3
"""Hold the fast local path scan to the findings of a full scan."""
import unicodedata
import unittest
from unittest.mock import patch

from scripts.check_local_paths import (
    Identity, PROFILE_PATTERN, Scanner, _fold, build_scanner)

LATIN_LIMIT = 0x250
SOFT_HYPHEN = "\u00ad"
# The checker scans this file too. A name joined at run time leaves no finding.
SAMPLE_NAME = "-".join(("sample", "person"))
PROFILE_LINES = (
    f"/home/{SAMPLE_NAME}/notes",
    f"/var/home/{SAMPLE_NAME}/notes",
    f"C:\\Users\\{SAMPLE_NAME}\\notes",
    f"c:/documents and settings/{SAMPLE_NAME}/notes",
    f"/mnt/c/users/{SAMPLE_NAME}/notes",
    f"\\u002fHOME\\u002f{SAMPLE_NAME}/notes",
    "/ho" + SOFT_HYPHEN + f"me/{SAMPLE_NAME}/notes",
)


def fold_every_character(text: str) -> str:
    """Return the fold that classifies each character on its own."""
    normalized = unicodedata.normalize("NFKC", text)
    kept = (character for character in normalized
            if character != "\x00" and unicodedata.category(character) != "Cf")
    return "".join(kept).casefold()


class LocalPathScanSpeedTest(unittest.TestCase):
    """The faster scan keeps every folded form and finding."""

    def test_fold_matches_full_pass(self) -> None:
        for code in range(LATIN_LIMIT):
            text = f"A{chr(code)}z{chr(code)}"
            with self.subTest(code=code):
                self.assertEqual(_fold(text), fold_every_character(text))

    def test_every_profile_root_reports(self) -> None:
        scanner = build_scanner("", Identity())
        for line in PROFILE_LINES:
            with self.subTest(line=ascii(line)):
                names = [found.name for found in scanner.scan_line(line, "notes.txt", 1)]
                self.assertEqual(names, [SAMPLE_NAME])

    def test_plain_line_reports_nothing(self) -> None:
        scanner = build_scanner("", Identity())
        self.assertIsNone(PROFILE_PATTERN.search("wave_r = bass * 0.5"))
        self.assertEqual(scanner.scan_line("wave_r = bass * 0.5", "preset.js", 1), [])

    def test_text_scan_matches_line_scan(self) -> None:
        scanner = build_scanner("", Identity(names=(SAMPLE_NAME,)))
        filler = ("wave_r = bass * 0.5", "100% \\ready & set")
        for probe in (*PROFILE_LINES, f"by {SAMPLE_NAME}", "plain"):
            lines = (*filler, probe, *filler)
            expected = [found for number, line in enumerate(lines, start=1)
                        for found in scanner.scan_line(line, "notes.txt", number)]
            with self.subTest(probe=ascii(probe)):
                self.assertEqual(scanner.scan_text("\n".join(lines), "notes.txt"), expected)

    def test_quiet_text_skips_plain_lines(self) -> None:
        scanner = build_scanner("", Identity())
        text = "wave_r = bass * 0.5\nname = a\\b\nwave_g = 1"
        with patch.object(Scanner, "scan_line", autospec=True, return_value=[]) as scan_line:
            scanner.scan_text(text, "preset.js")
        self.assertEqual([call.args[3] for call in scan_line.call_args_list], [2])


if __name__ == "__main__":
    unittest.main()
