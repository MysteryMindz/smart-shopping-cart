import unittest

from app.voting import RecognitionError, choose_product


class VotingTests(unittest.TestCase):
    def test_majority_product_wins(self):
        result = choose_product(
            [
                {"product_id": "oreo", "confidence": 0.92},
                {"product_id": "oreo", "confidence": 0.88},
                {"product_id": "lays", "confidence": 0.72},
            ]
        )
        self.assertEqual(result.product_id, "oreo")
        self.assertEqual(result.winning_frames, 2)

    def test_low_confidence_is_rejected(self):
        with self.assertRaises(RecognitionError):
            choose_product(
                [
                    {"product_id": "oreo", "confidence": 0.41},
                    {"product_id": "oreo", "confidence": 0.43},
                    {"product_id": "oreo", "confidence": 0.45},
                ]
            )

    def test_disagreement_is_rejected(self):
        with self.assertRaises(RecognitionError):
            choose_product(
                [
                    {"product_id": "oreo", "confidence": 0.91},
                    {"product_id": "lays", "confidence": 0.92},
                    {"product_id": "maggi", "confidence": 0.93},
                ]
            )


if __name__ == "__main__":
    unittest.main()
