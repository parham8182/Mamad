import tempfile
import unittest
from pathlib import Path

import main


class FruitinoTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp.name) / "test.sqlite3"
        self.user = {"id": 101, "first_name": "Test"}

    def tearDown(self):
        self.temp.cleanup()

    def message(self, text, sender=None, reply=None):
        result = {
            "text": text,
            "from": sender or self.user,
            "chat": {"id": 500},
            "message_id": 77,
        }
        if reply is not None:
            result["reply_to_message"] = {"from": reply}
        return result

    def test_start_creates_player_with_starting_coins(self):
        answer = main.process_message(self.message("/start"), self.db_path, now=1000)
        self.assertIn("به فروتینو", answer)
        with main.database(self.db_path) as con:
            row = con.execute("SELECT coins FROM players WHERE user_id='101'").fetchone()
        self.assertEqual(row[0], 100)

    def test_spin_has_two_minute_cooldown(self):
        first = main.process_message(self.message("/گردونه"), self.db_path, now=1000)
        second = main.process_message(self.message("/گردونه"), self.db_path, now=1001)
        third = main.process_message(self.message("/گردونه"), self.db_path, now=1120)
        self.assertIn("گردونه چرخید", first)
        self.assertIn("آماده نیست", second)
        self.assertIn("گردونه چرخید", third)

    def test_sale_removes_one_fruit_and_adds_coins(self):
        with main.database(self.db_path) as con:
            main.ensure_player(con, 101, "Test")
            main.add_fruit(con, 101, "موز موزی", 2)
        answer = main.process_message(self.message("/فروش موز موزی"), self.db_path, now=1000)
        self.assertIn("35 سکه", answer)
        with main.database(self.db_path) as con:
            coins = con.execute("SELECT coins FROM players WHERE user_id='101'").fetchone()[0]
            qty = con.execute(
                "SELECT quantity FROM inventory WHERE user_id='101' AND fruit_name='موز موزی'"
            ).fetchone()[0]
        self.assertEqual(coins, 135)
        self.assertEqual(qty, 1)

    def test_gift_moves_one_fruit_to_replied_user(self):
        with main.database(self.db_path) as con:
            main.ensure_player(con, 101, "Test")
            main.add_fruit(con, 101, "موز موزی", 1)
        recipient = {"id": 202, "first_name": "Friend"}
        answer = main.process_message(
            self.message("/هدیه موز موزی", reply=recipient), self.db_path, now=1000
        )
        self.assertIn("هدیه با موفقیت", answer)
        with main.database(self.db_path) as con:
            sender_qty = con.execute(
                "SELECT quantity FROM inventory WHERE user_id='101' AND fruit_name='موز موزی'"
            ).fetchone()[0]
            recipient_qty = con.execute(
                "SELECT quantity FROM inventory WHERE user_id='202' AND fruit_name='موز موزی'"
            ).fetchone()[0]
        self.assertEqual(sender_qty, 0)
        self.assertEqual(recipient_qty, 1)


    def test_duplicate_update_id_is_processed_only_once(self):
        with main.database(self.db_path) as con:
            main.ensure_player(con, 101, "Test")
            main.add_fruit(con, 101, "موز موزی", 2)
        first = main.process_message(
            self.message("/فروش موز موزی"), self.db_path, now=1000, update_id=9876
        )
        duplicate = main.process_message(
            self.message("/فروش موز موزی"), self.db_path, now=1001, update_id=9876
        )
        self.assertIn("35 سکه", first)
        self.assertIsNone(duplicate)
        with main.database(self.db_path) as con:
            coins = con.execute("SELECT coins FROM players WHERE user_id='101'").fetchone()[0]
            qty = con.execute(
                "SELECT quantity FROM inventory WHERE user_id='101' AND fruit_name='موز موزی'"
            ).fetchone()[0]
        self.assertEqual(coins, 135)
        self.assertEqual(qty, 1)

    def test_arabic_persian_character_variants_match(self):
        self.assertIsNotNone(main.find_fruit("موز موزی"))
        self.assertEqual(main.normalize_name("كيــوی"), main.normalize_name("کیــوی"))


if __name__ == "__main__":
    unittest.main()
