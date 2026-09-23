import unittest
from pathlib import Path
from uuid import uuid4

from app.database import initialize
from app.service import process_scan


class CartServiceTests(unittest.TestCase):
    def setUp(self):
        temp_directory = Path(__file__).parent / ".tmp"
        temp_directory.mkdir(exist_ok=True)
        self.db_path = temp_directory / f"test-{uuid4().hex}.db"
        initialize(self.db_path)
        self.frames = [
            {"product_id": "oreo", "confidence": 0.93},
            {"product_id": "oreo", "confidence": 0.91},
            {"product_id": "oreo", "confidence": 0.89},
        ]

    def tearDown(self):
        self.db_path.unlink(missing_ok=True)

    def test_add_then_remove_updates_bill(self):
        added = process_scan(
            self.db_path,
            sensor_sequence=["A", "B"],
            frames=self.frames,
        )
        self.assertTrue(added["accepted"])
        self.assertEqual(added["cart"]["total_items"], 1)
        self.assertEqual(added["cart"]["total_paise"], 3500)

        removed = process_scan(
            self.db_path,
            sensor_sequence=["B", "A"],
            frames=self.frames,
        )
        self.assertTrue(removed["accepted"])
        self.assertEqual(removed["cart"]["total_items"], 0)

    def test_remove_missing_item_is_rejected(self):
        result = process_scan(
            self.db_path,
            sensor_sequence=["B", "A"],
            frames=self.frames,
        )
        self.assertFalse(result["accepted"])
        self.assertIn("not currently in the cart", result["reason"])


if __name__ == "__main__":
    unittest.main()
