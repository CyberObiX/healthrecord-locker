"""Web UI for HealthRecord Locker (standard library only).

Run:
    python app.py            # serves on http://127.0.0.1:8019
    python app.py --port 8080

Everything runs locally; nothing you enter is sent anywhere. All
patient, clinic and record data is fictional DEMO data — this is a
demo record keeper, not medical advice and not a medical device.
Always consult a health professional about any health question.

Access control: viewing records needs the demo PIN (1234). The PIN
is a demo gate, not real security — records are stored as plain
text in vault.json and are NOT encrypted.
"""

from __future__ import annotations

import argparse
import html
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from checker import (
    DEMO_PIN,
    DISCLAIMER,
    PIN_NOTICE,
    RECORD_TYPE_LABELS,
    RECORD_TYPES,
    Vault,
)

VAULT_PATH = "vault.json"


def _vault() -> Vault:
    vault = Vault(VAULT_PATH)
    if not vault.path.exists():
        vault.save()
    return vault


PAGE_HTML = """<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>HealthRecord Locker (DEMO)</title>
<style>
body {{ font-family: sans-serif; max-width: 860px; margin: 2em auto; padding: 0 1em; }}
label {{ display: block; margin-top: 1em; font-weight: bold; }}
input[type=text], input[type=password], select {{ width: 100%; padding: 0.5em; margin-top: 0.25em; }}
button {{ margin-top: 1em; padding: 0.6em 1.2em; font-size: 1em; }}
li {{ margin-bottom: 0.5em; }}
.demo {{ background: #fff3cd; border: 1px solid #e6c200; padding: 0.75em; }}
.pin {{ background: #e8f4fd; border: 1px solid #7fb3d5; padding: 0.75em; margin-top: 1em; }}
table {{ border-collapse: collapse; width: 100%; margin-top: 1em; }}
th, td {{ border: 1px solid #ccc; padding: 0.4em 0.6em; text-align: left; }}
pre {{ background: #f6f6f6; border: 1px solid #ccc; padding: 1em; white-space: pre-wrap; }}
nav a {{ margin-right: 1em; }}
</style></head>
<body>
<h1>HealthRecord Locker</h1>
<p>Your health history lives in paper files at ten different
clinics. This vault keeps it in one place on your own phone or
computer, works offline, and can be shared with any clinic as a
printed summary. Everything runs on this computer — nothing you
enter leaves it.</p>
<p class="demo"><b>DEMO DATA WARNING:</b> the patient, the clinics
and every record here are fictional, made up for demonstration
only. This is a demo record keeper, not medical advice and not a
medical device. {disclaimer}</p>
<p class="pin"><b>Access control (demo gate):</b> {pin_notice} The
demo PIN is <b>1234</b>.</p>
<nav><a href="/?pin={pin}">Records</a> <a href="/audit?pin={pin}">Audit trail</a> <a href="/share?pin={pin}">Share summary</a></nav>
{body}
</body></html>
"""

PIN_FORM_HTML = """<h2>Enter the vault PIN</h2>
<p>Records are locked until the PIN is entered. (Demo PIN: 1234.)</p>
<form method="get" action="/">
  <label>PIN
    <input type="password" name="pin"></label>
  <button type="submit">Unlock the vault</button>
</form>
"""

WRONG_PIN_HTML = """<p><b>Wrong PIN</b> — records stay locked. Try again.</p>
""" + PIN_FORM_HTML


def _record_rows(vault: Vault, pin: str) -> str:
    rows = []
    for record in vault.list_records():
        rows.append(
            "<tr><td>{rid}</td><td>{date}</td><td>{label}</td>"
            "<td><a href=\"/record?id={rid}&pin={pin}\">{title}</a></td>"
            "<td>{clinic}</td></tr>".format(
                rid=html.escape(record.record_id),
                date=html.escape(record.date),
                label=html.escape(RECORD_TYPE_LABELS[record.record_type]),
                title=html.escape(record.title),
                clinic=html.escape(record.clinic),
                pin=html.escape(pin),
            )
        )
    return "".join(rows)


def _list_body(vault: Vault, pin: str) -> str:
    patient = vault.patient
    type_options = "".join(
        f'<option value="{t}">{html.escape(RECORD_TYPE_LABELS[t])}</option>'
        for t in RECORD_TYPES
    )
    body = f"""<h2>Patient (DEMO)</h2>
<p><b>{html.escape(patient.name)}</b><br>
Date of birth: {html.escape(patient.date_of_birth)}<br>
Blood group: {html.escape(patient.blood_group)}</p>
<p><b>Allergies:</b> {html.escape("; ".join(patient.allergies) or "None recorded")}<br>
<b>Current medication:</b> {html.escape("; ".join(patient.current_medication) or "None recorded")}</p>
<h2>Records ({len(vault.records)}) — DEMO</h2>
<form method="get" action="/">
<input type="hidden" name="pin" value="{html.escape(pin)}">
<label>Search by type
<select name="type">
<option value="">All types</option>
{type_options}
</select></label>
<label>Clinic name (part of the name)
<input type="text" name="clinic"></label>
<label>Text in title or notes
<input type="text" name="text"></label>
<button type="submit">Search</button>
</form>
<table>
<tr><th>ID</th><th>Date</th><th>Type</th><th>Title</th><th>Clinic (DEMO)</th></tr>
{{rows}}
</table>
"""
    return body.format(
        rows=_record_rows(vault, pin),
    )


