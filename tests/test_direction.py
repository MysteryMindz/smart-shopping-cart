import unittest

from app.direction import DirectionError, direction_from_sequence


class DirectionTests(unittest.TestCase):
    def test_a_then_b_adds(self):
        self.assertEqual(direction_from_sequence(["A", "B"]), "ADD")

    def test_b_then_a_removes(self):
        self.assertEqual(direction_from_sequence(["B", "A"]), "REMOVE")

    def test_consecutive_bounce_is_ignored(self):
        self.assertEqual(direction_from_sequence(["A", "A", "B", "B"]), "ADD")

    def test_incomplete_crossing_is_rejected(self):
        with self.assertRaises(DirectionError):
            direction_from_sequence(["A"])


if __name__ == "__main__":
    unittest.main()
