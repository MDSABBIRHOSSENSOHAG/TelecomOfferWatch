import csv
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from report import join_checks, mark_changes, page_age, render_markdown, write_csv

TODAY = date(2026, 12, 24)


def offer(name="Test Pack", price=100):
    return {"name": name, "price_tk": price, "benefit": "5 GB", "validity": "7 days",
            "url": "https://example.com/pack"}


def check(number=0, status="confirmed", page_date="2026-12-01"):
    return {"id": number, "status": status, "page_says": "5 GB for 7 days", "page_date": page_date}


class ReportTests(unittest.TestCase):
    def test_offer_the_checker_skipped_never_passes(self):
        rows = join_checks("A", [offer("One"), offer("Two")], [check(0)])
        self.assertEqual([r["status"] for r in rows], ["confirmed", "not_checked"])

    def test_changes_between_runs(self):
        previous = join_checks("A", [offer("Big Pack", 100), offer("Small Pack", 20)], [])
        now = join_checks("A", [offer("big  pack!", 120), offer("Small Pack", 20), offer("Eid Pack")], [])
        self.assertEqual([r["change"] for r in mark_changes(now, previous)],
                         ["Price was Tk 100", "Same", "New"])

    def test_first_run_is_not_called_new(self):
        rows = mark_changes(join_checks("A", [offer()], []), [])
        self.assertEqual(rows[0]["change"], "First run")

    def test_page_age(self):
        self.assertEqual(page_age("2026-12-14", TODAY), 10)
        for bad in ("", "last week", None, "2027-01-01"):
            self.assertIsNone(page_age(bad, TODAY))

    def test_old_page_is_separated(self):
        rows = join_checks("A", [offer("Fresh"), offer("Stale")], [check(0), check(1, page_date="2014-08-06")])
        text = render_markdown(mark_changes(rows, []), [], TODAY)
        self.assertIn("1 confirmed on their page, 1 confirmed on an old page", text)
        self.assertLess(text.index("Fresh"), text.index("days old"))
        self.assertGreater(text.index("Stale"), text.index("days old"))

    def test_every_status_the_checker_can_give_has_a_label(self):
        from agents import CHECKER_SCHEMA
        from report import STATUS_TEXT
        item = CHECKER_SCHEMA["properties"]["checks"]["items"]
        for status in item["properties"]["status"]["enum"]:
            self.assertIn(status, STATUS_TEXT)

    def test_unreadable_page_is_not_confirmed(self):
        rows = mark_changes(join_checks("A", [offer()], [check(status="unreadable")]), [])
        text = render_markdown(rows, [], TODAY)
        self.assertIn("Could not read the page", text)
        self.assertIn("0 confirmed on their page", text)

    def test_failed_operator_is_named(self):
        self.assertIn("B is missing", render_markdown([], ["B"], TODAY))

    def test_table_survives_odd_text(self):
        rows = mark_changes(join_checks("A", [offer("A|B\nC")], [check()]), [])
        self.assertIn("[A\\|B C]", render_markdown(rows, [], TODAY))

    def test_csv_keeps_bangla(self):
        rows = mark_changes(join_checks("A", [offer("ঈদ অফার")], [check()]), [])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "out.csv"
            write_csv(rows, path)
            with open(path, encoding="utf-8-sig") as file:
                self.assertEqual(next(csv.DictReader(file))["name"], "ঈদ অফার")


if __name__ == "__main__":
    unittest.main()
