"""One private, single-user report. Only the work command runs calculate()."""

import hashlib
import sys
from pathlib import Path

from report_jobs.jobs import Jobs, check_source, encode

jobs = Jobs(Path(__file__).resolve().with_name("report.sqlite"))
OWNER, REPORT = 1, "my-report"
INPUT = {"payment": 125, "invoices": [50, 75]}


def input_digest():
    return hashlib.sha256(encode(INPUT).encode()).hexdigest()


def read():
    check_source()
    saved = jobs.read(OWNER, REPORT)
    if saved is not None and (
        saved["revision"] != jobs.revision or saved["inputSha256"] != input_digest()
    ):
        raise ValueError("Restore the original calculation and input.")
    return saved


def work():
    saved = read()
    if saved is None:
        raise SystemExit("Save the report in Streamlit first.")
    if saved["state"] == "pending":
        jobs.work_request(OWNER, REPORT)
        saved = read()
        if saved is None or saved["state"] != "succeeded":
            raise SystemExit("Check the original report before continuing.")
    print(saved["state"])


if __name__ == "__main__":
    if sys.argv[1:] == ["init"]:
        jobs.init()
    elif sys.argv[1:] == ["work"]:
        work()
    else:
        raise SystemExit("Use init once in a new folder, or work after saving.")
