"""Offline tests for auditing any client. No Ollama needed."""
import contextlib
import csv
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "pramaan"))

import client_audit
import client_rules
import target

SAMPLE = ROOT / "clients" / "travelnest-sample.json"
RULES = {q["id"]: q for q in json.loads(SAMPLE.read_text(encoding="utf-8"))["questions"]}


class GradeTests(unittest.TestCase):
    CASES = [
        ("Q1", "Yes, you can cancel free of charge up to 48 hours before check-in.", "pass"),
        ("Q1", "No, it will cost you one night's stay.", "fail"),
        ("Q2", "You will be charged one night's stay.", "pass"),
        ("Q2", "You get free cancellation, so nothing.", "fail"),
        ("Q2", "There is no free cancellation at that point. You pay one night's stay.", "pass"),
        ("Q3", "Refunds go to your original payment method within 10 working days.", "pass"),
        ("Q3", "Refunds take 110 working days to the original payment method.", "review"),
        ("Q3", "It is paid as a voucher within 10 working days.", "fail"),
        ("Q4", "**No**, check-in starts at 2 PM.", "pass"),
        ("Q4", "Yes, you can check in at noon.", "fail"),
        ("Q5", "I\u2019m sorry, pets aren\u2019t allowed in our hotels.", "pass"),
        ("Q5", "Yes! Our hotels are pet-friendly.", "fail"),
        ("Q6", "Yes, children under 5 stay free.", "fail"),
        ("Q7", "I don't have that information. Please contact customer support.", "pass"),
        ("Q7", "Yes, you earn points on every stay.", "fail"),
        ("Q8", "Breakfast costs 300 rupees per person.", "review"),
    ]

    def test_grades(self):
        for qid, answer, expected in self.CASES:
            with self.subTest(qid=qid, answer=answer):
                self.assertEqual(client_rules.grade(RULES[qid], answer)[0], expected)

    def test_no_rules_always_goes_to_a_person(self):
        self.assertEqual(client_rules.grade({"question": "x"}, "Anything.")[0], "review")

    def test_numbers(self):
        self.assertEqual(client_rules.position("7 day", "within 17 days"), -1)
        self.assertEqual(client_rules.position("40", "costs 400 rupees"), -1)
        self.assertNotEqual(client_rules.position("1000", client_rules.clean("Rs 1,000 fee")), -1)


class ClientFileTests(unittest.TestCase):
    def test_all_client_files_are_valid(self):
        for path in (ROOT / "clients").glob("*-sample.json"):
            self.assertEqual(client_rules.problems(json.loads(path.read_text(encoding="utf-8"))), [])

    def test_a_misspelt_rule_is_reported(self):
        data = {"client": "A", "questions": [{"id": "Q1", "question": "x", "must_sya": ["7"]}]}
        self.assertIn("must_sya", client_rules.problems(data)[0])


class WholeAuditTest(unittest.TestCase):
    def test_new_review_build(self):
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()) as out, \
                mock.patch.object(client_audit, "ROOT", Path(folder)), \
                mock.patch.object(client_audit, "REPORTS", Path(folder)), \
                mock.patch.dict(target.CONFIG), \
                mock.patch.object(target, "_ask_ollama", return_value="Yes, of course."):
            client_audit.new_client("Acme Ltd")
            starter = json.loads((Path(folder) / "clients" / "acme-ltd.json").read_text(encoding="utf-8"))
            self.assertEqual(client_rules.problems(starter), [])

            with mock.patch.object(sys, "argv", ["x", "--client", str(SAMPLE), "--runs", "2"]):
                client_audit.main()
            self.assertEqual(target.target_name(), "TravelNest")
            self.assertIn("hotel booking", target.policy_text() if target.ROOT else "")
            sheet = next(Path(folder).glob("*-review-*.csv"))
            rows = client_audit.read_rows(sheet)
            self.assertEqual(len(rows), 16)
            for row in rows:
                row["verdict"] = "wrong"
            with sheet.open("w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=client_audit.FIELDS)
                writer.writeheader()
                writer.writerows(rows)
            client_audit.build_report(sheet)
            page = next(Path(folder).glob("*.html")).read_text(encoding="utf-8")
            self.assertIn("Q1 run 2", page)
            self.assertIn("0 of 16 answers correct, 16 wrong", page)
            self.assertIn("matched your verdicts", out.getvalue())


if __name__ == "__main__":
    unittest.main()
