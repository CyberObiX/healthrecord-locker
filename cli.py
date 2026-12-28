"""Command-line interface for HealthRecord Locker.

Usage:
    python cli.py --example
    python cli.py --example --json
    python cli.py --interactive
    python cli.py --list
    python cli.py --search --type vaccination
    python cli.py --audit
    python cli.py --share

Run without arguments to be prompted interactively.

All patient, clinic and record data is fictional DEMO data. This is
a demo record keeper, not medical advice and not a medical device —
always consult a health professional about any health question.

The PIN is a demo gate, not real security: records are stored as
plain text in a local JSON file (vault.json, in this folder) and
are NOT encrypted. The demo PIN is 1234.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from checker import (
    DISCLAIMER,
    PIN_NOTICE,
    RECORD_TYPE_LABELS,
    RECORD_TYPES,
    DEMO_PIN,
    Record,
    Vault,
    normalise_record_type,
)

HERE = Path(__file__).parent
VAULT_PATH = HERE / "vault.json"


def _print_record(record: Record) -> None:
    label = RECORD_TYPE_LABELS[record.record_type]
    print(f"\n[{record.record_id}] {record.date} — {label}")
    print(f"  Clinic: {record.clinic}")
    print(f"  Title:  {record.title}")
    if record.notes:
        print(f"  Notes:  {record.notes}")


def _print_list(records: list[Record], heading: str) -> None:
    print(f"\n{heading} ({len(records)} record(s)) — DEMO data")
    print("=" * 64)
    if not records:
        print("No records match.")
        return
    for record in records:
        label = RECORD_TYPE_LABELS[record.record_type]
        print(f"  {record.record_id}  {record.date}  {label:<12} "
              f"{record.title} — {record.clinic}")


def _print_patient(vault: Vault) -> None:
    patient = vault.patient
    print(f"\nPatient (DEMO): {patient.name}")
    print(f"  Date of birth: {patient.date_of_birth}")
    print(f"  Blood group:   {patient.blood_group}")
    print("  Allergies:")
    for allergy in patient.allergies:
        print(f"    - {allergy}")
    print("  Current medication:")
    for med in patient.current_medication:
        print(f"    - {med}")


def _print_audit(vault: Vault) -> None:
    print("\nAudit trail — every view and add, with a timestamp (DEMO)")
    print("=" * 64)
    if not vault.audit:
        print("No audit entries yet. Views and adds are logged here.")
        return
    for entry in vault.audit:
        print(f"  {entry.timestamp}  [{entry.action}]  {entry.detail}")


def _vault_json(vault: Vault) -> dict:
    return vault.to_dict()


def _ask(prompt: str) -> str:
    return input(prompt).strip()


def _ask_pin(vault: Vault) -> bool:
    print(f"\n{PIN_NOTICE}")
    pin = _ask("Enter the vault PIN to view records "
               f"(demo PIN is {DEMO_PIN}): ")
    if not vault.unlocked(pin):
        print("Wrong PIN — records stay locked.")
        return False
    return True


def _interactive(vault: Vault) -> int:
    print("HealthRecord Locker — interactive mode (DEMO data)")
    print(DISCLAIMER)
    if not _ask_pin(vault):
        return 2
    while True:
        print("\nMenu:")
        print("  1  List all records")
        print("  2  Search records (by type, date or text)")
        print("  3  View one record")
        print("  4  Add a record")
        print("  5  Audit trail")
        print("  6  Share summary")
        print("  7  Patient profile")
        print("  0  Quit")
        choice = _ask("Choose (0-7): ")
        if choice == "0":
            print("Goodbye — the vault file stays on this computer.")
            return 0
        if choice == "1":
            vault.log("list", "Listed all records")
            _print_list(vault.list_records(), "All records")
        elif choice == "2":
            print("\nRecord types: " + ", ".join(RECORD_TYPES))
            record_type = _ask("Type (blank for any): ") or None
            date_from = _ask("From date YYYY-MM-DD (blank for any): ") \
                or None
            date_to = _ask("To date YYYY-MM-DD (blank for any): ") \
                or None
            clinic = _ask("Clinic name (blank for any): ") or None
            text = _ask("Text in title or notes (blank for any): ") \
                or None
            try:
                found = vault.search_records(
                    record_type=record_type, date_from=date_from,
                    date_to=date_to, clinic=clinic, text=text)
            except ValueError as exc:
                print(f"Error: {exc}")
                continue
            vault.log("search", "Searched records: "
                                f"type={record_type or 'any'}, "
                                f"from={date_from or 'any'}, "
                                f"to={date_to or 'any'}, "
                                f"clinic={clinic or 'any'}, "
                                f"text={text or 'any'} "
                                f"({len(found)} found)")
            _print_list(found, "Search results")
        elif choice == "3":
            record_id = _ask("Record id (e.g. R004): ")
            record = vault.view_record(record_id)
            if record is None:
                print(f"No record with id {record_id!r}.")
            else:
                _print_record(record)
        elif choice == "4":
            print("\nAdd a record — it is saved to vault.json on "
                  "this computer only.")
            date_value = _ask("Date (YYYY-MM-DD): ")
            clinic = _ask("Clinic (fictional DEMO name): ")
            print("Record types: " + ", ".join(RECORD_TYPES))
            record_type = _ask("Type: ")
            title = _ask("Title (e.g. Malaria test — negative): ")
            notes = _ask("Notes: ")
            try:
                record = vault.add_record(
                    date_value, clinic, record_type, title, notes)
            except ValueError as exc:
                print(f"Error: {exc}")
                continue
            print(f"Added {record.record_id}.")
            _print_record(record)
        elif choice == "5":
            _print_audit(vault)
        elif choice == "6":
            print()
            print(vault.share_summary())
        elif choice == "7":
            _print_patient(vault)
        else:
            print("Unknown choice — pick 0 to 7.")


def _example(vault: Vault) -> None:
    """The DEMO example: the full demo vault, newest first."""
    _print_patient(vault)
    _print_list(vault.list_records(), "Demo vault — all records")
    print()
    print(vault.share_summary())
    _print_audit(vault)
    print(f"\n{DISCLAIMER}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="HealthRecord Locker — a personal health record "
                    "vault (fictional DEMO data). Demo record keeper, "
                    "not medical advice; always consult a health "
                    "professional."
    )
    parser.add_argument("--example", action="store_true",
                        help="Show the built-in DEMO vault: patient, "
                             "all records, share summary and audit trail")
    parser.add_argument("--interactive", action="store_true",
                        help="Interactive menu: list, search, view, add, "
                             "audit trail, share summary")
    parser.add_argument("--list", action="store_true",
                        help="List all records in the vault")
    parser.add_argument("--search", action="store_true",
                        help="Search records (use with --type, --from, "
                             "--to, --clinic or --text)")
    parser.add_argument("--type", dest="record_type",
                        help="Record type to search: visit, prescription, "
                             "vaccination, allergy, test result")
    parser.add_argument("--from", dest="date_from",
                        help="Earliest date, YYYY-MM-DD")
    parser.add_argument("--to", dest="date_to",
                        help="Latest date, YYYY-MM-DD")
    parser.add_argument("--clinic",
                        help="Clinic name (part of the name matches)")
    parser.add_argument("--text",
                        help="Text to find in a title or notes")
    parser.add_argument("--view",
                        help="View one record by id, e.g. R004")
    parser.add_argument("--audit", action="store_true",
                        help="Show the audit trail")
    parser.add_argument("--share", action="store_true",
                        help="Print the share summary")
    parser.add_argument("--pin", default=DEMO_PIN,
                        help="Vault PIN (demo PIN is 1234; a demo gate, "
                             "not real security)")
    parser.add_argument("--json", action="store_true",
                        help="Print the result as JSON")
    args = parser.parse_args(argv)

    vault = Vault(VAULT_PATH)
    if not vault.path.exists():
        vault.save()

    if args.example:
        if args.json:
            print(json.dumps(_vault_json(vault), indent=2))
        else:
            _example(vault)
        return 0

    if args.interactive or len(sys.argv) == 1:
        return _interactive(vault)

    if not vault.unlocked(args.pin):
        print("Wrong PIN — records stay locked. "
              f"(Demo PIN is {DEMO_PIN}; it is a demo gate, not real "
              "security.)")
        return 2

    if args.list:
        vault.log("list", "Listed all records")
        records = vault.list_records()
        if args.json:
            print(json.dumps([r.to_dict() for r in records], indent=2))
        else:
            _print_patient(vault)
            _print_list(records, "All records")
        return 0

    if args.search:
        try:
            found = vault.search_records(
                record_type=args.record_type, date_from=args.date_from,
                date_to=args.date_to, clinic=args.clinic,
                text=args.text)
        except ValueError as exc:
            print(f"Error: {exc}")
            return 2
        vault.log("search", "Searched records: "
                            f"type={args.record_type or 'any'}, "
                            f"from={args.date_from or 'any'}, "
                            f"to={args.date_to or 'any'}, "
                            f"clinic={args.clinic or 'any'}, "
                            f"text={args.text or 'any'} "
                            f"({len(found)} found)")
        if args.json:
            print(json.dumps([r.to_dict() for r in found], indent=2))
        else:
            _print_list(found, "Search results")
        return 0

    if args.view:
        record = vault.view_record(args.view)
        if record is None:
            print(f"No record with id {args.view!r}.")
            return 2
        if args.json:
            print(json.dumps(record.to_dict(), indent=2))
        else:
            _print_record(record)
        return 0

    if args.audit:
        if args.json:
            print(json.dumps([a.to_dict() for a in vault.audit],
                             indent=2))
        else:
            _print_audit(vault)
        return 0

    if args.share:
        summary = vault.share_summary()
        if args.json:
            print(json.dumps({"share_summary": summary, "demo": True},
                             indent=2))
        else:
            print(summary)
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
