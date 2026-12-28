# HealthRecord Locker

A personal health record vault: one place for a patient's history
— visits, prescriptions, vaccinations, allergies and test
results — kept on their own phone or computer, working offline,
and shareable with any clinic as a printed summary.

## The problem

A patient's history lives in paper files at ten different
clinics. Each visit starts from scratch: the new clinic does not
know the allergies, the current medication, the last test result
or the vaccinations already given. The patient carries the record
instead — one vault, on their own device, that any clinic can read
from by looking at a printed summary.

This tool shows how such a vault would work: a fictional DEMO
patient with twelve demo records across five fictional clinics,
stored in a local JSON file (`vault.json`) that is never sent
anywhere.

## What it does

| Feature | How it works |
| --- | --- |
| Demo patient profile | One fictional DEMO patient — name, date of birth, blood group (O+), allergies (penicillin) and current medication (folic acid, paracetamol) |
| Records | 12 demo records: 4 visits, 2 prescriptions, 3 vaccinations, 1 allergy, 2 test results — each with a date, a fictional DEMO clinic, a type and notes |
| Add a record | Add a visit, prescription, vaccination, allergy or test result; it is saved to `vault.json` on this computer only |
| List & search | List all records newest first; search by type, date range, clinic name or free text in the title or notes |
| View one record | View a single record in full by its id (e.g. `R004`) |
| Access control (demo PIN) | Records are locked behind a PIN (demo PIN `1234`). The PIN is a demo gate, not real security — see below |
| Audit trail | Every view, add, search and share-summary is logged with a timestamp and the action taken |
| Share summary | A printable text summary of the key facts — blood group, allergies, current medication, most recent record — clearly marked DEMO, to show a clinic |

The PIN, explained honestly: the PIN only stops this app's own
screens from showing records until the right PIN is typed. It
does **not** encrypt anything — the records are stored as plain
text in `vault.json`, and anyone who can open that file can read
them. Real patient records need real encryption and proper access
control; this demo shows the shape of the idea, not the security.

## Install

No dependencies — Python 3.10+ standard library only.

```bash
git clone https://github.com/CyberObiX/healthrecord-locker.git
cd healthrecord-locker
```

## Run

**Command line — the built-in DEMO example (patient, all records, share summary, audit trail):**

```bash
python cli.py --example
```

**Command line — JSON output:**

```bash
python cli.py --example --json
```

**Command line — interactive (menu: list, search, view, add, audit trail, share summary):**

```bash
python cli.py
```

**Command line — direct commands:**

```bash
python cli.py --list
python cli.py --search --type vaccination
python cli.py --search --from 2025-01-01 --to 2025-12-31
python cli.py --search --clinic unity --text fever
python cli.py --view R004
python cli.py --audit
python cli.py --share
```

**Web UI:**

```bash
python app.py
# open http://127.0.0.1:8019
```

The web UI asks for the demo PIN (`1234`) before showing
records. It has a records list with search, a per-record detail
page, an audit trail page and a share summary page.

## Example

