"""Tests for HealthRecord Locker."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from checker import (  # noqa: E402
    DEMO_PATIENT,
    DEMO_PIN,
    DEMO_RECORDS,
    DISCLAIMER,
    RECORD_TYPES,
    Vault,
    check_pin,
    normalise_record_type,
    parse_date,
)

HERE = Path(__file__).parent.parent

ALLOWED_TOWNS = {"Keffi", "Abuja", "Lafia"}


class TestRecordTypeNormalisation(unittest.TestCase):
    def test_canonical_types_accepted(self):
        for key in RECORD_TYPES:
            self.assertEqual(normalise_record_type(key), key)

    def test_aliases_accepted(self):
        self.assertEqual(normalise_record_type("Lab"), "test result")
        self.assertEqual(normalise_record_type("Vaccine"), "vaccination")
        self.assertEqual(normalise_record_type("medication"),
                         "prescription")
        self.assertEqual(normalise_record_type("consultation"), "visit")
        self.assertEqual(normalise_record_type("Allergies"), "allergy")

    def test_invalid_type_raises(self):
        for bad in ("", "surgery", "x-ray", "VIP", None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    normalise_record_type(bad)


class TestParseDate(unittest.TestCase):
    def test_valid_date_returned(self):
        self.assertEqual(parse_date("2026-03-14"), "2026-03-14")

    def test_invalid_dates_raise(self):
        for bad in ("14-03-2026", "2026-13-01", "2026-02-30",
                    "not a date", ""):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    parse_date(bad)


class TestDemoData(unittest.TestCase):
    def test_demo_vault_has_twelve_records(self):
        self.assertEqual(len(DEMO_RECORDS), 12)

    def test_demo_patient_is_labelled_demo(self):
        self.assertIn("(DEMO)", DEMO_PATIENT.name)

    def test_demo_patient_blood_group(self):
        self.assertEqual(DEMO_PATIENT.blood_group, "O+")

    def test_demo_patient_has_penicillin_allergy(self):
        self.assertTrue(any("Penicillin" in a
                            for a in DEMO_PATIENT.allergies))

    def test_every_demo_clinic_is_labelled_demo(self):
        for record in DEMO_RECORDS:
            with self.subTest(record=record.record_id):
                self.assertIn("(DEMO)", record.clinic)

    def test_demo_records_cover_all_five_types(self):
        types = {r.record_type for r in DEMO_RECORDS}
        self.assertEqual(types, set(RECORD_TYPES))

    def test_demo_record_ids_are_unique(self):
        ids = [r.record_id for r in DEMO_RECORDS]
        self.assertEqual(len(ids), len(set(ids)))

    def test_demo_dates_are_valid(self):
        for record in DEMO_RECORDS:
            with self.subTest(record=record.record_id):
                self.assertEqual(parse_date(record.date), record.date)

    def test_demo_records_have_title_and_notes(self):
        for record in DEMO_RECORDS:
            with self.subTest(record=record.record_id):
                self.assertTrue(record.title)
                self.assertTrue(record.notes)


class TestPinGate(unittest.TestCase):
    def test_demo_pin_opens(self):
        self.assertTrue(check_pin("1234"))
        self.assertTrue(check_pin(DEMO_PIN))

    def test_wrong_pin_fails(self):
        for bad in ("", "0000", "123", "12345", None):
            with self.subTest(bad=bad):
                self.assertFalse(check_pin(bad))

    def test_vault_unlocked_uses_pin(self):
        vault = Vault()
        self.assertTrue(vault.unlocked("1234"))
        self.assertFalse(vault.unlocked("9999"))


class TestVaultAddAndGet(unittest.TestCase):
    def setUp(self):
        self.vault = Vault()

    def test_add_record_gets_next_id(self):
        record = self.vault.add_record(
            "2026-06-01", "Unity Care Hospital (DEMO)", "visit",
            "Follow-up visit", "Routine follow-up.")
        self.assertEqual(record.record_id, "R013")
        self.assertEqual(len(self.vault.records), 13)

    def test_add_record_type_alias(self):
        record = self.vault.add_record(
            "2026-06-01", "Unity Care Hospital (DEMO)", "lab",
            "Blood test", "")
        self.assertEqual(record.record_type, "test result")

    def test_add_record_logs_audit(self):
        self.vault.add_record("2026-06-01", "Unity Care Hospital (DEMO)",
                              "visit", "Follow-up visit", "")
        self.assertEqual(self.vault.audit[-1].action, "add")
        self.assertIn("R013", self.vault.audit[-1].detail)

    def test_add_record_missing_fields_raise(self):
        for kwargs in (
            dict(date_value="", clinic="X (DEMO)", record_type="visit",
                 title="T"),
            dict(date_value="2026-06-01", clinic="", record_type="visit",
                 title="T"),
            dict(date_value="2026-06-01", clinic="X (DEMO)",
                 record_type="visit", title=""),
            dict(date_value="2026-13-01", clinic="X (DEMO)",
                 record_type="visit", title="T"),
            dict(date_value="2026-06-01", clinic="X (DEMO)",
                 record_type="surgery", title="T"),
        ):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):
                    self.vault.add_record(**kwargs)

    def test_get_record_found_and_missing(self):
        record = self.vault.get_record("R004")
        self.assertIsNotNone(record)
        self.assertEqual(record.title, "Malaria test — negative")
        self.assertIsNone(self.vault.get_record("R999"))
        self.assertEqual(self.vault.get_record("r004").record_id, "R004")

    def test_view_record_logs_audit(self):
        record = self.vault.view_record("R004")
        self.assertEqual(record.record_id, "R004")
        self.assertEqual(self.vault.audit[-1].action, "view")
        self.assertIn("R004", self.vault.audit[-1].detail)

    def test_view_missing_record_logs_nothing(self):
        self.assertIsNone(self.vault.view_record("R999"))
        self.assertEqual(self.vault.audit, [])

    def test_list_records_newest_first(self):
        listed = self.vault.list_records()
        self.assertEqual(listed[0].record_id, "R012")
        self.assertEqual(listed[-1].record_id, "R001")
        dates = [r.date for r in listed]
        self.assertEqual(dates, sorted(dates, reverse=True))


class TestVaultSearch(unittest.TestCase):
    def setUp(self):
        self.vault = Vault()

    def test_search_by_type(self):
        found = self.vault.search_records(record_type="vaccination")
        self.assertEqual([r.record_id for r in found],
                         ["R008", "R007", "R002"])

    def test_search_by_type_alias(self):
        found = self.vault.search_records(record_type="lab")
        self.assertEqual(len(found), 2)

    def test_search_by_date_range(self):
        found = self.vault.search_records(date_from="2025-01-01",
                                          date_to="2025-12-31")
        self.assertEqual([r.record_id for r in found],
                         ["R011", "R010", "R009", "R008", "R007"])

    def test_search_by_clinic(self):
        found = self.vault.search_records(clinic="unity care")
        self.assertEqual([r.record_id for r in found],
                         ["R012", "R004", "R003", "R001"])

    def test_search_by_text(self):
        found = self.vault.search_records(text="fever")
        self.assertEqual([r.record_id for r in found],
                         ["R012", "R006", "R005", "R003"])

    def test_search_combined_filters(self):
        found = self.vault.search_records(record_type="prescription",
                                          clinic="new dawn")
        self.assertEqual([r.record_id for r in found], ["R011"])

    def test_search_no_match_returns_empty(self):
        self.assertEqual(self.vault.search_records(text="zebra"), [])

    def test_search_unfiltered_returns_all(self):
        self.assertEqual(len(self.vault.search_records()), 12)

    def test_search_bad_date_range_raises(self):
        with self.assertRaises(ValueError):
            self.vault.search_records(date_from="2026-01-01",
                                      date_to="2025-01-01")

    def test_search_invalid_type_raises(self):
        with self.assertRaises(ValueError):
            self.vault.search_records(record_type="surgery")


class TestShareSummary(unittest.TestCase):
    def setUp(self):
        self.vault = Vault()

    def test_summary_marks_demo(self):
        summary = self.vault.share_summary()
        self.assertIn("DEMO", summary)
        self.assertIn("not medical advice", summary)

    def test_summary_has_key_facts(self):
        summary = self.vault.share_summary()
        self.assertIn("O+", summary)
        self.assertIn("Penicillin", summary)
        self.assertIn("Folic acid", summary)
        self.assertIn("12", summary)

    def test_summary_logs_audit(self):
        self.vault.share_summary()
        self.assertEqual(self.vault.audit[-1].action, "share summary")


class TestVaultPersistence(unittest.TestCase):
    def test_save_and_load_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "vault.json"
            vault = Vault(path)
            vault.add_record("2026-06-01",
                             "Unity Care Hospital (DEMO)", "visit",
                             "Follow-up visit", "Routine follow-up.")
            vault.view_record("R004")
            loaded = Vault(path)
            self.assertEqual(len(loaded.records), 13)
            self.assertEqual(loaded.get_record("R013").title,
                             "Follow-up visit")
            self.assertEqual(loaded.patient.name, DEMO_PATIENT.name)
            actions = [a.action for a in loaded.audit]
            self.assertIn("add", actions)
            self.assertIn("view", actions)

    def test_vault_without_path_cannot_save(self):
        vault = Vault()
        with self.assertRaises(ValueError):
            vault.save()


class TestCliSmoke(unittest.TestCase):
    def test_cli_example_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"), "--example"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("Adaeze Demo Okafor (DEMO)", result.stdout)
        self.assertIn("Malaria test — negative", result.stdout)
        self.assertIn("HEALTH RECORD SUMMARY — DEMO", result.stdout)
        self.assertIn("O+", result.stdout)
        self.assertIn("DEMO", result.stdout)
        self.assertIn("not medical advice", result.stdout)

    def test_cli_example_json_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"), "--example", "--json"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        self.assertTrue(data["demo"])
        self.assertEqual(len(data["records"]), 12)
        self.assertEqual(data["patient"]["blood_group"], "O+")
        self.assertTrue(all(r["demo"] for r in data["records"]))

    def test_cli_list_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"), "--list"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("R012", result.stdout)
        self.assertIn("Follow-up: fever settled", result.stdout)

    def test_cli_search_type_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"), "--search",
             "--type", "vaccination"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("Hepatitis B vaccination", result.stdout)
        self.assertNotIn("Malaria test", result.stdout)

    def test_cli_view_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"), "--view", "R004"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("Malaria test — negative", result.stdout)

    def test_cli_wrong_pin_fails(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"), "--list",
             "--pin", "0000"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Wrong PIN", result.stdout)

    def test_cli_invalid_type_fails(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"), "--search",
             "--type", "surgery"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertNotEqual(result.returncode, 0)

    def test_cli_share_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"), "--share"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("HEALTH RECORD SUMMARY — DEMO", result.stdout)
        self.assertIn("Penicillin", result.stdout)


if __name__ == "__main__":
    unittest.main()
