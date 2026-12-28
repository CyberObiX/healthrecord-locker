"""HealthRecord Locker — core vault logic for a personal health record
(DEMO data).

What this tool does:
  1. Keeps one fictional DEMO patient's health records in a local
     JSON file — visits, prescriptions, vaccinations, allergies and
     test results — each with a date, a (fictional DEMO) clinic,
     a type and notes.
  2. Lets you list records and search them by type, date, clinic
     or free text, and view a single record in full.
  3. Lets you add a record of your own to the local vault file.
  4. Guards viewing behind a simple local PIN (a demo gate, NOT
     real encryption — see ``check_pin``).
  5. Logs every view and add in an audit trail, with a timestamp
     and the action taken.
  6. Builds a printable/shareable text summary of the key facts —
     blood group, allergies and current medication — clearly
     marked DEMO, so a patient could show it to a clinic.

What it does NOT do: this is a demo record keeper, not a medical
device and not medical advice. It stores no real person's health
information — the patient, the clinics and every record are
fictional and labelled DEMO. The PIN is a demonstration gate: the
records are stored as plain text in a local JSON file and anyone
who can open that file can read them. This tool cannot diagnose,
treat or advise on any condition; always consult a health
professional.

Access control, explained honestly:
  The PIN (default "1234" in demo mode) only stops the app's own
  screens from showing records until the right PIN is typed. It
  does NOT encrypt the file, hide the data, or protect it from
  anyone with access to the computer. Real patient records need
  real encryption and proper access control; this demo shows the
  shape of the idea, not the security.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

DISCLAIMER = (
    "DEMO ONLY — this is a demonstration record keeper, not medical "
    "advice and not a medical device. The patient, clinics and "
    "records are fictional. Always consult a health professional "
    "about any health question."
)

PIN_NOTICE = (
    "The PIN is a demo gate, not real security: records are stored "
    "as plain text in a local JSON file and are NOT encrypted. "
    "Anyone who can open that file can read them."
)

# ---------------------------------------------------------------------------
# Record types
# ---------------------------------------------------------------------------

RECORD_TYPES = (
    "visit",
    "prescription",
    "vaccination",
    "allergy",
    "test result",
)

RECORD_TYPE_LABELS = {
    "visit": "Clinic visit",
    "prescription": "Prescription",
    "vaccination": "Vaccination",
    "allergy": "Allergy",
    "test result": "Test result",
}

RECORD_TYPE_ALIASES = {
    "visit": "visit",
    "clinic visit": "visit",
    "consultation": "visit",
    "appointment": "visit",
    "prescription": "prescription",
    "prescriptions": "prescription",
    "drug": "prescription",
    "medication": "prescription",
    "medicine": "prescription",
    "vaccination": "vaccination",
    "vaccinations": "vaccination",
    "vaccine": "vaccination",
    "immunisation": "vaccination",
    "immunization": "vaccination",
    "allergy": "allergy",
    "allergies": "allergy",
    "test result": "test result",
    "test results": "test result",
    "test": "test result",
    "lab result": "test result",
    "lab": "test result",
    "result": "test result",
}


def normalise_record_type(value: str | None) -> str:
    """Return the canonical record type for a user-supplied value.

    Raises ValueError for anything that is not a recognised type.
    """
    cleaned = str(value or "").strip().lower()
    if cleaned in RECORD_TYPE_ALIASES:
        return RECORD_TYPE_ALIASES[cleaned]
    raise ValueError(
        f"Unknown record type: {value!r}. Choose one of: "
        + ", ".join(RECORD_TYPES)
        + "."
    )


def parse_date(value: str) -> str:
    """Validate a date string in YYYY-MM-DD form and return it.

    Raises ValueError for anything that is not a real calendar date
    in that form.
    """
    cleaned = str(value or "").strip()
    try:
        parsed = datetime.strptime(cleaned, "%Y-%m-%d").date()
    except ValueError:
        raise ValueError(
            f"Invalid date: {value!r}. Use YYYY-MM-DD, e.g. 2026-03-14."
        ) from None
    return parsed.isoformat()


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------


@dataclass
class Record:
    """One health record in the DEMO vault."""

    record_id: str  # e.g. "R001"
    date: str  # YYYY-MM-DD
    clinic: str  # fictional DEMO clinic name
    record_type: str  # canonical key, see RECORD_TYPES
    title: str  # short summary, e.g. "Malaria test — negative"
    notes: str  # fuller notes

    def to_dict(self) -> dict:
        return {
            "id": self.record_id,
            "date": self.date,
            "clinic": self.clinic,
            "type": self.record_type,
            "type_label": RECORD_TYPE_LABELS[self.record_type],
            "title": self.title,
            "notes": self.notes,
            "demo": True,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Record":
        return cls(
            record_id=str(data["id"]),
            date=str(data["date"]),
            clinic=str(data["clinic"]),
            record_type=str(data["type"]),
            title=str(data["title"]),
            notes=str(data.get("notes", "")),
        )


@dataclass
class AuditEntry:
    """One entry in the audit trail: what happened, and when."""

    timestamp: str  # ISO 8601, e.g. "2026-12-28T10:15:00"
    action: str  # e.g. "view", "add", "search", "share summary"
    detail: str  # what was viewed/added/searched for

    def to_dict(self) -> dict:
        return {
            "timestamp": self.timestamp,
            "action": self.action,
            "detail": self.detail,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "AuditEntry":
        return cls(
            timestamp=str(data["timestamp"]),
            action=str(data["action"]),
            detail=str(data["detail"]),
        )


@dataclass
class PatientProfile:
    """The fictional DEMO patient whose records the vault holds."""

    name: str  # always ends with "(DEMO)" — fictional, invented name
    date_of_birth: str  # YYYY-MM-DD
    blood_group: str
    allergies: list[str] = field(default_factory=list)
    current_medication: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "date_of_birth": self.date_of_birth,
            "blood_group": self.blood_group,
            "allergies": list(self.allergies),
            "current_medication": list(self.current_medication),
            "demo": True,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "PatientProfile":
        return cls(
            name=str(data["name"]),
            date_of_birth=str(data["date_of_birth"]),
            blood_group=str(data["blood_group"]),
            allergies=list(data.get("allergies", [])),
            current_medication=list(data.get("current_medication", [])),
        )


# ---------------------------------------------------------------------------
# DEMO patient and records (fictional data)
# ---------------------------------------------------------------------------
# *** DEMO DATA — a fictional patient and fictional records, for
# demonstration only. *** This patient does not exist, the clinics
# do not exist, and every visit, prescription, vaccination, allergy
# and test result below was invented for this project. The towns
# (Keffi, Abuja, Lafia) are real places used only to make the demo
# feel concrete; no real hospital, clinic, person or organisation
# is named here. Nothing here is medical advice.

DEMO_PATIENT = PatientProfile(
    name="Adaeze Demo Okafor (DEMO)",
    date_of_birth="1994-05-17",
    blood_group="O+",
    allergies=["Penicillin — rash and swelling (recorded 2023-02-11)"],
    current_medication=[
        "Folic acid 5 mg — one tablet daily (started 2026-11-02)",
        "Paracetamol 500 mg — as needed for pain or fever",
    ],
)

DEMO_RECORDS: list[Record] = [
    Record(
        record_id="R001",
        date="2023-02-11",
        clinic="Unity Care Hospital (DEMO)",
        record_type="allergy",
        title="Allergy recorded: penicillin",
        notes=(
            "Rash and swelling after a penicillin tablet. The clinic "
            "recorded penicillin as an allergy to avoid in future. "
            "Patient was advised to tell every clinic about it."
        ),
    ),
    Record(
        record_id="R002",
        date="2024-01-20",
        clinic="Sunrise Medical Centre (DEMO)",
        record_type="vaccination",
        title="Tetanus vaccination — booster dose",
        notes=(
            "Tetanus booster given in the left arm. No reaction "
            "noted at the visit. Next booster due in ten years."
        ),
    ),
    Record(
        record_id="R003",
        date="2024-06-08",
        clinic="Unity Care Hospital (DEMO)",
        record_type="visit",
        title="General check-up",
        notes=(
            "Routine check-up. Blood pressure and temperature "
            "recorded as normal at the visit. Advised to return if "
            "fever or pain develops."
        ),
    ),
    Record(
        record_id="R004",
        date="2024-06-08",
        clinic="Unity Care Hospital (DEMO)",
        record_type="test result",
        title="Malaria test — negative",
        notes=(
            "Rapid malaria test done during the check-up. Result: "
            "negative. No malaria treatment given."
        ),
    ),
    Record(
        record_id="R005",
        date="2024-09-15",
        clinic="Greenfield Health Centre (DEMO)",
        record_type="visit",
        title="Fever and headache",
        notes=(
            "Came in with fever and headache for two days. Examined "
            "and given a prescription (see R006). Asked to return "
            "if the fever did not settle in three days."
        ),
    ),
    Record(
        record_id="R006",
        date="2024-09-15",
        clinic="Greenfield Health Centre (DEMO)",
        record_type="prescription",
        title="Paracetamol 500 mg — 3 days",
        notes=(
            "Paracetamol 500 mg, one tablet three times a day for "
            "three days, for fever and headache. Finished the "
            "course; fever settled."
        ),
    ),
    Record(
        record_id="R007",
        date="2025-03-02",
        clinic="Hopewell General Hospital (DEMO)",
        record_type="vaccination",
        title="Hepatitis B vaccination — dose 1 of 3",
        notes=(
            "First dose of the hepatitis B vaccine course. Doses 2 "
            "and 3 to follow at the clinic's advised dates."
        ),
    ),
    Record(
        record_id="R008",
        date="2025-04-06",
        clinic="Hopewell General Hospital (DEMO)",
        record_type="vaccination",
        title="Hepatitis B vaccination — dose 2 of 3",
        notes="Second dose of the hepatitis B vaccine course.",
    ),
    Record(
        record_id="R009",
        date="2025-08-19",
        clinic="Lifeline Specialist Hospital (DEMO)",
        record_type="test result",
        title="Blood sugar (fasting) — 92 mg/dL",
        notes=(
            "Fasting blood sugar test: 92 mg/dL, recorded as within "
            "the range the clinic uses. No follow-up treatment "
            "given at that visit."
        ),
    ),
    Record(
        record_id="R010",
        date="2025-11-30",
        clinic="New Dawn Clinic (DEMO)",
        record_type="visit",
        title="Antenatal visit — first visit",
        notes=(
            "First antenatal visit. Folic acid started (see R011). "
            "Next antenatal visit booked for one month later."
        ),
    ),
    Record(
        record_id="R011",
        date="2025-11-30",
        clinic="New Dawn Clinic (DEMO)",
        record_type="prescription",
        title="Folic acid 5 mg — daily",
        notes=(
            "Folic acid 5 mg, one tablet daily, started at the "
            "first antenatal visit. Still current at the time of "
            "this demo."
        ),
    ),
    Record(
        record_id="R012",
        date="2026-03-14",
        clinic="Unity Care Hospital (DEMO)",
        record_type="visit",
        title="Follow-up: fever settled",
        notes=(
            "Follow-up after the September fever. No fever since. "
            "Blood pressure and temperature recorded as normal. "
            "Told to keep the record book up to date at each visit."
        ),
    ),
]

# The demo PIN. It is a demonstration gate only — see the module
# docstring. Change it by passing a different pin to Vault.
DEMO_PIN = "1234"


# ---------------------------------------------------------------------------
# The vault
# ---------------------------------------------------------------------------


def check_pin(pin: str | None, expected: str = DEMO_PIN) -> bool:
    """Return True when ``pin`` matches the vault PIN.

    This is a plain string comparison on a demo gate. It does not
    encrypt anything and does not protect the JSON file — it only
    decides whether this app shows the records on screen.
    """
    return str(pin or "") == expected


class Vault:
    """A personal health record vault stored in one local JSON file.

    Everything stays on this computer: the file is never sent
    anywhere. Records are stored as plain text JSON — the PIN is a
    demo gate, not encryption (see ``check_pin``).
    """

    def __init__(self, path: str | Path | None = None,
                 pin: str = DEMO_PIN) -> None:
        self.path = Path(path) if path is not None else None
        self.pin = pin
        self.patient = DEMO_PATIENT
        self.records: list[Record] = list(DEMO_RECORDS)
        self.audit: list[AuditEntry] = []
        if self.path is not None and self.path.exists():
            self.load()

    # -- persistence -----------------------------------------------------

    def to_dict(self) -> dict:
        return {
            "patient": self.patient.to_dict(),
            "records": [r.to_dict() for r in self.records],
            "audit": [a.to_dict() for a in self.audit],
            "demo": True,
            "disclaimer": DISCLAIMER,
        }

    def save(self) -> None:
        """Write the vault (records + audit trail) to the JSON file."""
        if self.path is None:
            raise ValueError("This vault has no file path to save to.")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            json.dumps(self.to_dict(), indent=2), encoding="utf-8"
        )

    def load(self) -> None:
        """Load the vault from the JSON file (replacing demo data)."""
        if self.path is None or not self.path.exists():
            raise ValueError("No vault file to load.")
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.patient = PatientProfile.from_dict(data["patient"])
        self.records = [Record.from_dict(r) for r in data["records"]]
        self.audit = [AuditEntry.from_dict(a)
                      for a in data.get("audit", [])]

    # -- audit trail ------------------------------------------------------

    def log(self, action: str, detail: str,
            when: str | None = None) -> AuditEntry:
        """Add one entry to the audit trail and return it."""
        entry = AuditEntry(
            timestamp=when or datetime.now().isoformat(timespec="seconds"),
            action=action,
            detail=detail,
        )
        self.audit.append(entry)
        return entry

    # -- access control ---------------------------------------------------

    def unlocked(self, pin: str | None) -> bool:
        """True when the supplied PIN opens the vault (demo gate)."""
        return check_pin(pin, self.pin)

    # -- records ----------------------------------------------------------

    def next_id(self) -> str:
        """The next record id, e.g. "R013" after R012."""
        highest = 0
        for record in self.records:
            suffix = record.record_id[1:]
            if suffix.isdigit():
                highest = max(highest, int(suffix))
        return f"R{highest + 1:03d}"

    def add_record(self, date_value: str, clinic: str,
                   record_type: str, title: str,
                   notes: str = "") -> Record:
        """Add a record to the vault and log it in the audit trail.

        Raises ValueError for a bad date, an unknown record type,
        or a missing date, clinic, type or title.
        """
        if not str(date_value or "").strip():
            raise ValueError("A date is required (YYYY-MM-DD).")
        if not str(clinic or "").strip():
            raise ValueError("A clinic name is required.")
        if not str(title or "").strip():
            raise ValueError("A title is required.")
        parsed_date = parse_date(date_value)
        type_key = normalise_record_type(record_type)
        record = Record(
            record_id=self.next_id(),
            date=parsed_date,
            clinic=str(clinic).strip(),
            record_type=type_key,
            title=str(title).strip(),
            notes=str(notes or "").strip(),
        )
        self.records.append(record)
        self.log("add", f"Added record {record.record_id}: "
                        f"{record.title} ({record.date})")
        if self.path is not None:
            self.save()
        return record

    def get_record(self, record_id: str) -> Record | None:
        """Return one record by id (e.g. "R004"), or None."""
        wanted = str(record_id or "").strip().upper()
        for record in self.records:
            if record.record_id.upper() == wanted:
                return record
        return None

    def view_record(self, record_id: str) -> Record | None:
        """Return one record by id and log the view in the audit trail."""
        record = self.get_record(record_id)
        if record is not None:
            self.log("view", f"Viewed record {record.record_id}: "
                             f"{record.title} ({record.date})")
            if self.path is not None:
                self.save()
        return record

    def list_records(self) -> list[Record]:
        """All records, newest first."""
        return sorted(self.records, key=lambda r: (r.date, r.record_id),
                      reverse=True)

    def search_records(self, record_type: str | None = None,
                       date_from: str | None = None,
                       date_to: str | None = None,
                       clinic: str | None = None,
                       text: str | None = None) -> list[Record]:
        """Search records by type, date range, clinic or free text.

        ``record_type`` is a type key or alias ("lab", "vaccine").
        ``date_from`` / ``date_to`` are YYYY-MM-DD bounds, either
        may be left out. ``clinic`` matches part of a clinic name
        (case-insensitive). ``text`` matches part of a title or
        notes (case-insensitive). Results are newest first.
        Raises ValueError for an unknown type or a bad date.
        """
        type_key = None
        if record_type is not None:
            type_key = normalise_record_type(record_type)
        start = parse_date(date_from) if date_from else None
        end = parse_date(date_to) if date_to else None
        if start and end and start > end:
            raise ValueError(
                f"date_from ({start}) is after date_to ({end})."
            )
        clinic_query = (clinic or "").strip().lower()
        text_query = (text or "").strip().lower()

        found: list[Record] = []
        for record in self.records:
            if type_key is not None and record.record_type != type_key:
                continue
            if start and record.date < start:
                continue
            if end and record.date > end:
                continue
            if clinic_query and clinic_query not in record.clinic.lower():
                continue
            if text_query and text_query not in record.title.lower() \
                    and text_query not in record.notes.lower():
                continue
            found.append(record)
        found.sort(key=lambda r: (r.date, r.record_id), reverse=True)
        return found

    # -- share summary ----------------------------------------------------

    def share_summary(self) -> str:
        """A printable text summary of the key facts, marked DEMO.

        Covers blood group, allergies and current medication, plus
        the most recent visit — the facts a clinic most often asks
        for first. It is a summary of the demo records, not medical
        advice, and it says so on the page itself.
        """
        patient = self.patient
        lines = [
            "HEALTH RECORD SUMMARY — DEMO",
            "============================",
            f"Patient (DEMO): {patient.name}",
            f"Date of birth (DEMO): {patient.date_of_birth}",
            f"Blood group (DEMO): {patient.blood_group}",
            "",
            "Allergies (DEMO):",
        ]
        if patient.allergies:
            lines += [f"  - {a}" for a in patient.allergies]
        else:
            lines.append("  - None recorded (DEMO)")
        lines += ["", "Current medication (DEMO):"]
        if patient.current_medication:
            lines += [f"  - {m}" for m in patient.current_medication]
        else:
            lines.append("  - None recorded (DEMO)")
        recent = self.list_records()
        if recent:
            latest = recent[0]
            lines += [
                "",
                "Most recent record (DEMO):",
                f"  - {latest.date} — {latest.title} at {latest.clinic}",
            ]
        lines += [
            "",
            f"Total records in vault (DEMO): {len(self.records)}",
            "",
            "DEMO ONLY — this summary is made from fictional demo "
            "records. It is not medical advice and must not be used "
            "to make treatment decisions. Always consult a health "
            "professional.",
        ]
        self.log("share summary", "Generated the share summary "
                                  "(allergies, current medication, "
                                  "blood group)")
        if self.path is not None:
            self.save()
        return "\n".join(lines)
