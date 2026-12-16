"""Caption regressions run without a GUI, model weights or a network."""
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))
from media_workbench.captions import make_ass, parse_srt, to_srt


def highlights(text, words, start=0, end=3):
    cue = dict(text=text, start=start, end=end, words=words)
    edited = parse_srt(to_srt([cue]))
    ass = make_ass(edited, 1280, 720, words=[cue])
    return [row.split(',', 9) for row in ass.splitlines() if row.startswith('Dialogue:')]


class HighlightTests(unittest.TestCase):
    def test_multiword_timestamp_does_not_drop_tail(self):
        words = [dict(word=' one two', start=0, end=2), dict(word=' three', start=2, end=3)]
        rows = highlights('one two three', words)
        self.assertEqual(len(rows), 3)
        for row in rows:
            self.assertEqual(re.sub(r'\{[^}]+\}', '', row[9]), 'one two three')
        self.assertIn(r'{\c&H00E8FF&}three', rows[-1][9])

    def test_empty_word_does_not_shift_timing(self):
        words = [dict(word=' ', start=0, end=0), dict(word='go', start=0, end=3)]
        self.assertEqual(highlights('go', words), highlights('go', []))

    def test_missing_or_unusable_timing_falls_back(self):
        for bad in [{}, {'start': 2, 'end': 1}, {'start': 7, 'end': 9},
                    {'start': None, 'end': 1}, {'start': float('nan'), 'end': 2}]:
            with self.subTest(bad=bad):
                self.assertEqual(highlights('go', [dict(word='go', **bad)]), highlights('go', []))

    def test_out_of_order_starts_use_even_spacing(self):
        words = [dict(word='one', start=1, end=2), dict(word='two', start=0, end=1)]
        self.assertEqual(highlights('one two', words), highlights('one two', []))

    def test_valid_timestamps_survive_srt_round_trip(self):
        words = [dict(word=' hola', start=0.1, end=0.3), dict(word=' mundo', start=0.41, end=2.8)]
        rows = highlights('hola\nmundo', words)
        self.assertEqual([r[1:3] for r in rows], [['0:00:00.10', '0:00:00.41'],
                                                 ['0:00:00.41', '0:00:02.80']])

    def test_edited_cue_over_several_groups_retains_last_word(self):
        words = [dict(word='a b c d e f', start=0, end=2), dict(word='g', start=2, end=3)]
        rows = highlights('a b c d e f g', words)
        self.assertEqual(len(rows), 7)
        self.assertIn(r'{\c&H00E8FF&}g', rows[-1][-1])
        self.assertEqual(rows[-1][2], '0:00:03.00')


if __name__ == '__main__':
    unittest.main()
