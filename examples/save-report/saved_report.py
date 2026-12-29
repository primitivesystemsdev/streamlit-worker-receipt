"""One private, single-user report. Only a separate worker runs calculate()."""

import hashlib
import json
import sys
from pathlib import Path
from time import monotonic, sleep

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


def report_check(saved=None):
    """Catch a terminal pointing at a different local exercise."""
    if saved is None:
        saved = {"id": REPORT, "revision": jobs.revision, "inputSha256": input_digest()}
    identity = {
        "database": str(jobs.path), "owner": OWNER, "report": saved["id"],
        "revision": saved["revision"], "input": saved["inputSha256"],
    }
    return hashlib.sha256(encode(identity).encode()).hexdigest()


def verify(expected, saved=None):
    if expected != report_check(saved):
        raise SystemExit("Different report. Check the original folder and reopen the page.")


def checked_report(expected):
    saved = read()
    if saved is None:
        raise SystemExit("No saved report here. Check the original folder and page.")
    if expected is not None:
        verify(expected, saved)
    return saved


def status(expected):
    saved = checked_report(expected)
    response = {"state": saved["state"]}
    if saved["state"] == "succeeded":
        response["result"] = saved["result"]
    return response


def work(expected=None):
    saved = checked_report(expected)
    if saved["state"] == "pending":
        jobs.work_request(OWNER, REPORT)
        saved = read()
        if saved is None or saved["state"] != "succeeded":
            raise SystemExit("Check the original report before continuing.")
    print(saved["state"])


def wait_for_save(expected, *, seconds=60):
    """Pick up one new submission from the open page. Never create a request."""
    verify(expected)
    if read() is not None:
        raise SystemExit("Already saved. Check the original page before starting another worker.")
    deadline = monotonic() + seconds
    print(f"Waiting up to {seconds} seconds. Click Save report now.", flush=True)
    while monotonic() < deadline:
        if jobs.read(OWNER, REPORT) is not None:
            work(expected)
            return
        sleep(0.25)
    raise SystemExit("No pickup. Reload the original page to check whether the report was saved.")


if __name__ == "__main__":
    if sys.argv[1:] == ["init"]:
        jobs.init()
    elif sys.argv[1:] == ["work"]:
        work()
    elif len(sys.argv) == 3 and sys.argv[1] == "wait-checked":
        wait_for_save(sys.argv[2])
    elif len(sys.argv) == 3 and sys.argv[1] == "work-checked":
        work(sys.argv[2])
    elif len(sys.argv) == 3 and sys.argv[1] == "status-checked":
        print(json.dumps(status(sys.argv[2]), allow_nan=False))
    else:
        raise SystemExit("Use init once in a new folder, or copy a worker command from the page.")