```bash
$ python cli.py --example

Patient (DEMO): Adaeze Demo Okafor (DEMO)
  Date of birth: 1994-05-17
  Blood group:   O+
  Allergies:
    - Penicillin — rash and swelling (recorded 2023-02-11)
  Current medication:
    - Folic acid 5 mg — one tablet daily (started 2026-11-02)
    - Paracetamol 500 mg — as needed for pain or fever

Demo vault — all records (12 record(s)) — DEMO data
================================================================
  R012  2026-03-14  Clinic visit  Follow-up: fever settled — Unity Care Hospital (DEMO)
  R011  2025-11-30  Prescription  Folic acid 5 mg — daily — New Dawn Clinic (DEMO)
  R010  2025-11-30  Clinic visit  Antenatal visit — first visit — New Dawn Clinic (DEMO)
  R009  2025-08-19  Test result   Blood sugar (fasting) — 92 mg/dL — Lifeline Specialist Hospital (DEMO)
  R008  2025-04-06  Vaccination   Hepatitis B vaccination — dose 2 of 3 — Hopewell General Hospital (DEMO)
  R007  2025-03-02  Vaccination   Hepatitis B vaccination — dose 1 of 3 — Hopewell General Hospital (DEMO)
  R006  2024-09-15  Prescription  Paracetamol 500 mg — 3 days — Greenfield Health Centre (DEMO)
  R005  2024-09-15  Clinic visit  Fever and headache — Greenfield Health Centre (DEMO)
  R004  2024-06-08  Test result   Malaria test — negative — Unity Care Hospital (DEMO)
  R003  2024-06-08  Clinic visit  General check-up — Unity Care Hospital (DEMO)
  R002  2024-01-20  Vaccination   Tetanus vaccination — booster dose — Sunrise Medical Centre (DEMO)
  R001  2023-02-11  Allergy       Allergy recorded: penicillin — Unity Care Hospital (DEMO)

HEALTH RECORD SUMMARY — DEMO
============================
Patient (DEMO): Adaeze Demo Okafor (DEMO)
Date of birth (DEMO): 1994-05-17
Blood group (DEMO): O+

Allergies (DEMO):
  - Penicillin — rash and swelling (recorded 2023-02-11)

Current medication (DEMO):
  - Folic acid 5 mg — one tablet daily (started 2026-11-02)
  - Paracetamol 500 mg — as needed for pain or fever

Most recent record (DEMO):
  - 2026-03-14 — Follow-up: fever settled at Unity Care Hospital (DEMO)

Total records in vault (DEMO): 12

DEMO ONLY — this summary is made from fictional demo records. It is not medical advice and must not be used to make treatment decisions. Always consult a health professional.

Audit trail — every view and add, with a timestamp (DEMO)
================================================================
  2026-12-28T20:24:00  [share summary]  Generated the share summary (allergies, current medication, blood group)

DEMO ONLY — this is a demonstration record keeper, not medical advice and not a medical device. The patient, clinics and records are fictional. Always consult a health professional about any health question.
```

All patient, clinic and record names in the examples are
fictional DEMO data. No real person, clinic, hospital or
organisation is named.

## Project structure

```
healthrecord-locker/
├── checker.py             # vault/record logic (all logic lives here)
├── cli.py                 # command-line interface
├── app.py                 # web UI (stdlib http.server, port 8019)
├── vault.json             # local vault file (created on first run; DEMO data)
├── tests/
│   └── test_checker.py
├── requirements.txt       # empty — standard library only
├── LICENSE
└── README.md
```

## Tests

```bash
python -m unittest discover -s tests -v
```

## What this cannot do

- **Demo data only.** The patient, the clinics and every record
  are fictional and labelled DEMO. There is no live data source
  behind this tool, and it cannot hold or fetch a real person's
  health records.
- **It is not a medical device.** It stores and lists records; it
  cannot diagnose, treat, prescribe or judge how serious a
  condition is.
- **No real encryption.** The PIN is a demo gate, not security.
  Records are stored as plain text in `vault.json` on this
  computer, and anyone who can open that file can read them. Do
  not put real health information in this demo.
- **It cannot give medical advice or diagnose.** Nothing here —
  the records, the summary or the notes — is medical advice. If
  you have a health question, consult a health professional.
- **It cannot share records with a real clinic system.** The
  "share summary" is plain text to print or show, not a connection
  to any hospital, HMO or health registry, and there is no QR
  sharing with a live clinic system in this demo.
- **The audit trail is local only.** It logs what this app did on
  this computer; it is not a tamper-proof or legally recognised
  audit record.

## Notes and limits

- Everything runs locally. Nothing you enter is sent anywhere —
  the vault file lives in this folder.
- Dates must be given as YYYY-MM-DD; record types are visit,
  prescription, vaccination, allergy or test result (aliases such
  as "lab", "vaccine" or "medication" also work).
- The demo vault is rebuilt from the built-in DEMO data if
  `vault.json` is deleted; records you add are kept in
  `vault.json` until then.

## Disclaimer

This is a demo record keeper, not medical advice and not a
medical device. The patient, clinics and records are fictional.
Always consult a health professional about any health question.

## License

MIT — see [LICENSE](LICENSE).
