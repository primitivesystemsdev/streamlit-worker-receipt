"""Make one new private Streamlit report from a published v4 or v5 ZIP and a local CSV."""

import csv
import hashlib
import io
import json
import os
import re
import stat
import sys
from pathlib import Path
from zipfile import ZipFile

V4 = "df7163dd448ba5faaa8e41ba13445af0fe182172da4ee8a017164b6da40bfa58"
V5 = "6420bf27a8c3479e23891824fa4bbf8d6e798be1f88cf541ca718bb17414100d"
SAMPLE = b'INPUT = {"payment": 125, "invoices": [50, 75]}'
CALCULATION = b'''def calculate(payload):
    return {"sales": sum(payload["rows"])}
'''


def read_file(path, limit):
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
            raise SystemExit("Choose regular local files.")
        return f.read(limit + 1)


def sales(path):
    data = read_file(path, 1 << 20)
    if len(data) > 1 << 20:
        raise SystemExit("Use a CSV up to 1 MiB.")
    csv.field_size_limit(1 << 20)
    rows = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    header = next(rows, [])
    if "total_cents" not in header or "" in header or len(set(header)) != len(header):
        raise SystemExit("Use distinct column names including total_cents.")
    index = header.index("total_cents")
    amounts = []
    for row in rows:
        if len(row) != len(header) or not re.fullmatch(r"[0-9]{1,12}", row[index]):
            raise SystemExit(f"Check the columns and whole cents at line {rows.line_num}.")
        amounts.append(int(row[index]))
    if not amounts:
        raise SystemExit("Add at least one sale.")
    payload = json.dumps({"rows": amounts}, separators=(",", ":")).encode("ascii")
    if len(payload) > 65536:
        raise SystemExit("Use fewer rows. The encoded amounts exceed 64 KiB.")
    return payload


def prepare(archive, source, target):
    data = read_file(archive, 65536)
    version = {V4: "v4", V5: "v5"}.get(hashlib.sha256(data).hexdigest())
    if version is None:
        raise SystemExit("Check the original v4 or v5 ZIP download.")
    root = f"streamlit-save-report-{version}/"
    payload = sales(source)
    with ZipFile(io.BytesIO(data)) as kit:
        files = {name: kit.read(root + name) for name in (
            "LICENSE", "requirements.txt", "worker_receipt.py", "app.py", "page.py",
            "check_save.py", "report_jobs/LICENSE", "report_jobs/__init__.py",
            "report_jobs/jobs.py",
        )}
        template = kit.read(root + "saved_report.py")
    if template.count(SAMPLE) != 1:
        raise SystemExit("Check the input template.")
    files["report_jobs/calculation.py"] = CALCULATION
    # Only a fixed key and integers reach the source. Never include CSV text or a path.
    line = b"INPUT = json.loads(" + repr(payload).encode("ascii") + b")"
    files["saved_report.py"] = template.replace(SAMPLE, line)
    target.mkdir(mode=0o700)
    (target / "report_jobs").mkdir(mode=0o700)
    for name, contents in files.items():
        with (target / name).open("xb") as out:
            out.write(contents)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("Run python3 -ISB prepare_sales.py REPORT_ZIP SALES_CSV NEW_FOLDER")
    os.umask(0o077)
    try:
        prepare(*map(Path, sys.argv[1:]))
    except (UnicodeError, csv.Error):
        raise SystemExit("Check the UTF-8 encoding and CSV quoting.") from None
    except FileExistsError:
        raise SystemExit("Choose a new folder. Keep any existing report intact.") from None
    except OSError:
        raise SystemExit("Check both files and permissions. Stop and use a fresh folder.") from None
    print("Prepared the amounts. Check the report before initializing it.")