def _detail_body(vault: Vault, record_id: str, pin: str) -> str:
    record = vault.view_record(record_id)
    if record is None:
        return (f"<p><b>No record with id "
                f"{html.escape(record_id)}.</b></p>"
                f"<p><a href=\"/?pin={html.escape(pin)}\">Back to "
                f"records</a></p>")
    return f"""<h2>{html.escape(record.title)}</h2>
<p><b>ID:</b> {html.escape(record.record_id)}<br>
<b>Date:</b> {html.escape(record.date)}<br>
<b>Type:</b> {html.escape(RECORD_TYPE_LABELS[record.record_type])}<br>
<b>Clinic (DEMO):</b> {html.escape(record.clinic)}</p>
<p><b>Notes:</b> {html.escape(record.notes)}</p>
<p><a href="/?pin={html.escape(pin)}">Back to records</a></p>
"""


def _audit_body(vault: Vault, pin: str) -> str:
    if not vault.audit:
        rows = "<p>No audit entries yet. Views and adds are logged here.</p>"
    else:
        rows = "<table><tr><th>Time</th><th>Action</th><th>Detail</th></tr>" + "".join(
            "<tr><td>{ts}</td><td>{action}</td><td>{detail}</td></tr>".format(
                ts=html.escape(entry.timestamp),
                action=html.escape(entry.action),
                detail=html.escape(entry.detail),
            )
            for entry in vault.audit
        ) + "</table>"
    return f"<h2>Audit trail (DEMO)</h2><p>Every view and add is logged here, with a timestamp.</p>{rows}"


def _share_body(vault: Vault, pin: str) -> str:
    summary = vault.share_summary()
    return ("<h2>Share summary (DEMO)</h2>"
            "<p>A printable summary of the key facts — blood group, "
            "allergies and current medication — to show a clinic. "
            "Clearly marked DEMO; it is not medical advice.</p>"
            f"<pre>{html.escape(summary)}</pre>")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep the console quiet
        pass

    def _send(self, body: str) -> None:
        data = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _page(self, body: str, pin: str = "") -> str:
        return PAGE_HTML.format(
            disclaimer=html.escape(DISCLAIMER),
            pin_notice=html.escape(PIN_NOTICE),
            pin=html.escape(pin),
            body=body,
        )

    def do_GET(self) -> None:  # noqa: N802 - http.server naming
        parsed = urllib.parse.urlparse(self.path)
        fields = urllib.parse.parse_qs(parsed.query)
        pin = fields.get("pin", [""])[0]
        vault = _vault()
        path = parsed.path

        if not vault.unlocked(pin):
            if pin:
                body = WRONG_PIN_HTML
            else:
                body = PIN_FORM_HTML
            self._send(self._page(body))
            return

        if path == "/record":
            record_id = fields.get("id", [""])[0]
            self._send(self._page(_detail_body(vault, record_id, pin),
                                  pin))
        elif path == "/audit":
            self._send(self._page(_audit_body(vault, pin), pin))
        elif path == "/share":
            self._send(self._page(_share_body(vault, pin), pin))
        else:
            record_type = fields.get("type", [""])[0] or None
            clinic = fields.get("clinic", [""])[0] or None
            text = fields.get("text", [""])[0] or None
            if record_type or clinic or text:
                try:
                    found = vault.search_records(
                        record_type=record_type, clinic=clinic, text=text)
                except ValueError as exc:
                    self._send(self._page(
                        f"<p><b>Error:</b> {html.escape(str(exc))}</p>",
                        pin))
                    return
                vault.log("search", "Web search: "
                                    f"type={record_type or 'any'}, "
                                    f"clinic={clinic or 'any'}, "
                                    f"text={text or 'any'} "
                                    f"({len(found)} found)")
                rows = "".join(
                    "<tr><td>{rid}</td><td>{date}</td><td>{label}</td>"
                    "<td><a href=\"/record?id={rid}&pin={pin}\">{title}</a></td>"
                    "<td>{clinic}</td></tr>".format(
                        rid=html.escape(r.record_id),
                        date=html.escape(r.date),
                        label=html.escape(RECORD_TYPE_LABELS[r.record_type]),
                        title=html.escape(r.title),
                        clinic=html.escape(r.clinic),
                        pin=html.escape(pin),
                    )
                    for r in found
                )
                body = (f"<h2>Search results ({len(found)}) — DEMO</h2>"
                        f"<table><tr><th>ID</th><th>Date</th><th>Type</th>"
                        f"<th>Title</th><th>Clinic (DEMO)</th></tr>"
                        f"{rows}</table>"
                        f"<p><a href=\"/?pin={html.escape(pin)}\">Back to "
                        f"all records</a></p>")
                self._send(self._page(body, pin))
            else:
                self._send(self._page(_list_body(vault, pin), pin))


def main() -> None:
    parser = argparse.ArgumentParser(description="HealthRecord Locker web UI")
    parser.add_argument("--port", type=int, default=8019)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Serving on http://{args.host}:{args.port} — press Ctrl+C to stop")
    server.serve_forever()


if __name__ == "__main__":
    main()
