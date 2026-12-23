import csv
import json
import unittest

from core.vqe import DATA, audit, hardware, paired


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = audit()
        with (DATA / 'fresh.csv').open() as f:
            cls.rows = list(csv.reader(f))[1:]

    def test_frame_free_only(self):
        h = self.report['h4_archived_hardware']
        self.assertLess(h['exact_state_assisted_only'], 1)
        self.assertAlmostEqual(h['frame_free'], 3.46099776)
        self.assertFalse(h['frame_free_below_1'])

    def test_incomplete_hardware(self):
        record = json.loads((DATA / 'task73_hw_analysis_results.json').read_text())
        record['data_quality']['n_present'] -= 1
        with self.assertRaises(ValueError):
            hardware(record)

    def test_paired_intervals(self):
        for name, gain, low, high in [('fresh', .00466884, .00395946, .00538331),
                                      ('stress', .00441270, .00355422, .00528274)]:
            p = self.report['h8_simulation'][name]
            v = p['paired_vs']['population']
            self.assertAlmostEqual(v['gain'], gain)
            self.assertAlmostEqual(v['ci95'][0], low)
            self.assertAlmostEqual(v['ci95'][1], high)
            self.assertTrue(p['supported_mean_gain_vs_population_and_random'])
            self.assertFalse(p['beats_classical_on_mean_ci'])
            self.assertFalse(p['wins_every_spacing_vs_population'])

    def test_pass_rate_uncertain(self):
        p = self.report['h8_simulation']['stress']['by_angstrom']
        self.assertEqual(p['2.025']['candidate_passes'], 77)
        self.assertEqual(p['2.025']['population_passes'], 67)
        lo, hi = p['2.025']['pass_rate_difference']['ci95']
        self.assertLess(lo, 0)
        self.assertGreater(hi, 0)
        self.assertEqual(p['2.08']['candidate_passes'], 0)
        self.assertLess(p['1.98']['gain'], 0)

    def test_missing_duplicate_and_invalid(self):
        for rows in [self.rows[:-1], self.rows + self.rows[:1]]:
            with self.assertRaises(ValueError):
                paired(rows, 'fresh')
        for index, value in [(0,'3.1'), (1,'4999'), (2,'nan'), (3,'-1'), (4,'inf'), (5,'1')]:
            row = self.rows[0].copy()
            row[index] = value
            with self.assertRaises(ValueError):
                paired([row] + self.rows[1:], 'fresh')
