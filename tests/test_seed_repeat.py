import unittest

import dicestats


class SeedRepeatabilityTests(unittest.TestCase):
    def test_same_seed_same_sequence(self):
        first = dicestats.simulate(3, 6, 50, seed=2462629)
        second = dicestats.simulate(3, 6, 50, seed=2462629)
        self.assertEqual(first, second)

    def test_different_seed_differs(self):
        first = dicestats.simulate(3, 6, 50, seed=2462629)
        second = dicestats.simulate(3, 6, 50, seed=2462630)
        self.assertNotEqual(first, second)

    def test_seed_none_still_returns_values(self):
        values = dicestats.simulate(2, 4, 12, seed=None)
        self.assertEqual(len(values), 12)
        self.assertTrue(all(2 <= value <= 8 for value in values))


if __name__ == '__main__':
    unittest.main()
