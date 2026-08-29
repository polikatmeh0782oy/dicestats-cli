import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import dicestats


class ParseExpressionTests(unittest.TestCase):
    def test_parses_standard_expression(self):
        self.assertEqual(dicestats.parse_expression('3d6'), (3, 6))

    def test_accepts_uppercase(self):
        self.assertEqual(dicestats.parse_expression('2D8'), (2, 8))

    def test_rejects_missing_d(self):
        with self.assertRaises(dicestats.DiceError):
            dicestats.parse_expression('36')

    def test_rejects_zero_dice(self):
        with self.assertRaises(dicestats.DiceError):
            dicestats.parse_expression('0d6')

    def test_rejects_single_side(self):
        with self.assertRaises(dicestats.DiceError):
            dicestats.parse_expression('1d1')

    def test_rejects_excessive_dice(self):
        with self.assertRaises(dicestats.DiceError):
            dicestats.parse_expression('101d6')

    def test_rejects_excessive_sides(self):
        with self.assertRaises(dicestats.DiceError):
            dicestats.parse_expression('1d1001')


class SimulationTests(unittest.TestCase):
    def test_seed_repeats_sequence(self):
        first = dicestats.simulate(3, 6, 20, seed=7)
        second = dicestats.simulate(3, 6, 20, seed=7)
        self.assertEqual(first, second)

    def test_different_seed_changes_sequence(self):
        first = dicestats.simulate(3, 6, 20, seed=7)
        second = dicestats.simulate(3, 6, 20, seed=8)
        self.assertNotEqual(first, second)

    def test_bounds_for_single_die(self):
        values = dicestats.simulate(1, 6, 100, seed=1)
        self.assertEqual(min(values), 1)
        self.assertEqual(max(values), 6)

    def test_bounds_for_multiple_dice(self):
        values = dicestats.simulate(3, 6, 100, seed=1)
        self.assertGreaterEqual(min(values), 3)
        self.assertLessEqual(max(values), 18)

    def test_zero_rolls_rejected(self):
        with self.assertRaises(dicestats.DiceError):
            dicestats.simulate(1, 6, 0, seed=1)


class SummaryTests(unittest.TestCase):
    def test_summary_values(self):
        summary = dicestats.summarize([2, 4, 6])
        self.assertEqual(summary['rolls'], 3)
        self.assertEqual(summary['total'], 12)
        self.assertAlmostEqual(summary['mean'], 4.0)
        self.assertEqual(summary['minimum'], 2)
        self.assertEqual(summary['maximum'], 6)

    def test_empty_sample_rejected(self):
        with self.assertRaises(dicestats.DiceError):
            dicestats.summarize([])


class HistogramTests(unittest.TestCase):
    def test_histogram_is_sorted(self):
        lines = dicestats.histogram([3, 2, 3, 4], width=10)
        self.assertEqual([line.split()[0] for line in lines], ['2', '3', '4'])

    def test_histogram_marks_peak(self):
        lines = dicestats.histogram([2, 2, 2, 3], width=10)
        self.assertTrue(lines[0].split('|')[1].strip().startswith('#'))

    def test_empty_histogram_rejected(self):
        with self.assertRaises(dicestats.DiceError):
            dicestats.histogram([])


class CliTests(unittest.TestCase):
    def test_main_prints_report(self):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = dicestats.main(['2d6', '--rolls', '50', '--seed', '7'])
        self.assertEqual(code, 0)
        self.assertIn('Dice: 2d6', buffer.getvalue())
        self.assertIn('Total | Frequency', buffer.getvalue())

    def test_main_rejects_bad_expression(self):
        out = io.StringIO()
        err = io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = dicestats.main(['bad', '--rolls', '10', '--seed', '1'])
        self.assertEqual(code, 2)
        self.assertIn('expected NdM', err.getvalue())

    def test_json_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'summary.json'
            out = io.StringIO()
            with redirect_stdout(out):
                code = dicestats.main(['2d6', '--rolls', '30', '--seed', '3', '--json', str(path)])
            self.assertEqual(code, 0)
            payload = json.loads(path.read_text(encoding='utf-8'))
            self.assertEqual(payload['expression'], '2d6')
            self.assertEqual(payload['seed'], 3)
            self.assertIn('summary', payload)


if __name__ == '__main__':
    unittest.main()
