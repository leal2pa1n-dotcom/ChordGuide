"""Run with python -B -m unittest discover -s tests from ChordGuide."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from harmony import MODE_NAMES, parse_progression


def _names(text, key="C", mode=0, sevenths=False):
    return [[ch["name"] if isinstance(ch, dict) else ch for ch in bar]
            for bar in parse_progression(text, key, mode, sevenths)]


class HarmonyTest(unittest.TestCase):
    def test_original_request(self):
        bars = parse_progression("4 5 3 6 2 5 1", "C", 0, False)
        self.assertEqual(bars, parse_progression("4536251", "C", 0, False))
        self.assertEqual([len(b) for b in bars], [1] * 7)
        self.assertEqual([b[0]["name"] for b in bars], "F G Em Am Dm G C".split())
        self.assertEqual([b[0]["pcs"] for b in bars],
                         [(5, 9, 0), (7, 11, 2), (4, 7, 11), (9, 0, 4),
                          (2, 5, 9), (7, 11, 2), (0, 4, 7)])

    def test_spelling_and_transposition(self):
        for key, mode, names in [
            ("D", 0, "G A F#m Bm Em A D"),
            ("F", 0, "Bb C Am Dm Gm C F"),
            ("A", 1, "Dm Em C F Bdim Em Am"),
            ("F#", 0, "B C# A#m D#m G#m C# F#"),
            ("D♭", 0, "Gb Ab Fm Bbm Ebm Ab Db"),
        ]:
            with self.subTest(key=key):
                self.assertEqual(_names("4536251", key, mode), [[s] for s in names.split()])
        self.assertEqual(_names("7", "F#"), [["E#dim"]])
        self.assertEqual(_names("7", "C#", 2), [["B#dim"]])
        self.assertEqual(_names("251", "A", 2, True), [["Bm7b5"], ["E7"], ["AmMaj7"]])

    def test_modes_all_tonics_and_both_stacks(self):
        # Step sequences independently specify the modes and their UI order.
        self.assertEqual(len(MODE_NAMES), 9)
        modes = ["2212221", "2122122", "2122131", "2122221", "2122212",
                 "1222122", "2221221", "2212212", "1221222"]
        for key_pc, key in enumerate("C Db D Eb E F F# G Ab A Bb B".split()):
            for mode, steps in enumerate(modes):
                scale = [key_pc]
                for step in steps:
                    scale.append((scale[-1] + int(step)) % 12)
                for sevenths in (False, True):
                    with self.subTest(tonic=key, mode=mode, sevenths=sevenths):
                        rows = parse_progression("1234567", key, mode, sevenths)
                        self.assertEqual(len(rows), 7)
                        for degree, bar in enumerate(rows):
                            ch = bar[0]
                            expected = tuple(scale[(degree + 2 * i) % 7]
                                             for i in range(4 if sevenths else 3))
                            self.assertEqual(ch["pcs"], expected)
                            self.assertEqual(ch["root"], expected[0])
                            self.assertEqual(ch["degree"], degree + 1)
                            self.assertIsNone(ch["bass"])
                            # The generated chord label must resolve to the same pitches.
                            literal = parse_progression(ch["name"], "C", 0, False)
                            self.assertEqual(literal[0][0]["pcs"], expected)

    def test_literals_do_not_follow_global_settings(self):
        text = "Fmaj7 G7 Em7 Am7 Ddim Baug Cadd9 Csus2 Csus4 Bm7b5"
        named = parse_progression(text, "C", 0, False)
        self.assertEqual(named, parse_progression(text, "Gb", 4, True))
        self.assertEqual([b[0]["name"] for b in named], text.split())
        self.assertEqual([b[0]["pcs"] for b in named],
                         [(5, 9, 0, 4), (7, 11, 2, 5), (4, 7, 11, 2), (9, 0, 4, 7),
                          (2, 5, 8), (11, 3, 7), (0, 4, 7, 2), (0, 2, 7), (0, 5, 7),
                          (11, 2, 5, 9)])

    def test_slash_bass_in_or_out_of_chord(self):
        bars = parse_progression("C/E Abmaj7/Eb G/C D6/9/A", "D", 1, True)
        self.assertEqual([b[0]["bass"] for b in bars], [4, 3, 0, 9])
        self.assertEqual([b[0]["pcs"] for b in bars],
                         [(0, 4, 7), (8, 0, 3, 7), (7, 11, 2, 0), (2, 6, 9, 11, 4)])
        self.assertEqual(bars[2][0]["root"], 7)
        self.assertEqual(bars[3][0]["intervals"], (0, 4, 7, 9, 14))

    def test_degree_overrides(self):
        self.assertEqual(_names("5:7 [2:m9 5:7sus4] 1:maj7 6:m", "F", 0),
                         [["C7"], ["Gm9", "C7sus4"], ["Fmaj7"], ["Dm"]])
        self.assertEqual(_names("1:maj 1 1:sus2 2:dim", "A", 1, True),
                         [["A"], ["Am7"], ["Asus2"], ["Bdim"]])
        self.assertEqual(_names("17 1:7"), [["C"], ["Bdim"], ["C7"]])

    def test_shorthand_and_aliases(self):
        self.assertEqual(_names("CM7 Cm7 CmM7 G+ G° Gø7 F△7"),
                         [["Cmaj7"], ["Cm7"], ["CmMaj7"], ["Gaug"], ["Gdim"],
                          ["Gm7b5"], ["Fmaj7"]])

    def test_timing_syntax_and_chinese_input(self):
        self.assertEqual(_names("４５，３、６｜【２ ５】 １ —"),
                         [["F"], ["G"], ["Em"], ["Am"], ["Dm", "G"], ["C"], ["-"]])
        self.assertEqual(_names("0 [25][C/E Am7 - 0] --"),
                         [[None], ["Dm", "G"], ["C/E", "Am7", "-", None], ["-"], ["-"]])
        self.assertEqual(_names("B♭maj7／D → F♯m7 -> Ｃ"), [["Bbmaj7/D"], ["F#m7"], ["C"]])

    def test_invalid_progressions(self):
        for text in ("", "  ", " | ", "8", "129", "H", "Cmystery", "C/", "C/H", "/G",
                     "2:", "C/E/G", "- 1", "[- 5]", "[]", "[1", "1]", "[[1]]"):
            with self.subTest(input=text), self.assertRaises(ValueError):
                parse_progression(text, "C", 0, False)
        with self.assertRaisesRegex(ValueError, "第 3 小节"):
            parse_progression("4 [5 6] [2 X7]", "C", 0, False)
        for key, mode in (("", 0), ("H", 0), ("C", -1), ("D", 9)):
            with self.subTest(key=key, mode=mode), self.assertRaises(ValueError):
                parse_progression("1", key, mode, False)

    def test_limits(self):
        self.assertEqual(len(_names("1" * 512)), 512)
        self.assertEqual(len(_names("[" + "1" * 16 + "]")[0]), 16)
        for text in ("1" * 513, "[" + "1" * 17 + "]", "1" + " " * 4096):
            with self.assertRaises(ValueError):
                parse_progression(text, "C", 0, False)


if __name__ == "__main__":
    unittest.main()
